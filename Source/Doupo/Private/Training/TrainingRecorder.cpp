#include "TrainingRecorder.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Slate/SlateViewportProvider.h"
#include "RHICommandList.h"
#include "RenderingThread.h"
#include "Widgets/SWindow.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#include <bcrypt.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace
{
// After the last measured present, bind the closed capture to its session.
// Keep memory bounded even for multi-GB recordings.
FString ViewportDigest(const FString& Path, int64 Expected)
{
#if PLATFORM_WINDOWS
    TUniquePtr<FArchive> Reader(IFileManager::Get().CreateFileReader(*Path));
    if (!Reader || Expected<=0 || Reader->TotalSize()!=Expected) return {};
    BCRYPT_ALG_HANDLE Provider=nullptr;
    BCRYPT_HASH_HANDLE Hash=nullptr;
    if (!BCRYPT_SUCCESS(BCryptOpenAlgorithmProvider(&Provider,BCRYPT_SHA256_ALGORITHM,nullptr,0))) return {};
    bool Ok=BCRYPT_SUCCESS(BCryptCreateHash(Provider,&Hash,nullptr,0,nullptr,0,0));
    TArray<uint8> Block;
    Block.SetNumUninitialized(4*1024*1024);
    while (Ok && Expected>0)
    {
        const int32 Count=int32(FMath::Min<int64>(Block.Num(),Expected));
        Reader->Serialize(Block.GetData(),Count);
        Ok=!Reader->IsError() && BCRYPT_SUCCESS(BCryptHashData(Hash,Block.GetData(),Count,0));
        Expected-=Count;
    }
    uint8 Digest[32]={};
    Ok=Ok && BCRYPT_SUCCESS(BCryptFinishHash(Hash,Digest,sizeof(Digest),0));
    if (Hash) BCryptDestroyHash(Hash);
    BCryptCloseAlgorithmProvider(Provider,0);
    if (Ok) return BytesToHex(Digest,UE_ARRAY_COUNT(Digest));
#endif
    return {};
}
}

bool FTrainingRecorder::Open(TSharedPtr<SWindow> Window)
{
    UE_LOG(LogTemp,Display,TEXT("M1Recorder window=%d slate=%d null=%d"),Window.IsValid(),FSlateApplication::IsInitialized(),GUsingNullRHI);
    if (!Window || GUsingNullRHI || !FSlateApplication::IsInitialized()) return false;
    FGuid Id;
    if (!FParse::Value(FCommandLine::Get(),TEXT("M1RunId="),Token) ||
        !FGuid::ParseExact(Token,EGuidFormats::Digits,Id)) return false;
    const FString Path = FPaths::ProjectSavedDir()/TEXT("M1")/(Token+TEXT(".raw"));
    RawPath=Path;
    UE_LOG(LogTemp,Display,TEXT("M1Recorder new file=%s"),*Path);
    if (IFileManager::Get().FileExists(*Path)) return false;
    File.Reset(IFileManager::Get().CreateFileWriter(*Path));
    if (!File) return false;
    GameWindow = Window;
    Handle = FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().AddRaw(
        this,&FTrainingRecorder::Present);
    return true;
}

void FTrainingRecorder::Mark(int32 Index)
{
    ENQUEUE_RENDER_COMMAND(M1VideoFrame)([this,Index](FRHICommandListImmediate&)
    {
        Marked = Index;
    });
}

