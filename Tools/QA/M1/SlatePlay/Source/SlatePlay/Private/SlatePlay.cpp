#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Editor.h"
#include "LevelEditorSubsystem.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Framework/Application/SlateApplication.h"
#include "Framework/Application/IInputProcessor.h"
#include "Widgets/SViewport.h"
#include "UnrealClient.h"
#include "RHI.h"

// Never consume another source's events. Once interrupted the run cannot re-arm.
class FSlatePlayWatch final : public IInputProcessor
{
public:
    bool Interrupted = false, Sending = false;
    void Tick(float, FSlateApplication&, TSharedRef<ICursor>) override {}
    bool Other() { Interrupted = true; return false; }
    bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent&) override { return Sending ? false : Other(); }
    bool HandleKeyUpEvent(FSlateApplication&, const FKeyEvent&) override { return Sending ? false : Other(); }
    bool HandleAnalogInputEvent(FSlateApplication&, const FAnalogInputEvent& E) override { return E.GetAnalogValue() != 0 ? Other() : false; }
    bool HandleMouseMoveEvent(FSlateApplication&, const FPointerEvent& E) override { return E.GetCursorDelta().IsNearlyZero() ? false : Other(); }
    bool HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent&) override { return Other(); }
    bool HandleMouseButtonUpEvent(FSlateApplication&, const FPointerEvent&) override { return Other(); }
    bool HandleMouseButtonDoubleClickEvent(FSlateApplication&, const FPointerEvent&) override { return Other(); }
    bool HandleMouseWheelOrGestureEvent(FSlateApplication&, const FPointerEvent&, const FPointerEvent*) override { return Other(); }
};

class FSlatePlayModule final : public IModuleInterface
{
    TSharedPtr<FSlatePlayWatch> Watch;
    bool Window = false;
    FTSTicker::FDelegateHandle Handle;
    FString Id, Folder;
    TWeakObjectPtr<UGameViewportClient> Client;
    TWeakPtr<SViewport> Target;
    double Started = 0, Ready = 0, End = 0;
    int32 Step = 0;
    bool Requested = false, Own = false, SawWalk = false, Foreign = false;
    FKey Expected;
    EInputEvent Edge = IE_MAX;
    int32 Delivered = 0;

    void Observe(const FInputKeyEventArgs& A)
    {
        if (A.Key == Expected && A.Event == Edge) ++Delivered;
        else { Foreign = true; return; }
        UE_LOG(LogTemp, Display, TEXT("QA02Input id=%s step=%d key=%s edge=%d"), *Id, Step, *A.Key.ToString(), int32(A.Event));
    }

    void Activation(bool Active) { if (!Active) Foreign = true; }

    void Disarm()
    {
        if (Client.IsValid()) Client->OnInputKey().RemoveAll(this);
        if (Watch && FSlateApplication::IsInitialized())
        {
            FSlateApplication::Get().OnApplicationActivationStateChanged().RemoveAll(this);
            FSlateApplication::Get().UnregisterInputPreProcessor(Watch);
        }
        Watch.Reset();
    }

    bool Interrupted() const
    {
        return Foreign || (Window && (!Watch || Watch->Interrupted || !FSlateApplication::IsInitialized()
            || !FSlateApplication::Get().IsActive() || FSlateApplication::Get().AnyMenusVisible()));
    }

    bool Send(FKey Key, bool Down)
    {
        auto& Slate = FSlateApplication::Get();
        const auto Widget = Target.Pin();
        if (!Widget || !Widget->HasKeyboardFocus() || Interrupted() || Slate.GetActiveModalWindow()) return false;
        Expected = Key;
        Edge = Down ? IE_Pressed : IE_Released;
        Delivered = 0;
        if (Key == EKeys::LeftMouseButton)
        {
            const auto& G = Widget->GetCachedGeometry();
            const FVector2D P(G.LocalToAbsolute(G.GetLocalSize() * 0.5f));
            TSet<FKey> Keys;
            if (Down) Keys.Add(Key);
            const FPointerEvent Event(FSlateApplication::CursorPointerIndex, P, P, Keys, Key, 0.f, FModifierKeysState());
            UE_LOG(LogTemp, Display, TEXT("QA02Pointer step=%d capture=%d mode=%d"), Step,
                int32(Widget->HasMouseCapture()), int32(Client->GetMouseCaptureMode()));
            // Deliver only to the focused Slate viewport, without a desktop hit test.
            if (Down) Widget->OnMouseButtonDown(G, Event);
            else Widget->OnMouseButtonUp(G, Event);
        }
        else
        {
            const FKeyEvent Event(Key, FModifierKeysState(), 0, false, 0, 0);
            if (Watch) Watch->Sending = true;
            if (Down) Slate.ProcessKeyDownEvent(Event);
            else Slate.ProcessKeyUpEvent(Event);
            if (Watch) Watch->Sending = false;
        }
        Expected = FKey();
        return Delivered == 1 && !Interrupted();
    }

