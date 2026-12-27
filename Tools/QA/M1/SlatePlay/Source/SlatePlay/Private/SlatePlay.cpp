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
#include "Widgets/SWindow.h"
#include "GenericPlatform/GenericWindow.h"
#include "Interfaces/IMainFrameModule.h"
#include "HAL/PlatformApplicationMisc.h"
#include "Settings/LevelEditorPlaySettings.h"
#include "UnrealClient.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/ConfigCacheIni.h"
#include "FileHelpers.h"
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
    bool SawEnd = false, Closing = false;
    bool ObserveOnly = false;
    bool Isolated = false;
    bool ExitOwned = false, Success = false;
    TWeakObjectPtr<UWorld> InitialWorld;
    double MainReady = 0, LastProbe = 0;
    TWeakPtr<SWindow> Main;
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

    void EndPIE(bool)
    {
        SawEnd = true;
        UE_LOG(LogTemp, Display, TEXT("QA02EndPIE id=%s step=%d"), *Id, Step);
    }

    bool ActiveMain() const
    {
        const auto W = Main.Pin();
        auto& Slate = FSlateApplication::Get();
        return W && W == Slate.GetActiveTopLevelWindow() && W->IsActive() && W->GetNativeWindow()
            && W->GetNativeWindow()->IsForegroundWindow() && Slate.IsActive() && !Slate.GetActiveModalWindow()
            && !Slate.AnyMenusVisible();
    }

    bool Interrupted() const
    {
        return Foreign || (Window && (!Watch || Watch->Interrupted || !FSlateApplication::IsInitialized()
            || !ActiveMain()));
    }

    bool Send(FKey Key, bool Down)
    {
        auto& Slate = FSlateApplication::Get();
        const auto Widget = Target.Pin();
        if (ObserveOnly || !Widget || !Widget->HasKeyboardFocus() || Interrupted() || Slate.GetActiveModalWindow()) return false;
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
        Success = FCString::Strcmp(Why,TEXT("PASS"))==0 || FCString::Strcmp(Why,TEXT("PLAY_ONLY"))==0;
        UE_LOG(LogTemp, Display, TEXT("QA02Result id=%s %s step=%d walk=%d"), *Id, Why, Step, int32(SawWalk));
        if (Client.IsValid()) Client->OnInputKey().RemoveAll(this);
        if (Requested && GEditor && !SawEnd)
        {
            if (GEditor->PlayWorld && (!Client.IsValid() || Client->GetWorld()==GEditor->PlayWorld))
                GEditor->RequestEndPlayMap();
            else if (!GEditor->PlayWorld && GEditor->IsPlaySessionRequestQueued())
                GEditor->CancelRequestPlaySession();
        }
        End = FPlatformTime::Seconds();
        return true;
    }

    FString Shot(int32 N) const { return Folder / FString::Printf(TEXT("Frame%d.png"), N); }
    bool Tick(float)
    {
        const double Now = FPlatformTime::Seconds();
        if (End)
        {
            if (GEditor && (GEditor->PlayWorld || GEditor->IsPlaySessionInProgress()))
            {
                if (Now-End < 15) return true;
                UE_LOG(LogTemp, Error, TEXT("QA02Unclosed id=%s no forced exit"), *Id);
                Disarm();
                return false;
            }
            FEditorDelegates::EndPIE.RemoveAll(this);
            const bool Clean = !Requested || SawEnd;
            UE_LOG(LogTemp, Display, TEXT("QA02Stopped id=%s end=%d active=0"), *Id,int32(SawEnd));
            const bool User = Foreign || (Watch && Watch->Interrupted);
            Disarm();
            // Only the disposable host or a separately marked, successful test may close.
            if (Clean && Own) FPlatformMisc::RequestExit(false);
            else if (Closing || ExitOwned)
            {
                TArray<UPackage*> Worlds, Assets;
                FEditorFileUtils::GetDirtyWorldPackages(Worlds);
                FEditorFileUtils::GetDirtyContentPackages(Assets);
                const bool Same = InitialWorld.IsValid() && GEditor &&
                    InitialWorld.Get()==GEditor->GetEditorWorldContext().World() &&
                    InitialWorld->GetPackage()->GetName()==TEXT("/Game/Doupo/Maps/L_Training");
                if (!Clean || User || !Worlds.IsEmpty() || !Assets.IsEmpty() ||
                    (ExitOwned && (!Success || !SawEnd || !Same)) ||
                    !FSlateApplication::IsInitialized() || FSlateApplication::Get().GetActiveModalWindow()
                    || FSlateApplication::Get().AnyMenusVisible())
                {
                    UE_LOG(LogTemp, Warning, TEXT("QA02Hold id=%s user=%d same=%d success=%d dirty=%d"),
                        *Id, int32(User), int32(Same), int32(Success), Worlds.Num()+Assets.Num());
                    return false;
                }
                if (auto* Frame = FModuleManager::GetModulePtr<IMainFrameModule>("MainFrame"))
                {
                    UE_LOG(LogTemp, Display, TEXT("QA02Close id=%s owned=%d"), *Id, int32(ExitOwned));
                    Frame->RequestCloseEditor();
                }
            }
            return false;
        }
        if (Now-Started > 60 || Foreign || (Watch && Watch->Interrupted)) return Finish(TEXT("FAIL timeout/input"));
        if (!GEditor || Now-Started < 2 || !FSlateApplication::IsInitialized()) return true;
        if (Window && !Requested)
        {
            auto* Frame = FModuleManager::GetModulePtr<IMainFrameModule>("MainFrame");
            if (!Frame || !Frame->GetParentWindow()) return true;
            auto Parent = Frame->GetParentWindow();
            if (!Parent->GetNativeWindow()) return true;
            if (!MainReady) { Main = Parent; MainReady = Now; }
            if (Main.Pin() != Parent) return Finish(TEXT("FAIL main changed"));
            auto& Slate = FSlateApplication::Get();
            if (Slate.GetActiveModalWindow() || Slate.AnyMenusVisible()) return Finish(TEXT("FAIL popup"));
            if (!LastProbe || Now-LastProbe >= 1 || ActiveMain())
            {
                UE_LOG(LogTemp, Display, TEXT("QA02Main id=%s wait=%.3f process=%d native=%d slate=%d active=%d top=%d passive=%d"),
                    *Id, Now-MainReady, int32(FPlatformApplicationMisc::IsThisApplicationForeground()),
                    int32(Parent->GetNativeWindow()->IsForegroundWindow()), int32(Slate.IsActive()),
                    int32(Parent->IsActive()), int32(Parent==Slate.GetActiveTopLevelWindow()), int32(ObserveOnly));
                LastProbe = Now;
            }
            if (ObserveOnly)
            {
                // Never let default PIE request mouse control in the passive blank-host trial.
                if (GetDefault<ULevelEditorPlaySettings>()->GameGetsMouseControl)
                    return Finish(TEXT("FAIL automatic mouse capture"));
            }
            else if (!ActiveMain())
            {
                if (Now-MainReady < 20) return true;
                UE_LOG(LogTemp, Display, TEXT("QA02Inactive id=%s wait=%.3f"), *Id, Now-MainReady);
                return Finish(TEXT("FAIL inactive main"));
            }
        }
        if (SawEnd || (!ObserveOnly && Interrupted())) return Finish(TEXT("FAIL interrupted"));
        if (FSlateApplication::Get().GetActiveModalWindow()) return Finish(TEXT("FAIL modal"));
        if (!Requested)
        {
            if (GEditor->PlayWorld || GEditor->IsPlaySessionInProgress()) return Finish(TEXT("FAIL existing"));
            auto* Map = GEditor->GetEditorWorldContext().World();
            if (!Map || Map->GetPackage()->GetName() != (FString(FApp::GetProjectName()) == TEXT("Doupo")
                ? TEXT("/Game/Doupo/Maps/L_Training") : TEXT("/Engine/Maps/Templates/Template_Default")))
                return Finish(TEXT("FAIL map"));
            auto* Subsystem = GEditor->GetEditorSubsystem<ULevelEditorSubsystem>();
            if (!Subsystem) return true;
            InitialWorld = Map;
            Requested = true;
            FEditorDelegates::EndPIE.AddRaw(this,&FSlatePlayModule::EndPIE);
            UE_LOG(LogTemp, Display, TEXT("QA02Origin id=%s mode=%s host=%d null=%d"), *Id,
                ObserveOnly ? TEXT("ObserveOnly") : TEXT("EditorSlate"),
                int32(FString(FApp::GetProjectName())==TEXT("QA02Host")), int32(GUsingNullRHI));
            Subsystem->EditorRequestBeginPlay();
            return true;
        }
        UWorld* World = GEditor->PlayWorld;
        auto* V = World ? World->GetGameViewport() : nullptr;
        auto* PC = World ? World->GetFirstPlayerController() : nullptr;
        const auto Widget = V ? V->GetGameViewportWidget() : nullptr;
        if (ObserveOnly)
        {
            if (FSlateApplication::Get().AnyMenusVisible()) return Finish(TEXT("FAIL menu"));
            if (!PC || !Widget || !V->Viewport || V->Viewport->GetSizeXY().GetMin()<100)
                return Ready ? Finish(TEXT("FAIL passive viewport")) : true;
            if (FSlateApplication::Get().FindWidgetWindow(Widget.ToSharedRef()) != Main.Pin())
                return Finish(TEXT("FAIL passive owner"));
            if (!Ready)
            {
                Client = V;
                Target = Widget;
                Ready = Now;
                UE_LOG(LogTemp, Display, TEXT("QA02Passive id=%s map=%s size=%s focus=%d input=0"), *Id,
                    *World->GetMapName(), *V->Viewport->GetSizeXY().ToString(), int32(Widget->HasKeyboardFocus()));
                return true;
            }
            if (V!=Client.Get() || Widget!=Target.Pin()) return Finish(TEXT("FAIL passive change"));
            // A global screenshot request can be consumed by the previous editor viewport.
            if (Now-Ready < 2 || World->GetTimeSeconds()<1) return true;
            FViewport* Game = V->Viewport;
            if (Game->GetClient()!=V || !Game->GetRenderTargetTexture().IsValid())
                return Finish(TEXT("FAIL passive target"));
            const FIntPoint Size = Game->GetSizeXY();
            TArray<FColor> Pixels;
            if (!GetViewportScreenShot(Game, Pixels, FIntRect(FIntPoint::ZeroValue,Size))
                || Pixels.Num()!=Size.X*Size.Y) return Finish(TEXT("FAIL passive pixels"));
            for (FColor& Pixel : Pixels) Pixel.A = 255;
            TArray64<uint8> Png;
            FImageUtils::PNGCompressImageArray(Size.X, Size.Y,
                TArrayView64<const FColor>(Pixels.GetData(), Pixels.Num()), Png);
            if (Png.IsEmpty() || !FFileHelper::SaveArrayToFile(Png, *Shot(0)))
                return Finish(TEXT("FAIL passive png"));
            UE_LOG(LogTemp, Display, TEXT("QA02Readback id=%s viewport=game age=%.3f size=%s"), *Id, Now-Ready, *Size.ToString());
            return Finish(TEXT("PLAY_ONLY"));
        }
        if (!Ready)
        {
            if (!PC || !Widget || !V->Viewport || World->GetTimeSeconds() < 0.5f) return true;
            if (!GUsingNullRHI && V->Viewport->GetSizeXY().GetMin() < 100) return true;
            UE_LOG(LogTemp, Display, TEXT("QA02Initial size=%s focus=%d"), *V->Viewport->GetSizeXY().ToString(), int32(Widget->HasKeyboardFocus()));
            if (GUsingNullRHI && V->Viewport->GetSizeXY()==FIntPoint::ZeroValue)
                return Finish(TEXT("PIE_ONLY zero_size"));
            if (Window && FSlateApplication::Get().FindWidgetWindow(Widget.ToSharedRef()) != Main.Pin())
                return Finish(TEXT("FAIL viewport owner"));
            // One Slate-only initialization after natural focus has had a chance. Never retry.
            if (!Widget->HasKeyboardFocus() && (Own || Isolated || (ActiveMain() && !Interrupted())))
            {
                UE_LOG(LogTemp, Display, TEXT("QA02Focus id=%s initial=1"), *Id);
                FSlateApplication::Get().SetKeyboardFocus(Widget, EFocusCause::SetDirectly);
            }
            if (Interrupted() || !Widget->HasKeyboardFocus()) return Finish(TEXT("FAIL initial focus"));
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
        const bool Training = FString(FApp::GetProjectName()) == TEXT("Doupo");
        const bool Offscreen = FParse::Param(Cmd,TEXT("RenderOffscreen"));
        Isolated = FParse::Param(Cmd,TEXT("QA02Isolated"));
        ExitOwned = Training && FParse::Param(Cmd,TEXT("QA02ExitOwned"));
        ObserveOnly = FParse::Param(Cmd,TEXT("QA02ObserveOnly"));
        if (Training)
        {
            if (!GConfig || GUsingNullRHI || FParse::Param(Cmd,TEXT("QA02OwnHost")) ||
                FParse::Param(Cmd,TEXT("QA02CloseBlank")) || (Isolated && ObserveOnly) ||
                Isolated!=Offscreen || Isolated!=FParse::Param(Cmd,TEXT("unattended")) ||
                Isolated==FParse::Param(Cmd,TEXT("QA02Window"))) return;
            constexpr const TCHAR* Section = TEXT("/Script/EngineSettings.GameMapsSettings");
            constexpr const TCHAR* Map = TEXT("/Game/Doupo/Maps/L_Training.L_Training");
            FString EditorMap, GameMap, Mode;
            GConfig->GetString(Section,TEXT("EditorStartupMap"),EditorMap,GEngineIni);
            GConfig->GetString(Section,TEXT("GameDefaultMap"),GameMap,GEngineIni);
            GConfig->GetString(Section,TEXT("GlobalDefaultGameMode"),Mode,GEngineIni);
            if (EditorMap!=Map || GameMap!=Map || Mode!=TEXT("/Script/Doupo.TrainingGameMode")) return;
            TArray<FString> Tokens, Switches;
            FCommandLine::Parse(Cmd,Tokens,Switches);
            if (!Tokens.IsEmpty()) return; // use the unmodified startup map
            TSet<FString> Seen;
            for (FString Arg : Switches)
            {
                FString Name, Value;
                if (Arg.Split(TEXT("="), &Name, &Value)) Arg = Name;
                Arg.ToLowerInline();
                static const TSet<FString> Allowed = {
                    TEXT("plugin"), TEXT("enableplugins"), TEXT("qa02slate"), TEXT("abslog"),
                    TEXT("qa02window"), TEXT("qa02observeonly"), TEXT("qa02isolated"), TEXT("qa02exitowned"),
                    TEXT("renderoffscreen"), TEXT("unattended"), TEXT("nop4"), TEXT("nosplash"),
                    TEXT("nolivecoding"), TEXT("norestoreopenassets"), TEXT("noanalytics")
                };
                if (!Allowed.Contains(Arg) || Seen.Contains(Arg) ||
                    (Arg==TEXT("enableplugins") && Value!=TEXT("SlatePlay")) ||
                    (Arg==TEXT("plugin") && !Value.EndsWith(TEXT("SlatePlay.uplugin")))) return;
                Seen.Add(Arg);
            }
            if (!Seen.Contains(TEXT("plugin")) || !Seen.Contains(TEXT("enableplugins"))) return;
        }
        else if (!Blank || Isolated) return;
        Own = Blank && Offscreen && FParse::Param(Cmd,TEXT("QA02OwnHost")) && FParse::Param(Cmd,TEXT("unattended"));
        Window = !Offscreen && FParse::Param(Cmd,TEXT("QA02Window")) && !GUsingNullRHI
            && !FParse::Param(Cmd,TEXT("unattended")) && !FParse::Param(Cmd,TEXT("QA02OwnHost"));
        if (!Own && !Window && !Isolated) return;
        Closing = Window && Blank && FParse::Param(Cmd,TEXT("QA02CloseBlank"));
        if (ObserveOnly && !Closing && !(Training && Window)) return;
        if (FParse::Value(Cmd,TEXT("-Seconds="),Started) || FParse::Param(Cmd,TEXT("benchmark"))) return;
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
        FEditorDelegates::EndPIE.RemoveAll(this);
        Disarm();
    }
};
IMPLEMENT_MODULE(FSlatePlayModule, SlatePlay)