void FTrainingRecorder::Present(SWindow& Window, ISlateViewportProvider& Provider)
{
    if (GameWindow.Pin().Get()!=&Window) return;
    Drain();
    if (Marked<0) return;
    const int Frame = Marked;
    Marked = -1;
    FRHITexture* Texture = Provider.GetBackBufferResource();
    if (!Texture || Pending>=Capacity || Queued.Load()>=Capacity)
    {
        ++Rejected;
        return;
    }
    if (Format==PF_Unknown)
    {
        Size = Texture->GetDesc().Extent;
        Format = Texture->GetFormat();
        UE_LOG(LogTemp,Display,TEXT("M1Surface width=%d height=%d format=%s"),Size.X,Size.Y,GPixelFormats[Format].Name);
    }
    if (Size!=Texture->GetDesc().Extent || Format!=Texture->GetFormat() ||
        (Format!=PF_B8G8R8A8 && Format!=PF_R8G8B8A8 && Format!=PF_A2B10G10R10))
    {
        ++Rejected;
        return;
    }
    FSlot& Slot = Slots[(First+Pending)%Capacity];
    if (!Slot.Readback) Slot.Readback = MakeUnique<FRHIGPUTextureReadback>(TEXT("M1TrainingFrame"));
    Slot.Frame = Frame;
    Slot.Timestamp = FPlatformTime::Seconds();
    auto& RHICmdList = FRHICommandListExecutor::GetImmediateCommandList();
    RHICmdList.Transition(FRHITransitionInfo(Texture,ERHIAccess::Unknown,ERHIAccess::CopySrc));
    Slot.Readback->EnqueueCopy(RHICmdList,Texture);
    RHICmdList.Transition(FRHITransitionInfo(Texture,ERHIAccess::CopySrc,ERHIAccess::RTV));
    ++Pending;
}

void FTrainingRecorder::Drain()
{
    while (Pending && Slots[First].Readback->IsReady())
    {
        FSlot& Slot = Slots[First];
        int32 Pitch = 0;
        const uint8* Source = static_cast<const uint8*>(Slot.Readback->Lock(Pitch));
        if (Source && Pitch>=Size.X)
        {
            TArray<uint8> Bytes;
            Bytes.SetNumUninitialized(Size.X*Size.Y*4);
            for (int Row=0; Row<Size.Y; ++Row)
                FMemory::Memcpy(Bytes.GetData()+Row*Size.X*4,Source+Row*Pitch*4,Size.X*4);
            ++Queued;
            Writer.Launch(UE_SOURCE_LOCATION,[this,Buffer=MoveTemp(Bytes)]() mutable
            {
                File->Serialize(Buffer.GetData(),Buffer.Num());
                --Queued;
            });
            UE_LOG(LogTemp,Display,TEXT("M1Video frame=%d index=%d present=%.9f"),Slot.Frame,Written,Slot.Timestamp);
            ++Written;
        }
        else ++Rejected;
        if (Source) Slot.Readback->Unlock();
        First = (First+1)%Capacity;
        --Pending;
    }
}

void FTrainingRecorder::Finish()
{
    if (!Handle.IsValid()) return;
    // Only the final drain waits. Never stall a measured frame to preserve a sample.
    FlushRenderingCommands();
    if (FSlateApplication::IsInitialized())
        FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().Remove(Handle);
    Handle.Reset();
    ENQUEUE_RENDER_COMMAND(M1VideoDrain)([this](FRHICommandListImmediate& RHICmdList)
    {
        RHICmdList.SubmitAndBlockUntilGPUIdle();
        Drain();
        for (auto& Slot : Slots) Slot.Readback.Reset();
    });
    FlushRenderingCommands();
    Writer.WaitUntilEmpty();
    const bool Closed = File->Close() && !File->IsError();
    const int64 Bytes=int64(Size.X)*Size.Y*4*Written;
    const FString Digest=Closed ? ViewportDigest(RawPath,Bytes) : FString();
    const bool Saved=Digest.Len()==64;
    UE_LOG(LogTemp,Display,TEXT("M1Raw run=%s frames=%d bytes=%lld sha256=%s"),*Token,Written,Bytes,*Digest);
    UE_LOG(LogTemp,Display,TEXT("M1Recorder written=%d rejected=%d pending=%d saved=%d"),
        Written,Rejected,Pending,Saved);
    File.Reset();
}