    bool Finish(const TCHAR* Why)
    {
        UE_LOG(LogTemp, Display, TEXT("QA02Result id=%s %s step=%d walk=%d"), *Id, Why, Step, int32(SawWalk));
        Disarm();
        // Windowed failures hand back the session untouched. Never quit a visible editor.
        if (Requested && GEditor && GEditor->PlayWorld && (Own ||
            (FCString::Strcmp(Why,TEXT("PASS"))==0 && Client.IsValid() && GEditor->PlayWorld->GetGameViewport()==Client.Get())))
            GEditor->RequestEndPlayMap();
        End = FPlatformTime::Seconds();
        return Own;
    }

    FString Shot(int32 N) const { return Folder / FString::Printf(TEXT("Frame%d.png"), N); }
    bool Tick(float)
    {
        const double Now = FPlatformTime::Seconds();
        if (End)
        {
            if (GEditor && GEditor->PlayWorld && Now-End < 5) return true;
            FPlatformMisc::RequestExit(false);
            return false;
        }
        if (Now-Started > 40 || Foreign || (Watch && Watch->Interrupted)) return Finish(TEXT("FAIL timeout/input"));
        if (!GEditor || Now-Started < 2 || !FSlateApplication::IsInitialized()) return true;
        if (Interrupted()) return Finish(TEXT("FAIL interrupted"));
        if (FSlateApplication::Get().GetActiveModalWindow()) return Finish(TEXT("FAIL modal"));
        if (!Requested)
        {
            if (GEditor->PlayWorld || GEditor->IsPlaySessionInProgress()) return Finish(TEXT("FAIL existing"));
            const auto* Map = GEditor->GetEditorWorldContext().World();
            if (!Map || Map->GetPackage()->GetName() != (FString(FApp::GetProjectName()) == TEXT("Doupo")
                ? TEXT("/Game/Doupo/Maps/L_Training") : TEXT("/Engine/Maps/Templates/Template_Default")))
                return Finish(TEXT("FAIL map"));
            auto* Subsystem = GEditor->GetEditorSubsystem<ULevelEditorSubsystem>();
            if (!Subsystem) return true;
            Requested = true;
            UE_LOG(LogTemp, Display, TEXT("QA02Origin id=%s mode=EditorSlate host=%d null=%d"), *Id, int32(Own), int32(GUsingNullRHI));
            Subsystem->EditorRequestBeginPlay();
            return true;
        }
        UWorld* World = GEditor->PlayWorld;
        auto* V = World ? World->GetGameViewport() : nullptr;
        auto* PC = World ? World->GetFirstPlayerController() : nullptr;
        const auto Widget = V ? V->GetGameViewportWidget() : nullptr;
        if (!Ready)
        {
            if (!PC || !Widget || !V->Viewport || World->GetTimeSeconds() < 0.5f) return true;
            if (!GUsingNullRHI && V->Viewport->GetSizeXY().GetMin() < 100) return true;
            UE_LOG(LogTemp, Display, TEXT("QA02Initial size=%s focus=%d"), *V->Viewport->GetSizeXY().ToString(), int32(Widget->HasKeyboardFocus()));
            if (GUsingNullRHI && V->Viewport->GetSizeXY()==FIntPoint::ZeroValue)
                return Finish(TEXT("PIE_ONLY zero_size"));
            // Only the isolated offscreen Slate application. Never reclaim focus after this.
            if (Own && !Widget->HasKeyboardFocus())
                FSlateApplication::Get().SetKeyboardFocus(Widget, EFocusCause::SetDirectly);
            if (!Widget->HasKeyboardFocus()) return Finish(TEXT("FAIL initial focus"));
            Client = V;
            Target = Widget;
            Ready = Now;
            V->OnInputKey().AddRaw(this, &FSlatePlayModule::Observe);
            UE_LOG(LogTemp, Display, TEXT("QA02Viewport id=%s map=%s size=%s"), *Id, *World->GetMapName(), *V->Viewport->GetSizeXY().ToString());
            return true;
        }
        if (!PC || !Widget || Client.Get()!=V || Widget!=Target.Pin() || !Widget->HasKeyboardFocus()
            || (Window && FSlateApplication::Get().FindWidgetWindow(Widget.ToSharedRef()) != FSlateApplication::Get().GetActiveTopLevelWindow()))
            return Finish(TEXT("FAIL focus"));
        const double T = Now-Ready;
        if (PC->IsInputKeyDown(EKeys::W)) SawWalk = true;
        struct FAction { double Time; FKey Key; bool Down; };
        static const FAction Plan[] = {
            {0.5,{},false}, {1,EKeys::Tab,true},{1.08,EKeys::Tab,false},
            {1.2,EKeys::W,true},{2.1,EKeys::W,false},
            {2.35,EKeys::LeftMouseButton,true},{2.43,EKeys::LeftMouseButton,false},
            {2.99,EKeys::LeftMouseButton,true},{3.07,EKeys::LeftMouseButton,false},
            {3.67,EKeys::LeftMouseButton,true},{3.75,EKeys::LeftMouseButton,false},
            {4.8,EKeys::S,true},{4.84,EKeys::SpaceBar,true},{4.92,EKeys::SpaceBar,false},{4.96,EKeys::S,false},
            {5.4,EKeys::One,true},{5.48,EKeys::One,false},{5.97,EKeys::Two,true},{6.05,EKeys::Two,false},
            {7,{},false}
        };
        if (Step == UE_ARRAY_COUNT(Plan))
        {
            if (T < 7.5 || (!GUsingNullRHI && (IFileManager::Get().FileSize(*Shot(0))<=0 || IFileManager::Get().FileSize(*Shot(19))<=0))) return true;
            return Finish(SawWalk ? TEXT("PASS") : TEXT("FAIL controller"));
        }
        const auto& A = Plan[Step];
        if (T < A.Time) return true;
        if (!A.Key.IsValid())
        {
            if (!GUsingNullRHI) FScreenshotRequest::RequestScreenshot(Shot(Step), false, false);
        }
        else if (!Send(A.Key,A.Down)) return Finish(TEXT("FAIL route"));
        ++Step;
        return true;
    }

public:
    void StartupModule() override
    {
        const TCHAR* Cmd = FCommandLine::Get();
        FGuid Token;
        if (!GIsEditor || !FParse::Value(Cmd,TEXT("-QA02Slate="),Id) || !FGuid::ParseExact(Id,EGuidFormats::Digits,Token)
            || !Token.IsValid() || FParse::Param(Cmd,TEXT("game")) || FCString::Strifind(Cmd,TEXT("-M1"))
            || FCString::Strifind(Cmd,TEXT("-ExecCmds")) || FCString::Strifind(Cmd,TEXT("-Automation"))) return;
        const bool Blank = FString(FApp::GetProjectName()) == TEXT("QA02Host");
        const bool Offscreen = FParse::Param(Cmd,TEXT("RenderOffscreen"));
        Own = Blank && Offscreen && FParse::Param(Cmd,TEXT("QA02OwnHost")) && FParse::Param(Cmd,TEXT("unattended"));
        Window = !Offscreen && FParse::Param(Cmd,TEXT("QA02Window")) && !GUsingNullRHI
            && !FParse::Param(Cmd,TEXT("unattended")) && !FParse::Param(Cmd,TEXT("QA02OwnHost"));
        if (!Own && (!Window || (!Blank && FString(FApp::GetProjectName()) != TEXT("Doupo")))) return;
        if (Window)
        {
            if (!FSlateApplication::IsInitialized()) return;
            Watch = MakeShared<FSlatePlayWatch>();
            if (!FSlateApplication::Get().RegisterInputPreProcessor(Watch,0)) { Watch.Reset(); return; }
            FSlateApplication::Get().OnApplicationActivationStateChanged().AddRaw(this,&FSlatePlayModule::Activation);
        }
        Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("QA02")/Id);
        IFileManager::Get().MakeDirectory(*Folder,true);
        Started = FPlatformTime::Seconds();
        Handle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateRaw(this,&FSlatePlayModule::Tick));
    }
    void ShutdownModule() override
    {
        FTSTicker::GetCoreTicker().RemoveTicker(Handle);
        Disarm();
    }
};
IMPLEMENT_MODULE(FSlatePlayModule, SlatePlay)
