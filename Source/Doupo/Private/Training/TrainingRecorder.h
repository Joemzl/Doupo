#pragma once

#include "CoreMinimal.h"
#include "RHIGPUReadback.h"
#include "Tasks/Pipe.h"

class SWindow;
class ISlateViewportProvider;

// For -game -RenderOffscreen -M1Realtime only. The render thread maps
// completed staging textures. A bounded serial pipe writes the raw stream.
class FTrainingRecorder
{
public:
    bool Open(TSharedPtr<SWindow> Window);
    void Mark(int32 Index);
    void Finish();

private:
    static constexpr int Capacity = 8;
    struct FSlot
    {
        TUniquePtr<FRHIGPUTextureReadback> Readback;
        int32 Frame = -1;
        double Timestamp = 0;
    };
    FSlot Slots[Capacity];
    FDelegateHandle Handle;
    TWeakPtr<SWindow> GameWindow;
    int32 Marked = -1, First = 0, Pending = 0, Written = 0, Rejected = 0;
    FIntPoint Size = FIntPoint::ZeroValue;
    EPixelFormat Format = PF_Unknown;
    UE::Tasks::FPipe Writer{TEXT("M1 video")};
    TAtomic<int32> Queued{0};
    FString Token, RawPath;
    TUniquePtr<FArchive> File;

    void Present(SWindow& Window, ISlateViewportProvider& Provider);
    void Drain();
};
