#include "TrainingGameMode.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Training/TrainingPawn.h"
#include "Editor.h"
#include "Misc/PackageName.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "NiagaraComponent.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "Engine/LevelStreaming.h"
#include "GameFramework/InputSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace Doupo::Training
{
static void SendToViewport(UGameViewportClient* View, FKey Key, EInputEvent Event)
{
    const FInputDeviceId Device = IPlatformInputDeviceMapper::Get().GetDefaultInputDevice();
    const bool Axis = Event==IE_Axis;
    auto Args = FInputKeyEventArgs::CreateSimulated(Key,Event,Axis ? 24.f : float(Event!=IE_Released),
        Axis ? 1 : -1,Device,false,View->Viewport);
    if (Axis) View->InputAxis(Args);
    else View->InputKey(Args);
}

// Hold back the real streaming level. Drive the first available input tick,
// including the transition tick where a loading-screen tap must be discarded.
class FStreamEntry : public IAutomationLatentCommand
{
    FAutomationTestBase& Test;
    FDelegateHandle Handle;
    TWeakObjectPtr<ULevelStreaming> Court;
    double Deadline = 0;
    int Phase = 0, Hidden = 0, Trial = 0;
    bool Done = false;
    void Probe(UWorld* World,ELevelTick,float Dt)
    {
        if (Done || World!=GEditor->PlayWorld || Dt<=0 || !Court.IsValid()) return;
        UGameViewportClient* View = World->GetGameViewport();
        auto* PC = World->GetFirstPlayerController();
        ATrainingPawn* Pawn = PC ? Cast<ATrainingPawn>(PC->GetPawn()) : nullptr;
        if (!Pawn || !View || !View->Viewport) return;
        const auto& S = Pawn->GetLoop();
        auto Key = [View](FKey K,EInputEvent E) { SendToViewport(View,K,E); };
        auto Tap = [&](FKey K) { Key(K,IE_Pressed); Key(K,IE_Released); };
        if (!Pawn->IsReady())
        {
            if (Phase!=0) return;
            ++Hidden;
            if (Trial==0 && Hidden==2) Pawn->AgeStartupForTest();
            if (Trial==0 && Hidden==5)
                Test.TestTrue(TEXT("Delayed level after 30 seconds remains recoverable"),
                    Pawn->GetEntry()==ETrainingEntry::StreamTimeout);
            Tap(EKeys::LeftControl);
            Tap(EKeys::Tab);
            Tap(EKeys::F5);
            Tap(EKeys::Two);
            Tap(EKeys::H);
            if (Hidden==6) Court->SetShouldBeVisible(true);
            return;
        }
        if (Phase==0)
        {
            if (!Hidden) return;
            Test.TestTrue(TEXT("Loading edges never leak into play"),
                Court->IsLevelVisible() && Hidden>=6 && S.Round==Trial+1 && S.Id==0 &&
                !S.Airborne && !S.Camera.Locked && S.Guide.Step==ELesson::Approach);
            if (Trial==0)
            {
                const auto* Settings = GetDefault<UInputSettings>();
                Test.TestTrue(TEXT("Interactive profile captures the initial mouse click"),
                    Settings->DefaultViewportMouseCaptureMode==EMouseCaptureMode::CapturePermanently_IncludingInitialMouseDown &&
                    Settings->DefaultViewportMouseLockMode==EMouseLockMode::LockOnCapture);
                // GameViewportClient deliberately suppresses capture without rendering
                // and never locks the user's mouse to an invisible window.
                const bool Render = FApp::CanEverRender();
                const bool Offscreen = FSlateApplication::Get().IsRenderingOffScreen();
                Test.AddInfo(FString::Printf(TEXT("M1Mouse render=%d offscreen=%d capture=%d lock=%d"),
                    Render,Offscreen,int(View->GetMouseCaptureMode()),int(View->GetMouseLockMode())));
                Test.TestTrue(TEXT("Viewport respects headless and offscreen overrides"),
                    View->GetMouseCaptureMode()==(Render ? EMouseCaptureMode::CapturePermanently_IncludingInitialMouseDown : EMouseCaptureMode::NoCapture) &&
                    View->GetMouseLockMode()==(Render && !Offscreen ? EMouseLockMode::LockOnCapture : EMouseLockMode::DoNotLock));
                Key(EKeys::W,IE_Pressed);
                Tap(EKeys::LeftControl);
                Key(EKeys::MouseX,IE_Axis);
            }
            else if (Trial==1)
            {
                Tap(EKeys::One);
                Key(EKeys::Tab,IE_Pressed);
            }
            else
            {
                Key(EKeys::F5,IE_Pressed);
                Tap(EKeys::LeftControl);
                Tap(EKeys::One);
                Tap(EKeys::Tab);
            }
        }
        if (Phase==1)
        {
            if (!Trial)
            {
                Key(EKeys::W,IE_Released);
                Test.TestTrue(TEXT("First viewport Ctrl + W + mouse"),S.Airborne && S.P.Y<350 && S.Camera.Yaw>-89);
            }
            else if (Trial==1)
            {
                Test.TestTrue(TEXT("First viewport 1 + Tab"),S.Move==EMove::Pull && S.Id==1 && S.Camera.Locked);
                Key(EKeys::Tab,IE_Repeat);
            }
            else
            {
                Test.TestTrue(TEXT("First viewport F5 wins the frame"),S.Round==4 && !S.Airborne && !S.Camera.Locked && !S.Id);
                Key(EKeys::F5,IE_Repeat);
                Key(EKeys::H,IE_Pressed);
            }
        }
        if (Phase==2)
        {
            if (Trial==1)
            {
                Test.TestTrue(TEXT("Holding Tab only locks once"),S.Camera.Locked && S.Id==1);
                Key(EKeys::Tab,IE_Released);
            }
            if (Trial==2)
            {
                Test.TestTrue(TEXT("Holding F5 across H"),S.Round==4 && S.Guide.Step==ELesson::Free);
                Key(EKeys::F5,IE_Released);
                Key(EKeys::H,IE_Repeat);
            }
            else Tap(EKeys::F5);
        }
        if (Trial==2 && Phase==3)
        {
            Test.TestTrue(TEXT("Holding H only switches once"),S.Round==4 && S.Guide.Step==ELesson::Free);
            Key(EKeys::H,IE_Repeat);
            Tap(EKeys::F5);
        }
        if (Phase==3+int(Trial==2))
        {
            Test.TestTrue(TEXT("Held H across F5 preserves mode and view"),
                S.Round==Trial+2+int(Trial==2) && S.Guide.Step==(Trial==2 ? ELesson::Free : ELesson::Approach) &&
                !View->EngineShowFlags.ShaderComplexity && S.Buffer==EMove::Idle && S.Id==0 && !S.Airborne);
            Test.AddInfo(FString::Printf(TEXT("M1Entry trial=%d hidden=%d round=%d viewport=1"),Trial,Hidden,S.Round));
            if (++Trial==3) { Key(EKeys::H,IE_Released); Done = true; return; }
            Phase = Hidden = 0;
            Court->SetShouldBeVisible(false);
            return;
        }
        ++Phase;
    }
public:
    explicit FStreamEntry(FAutomationTestBase& Owner) : Test(Owner) {}
    ~FStreamEntry() { FWorldDelegates::OnWorldPostActorTick.Remove(Handle); }
    bool Update() override
    {
        if (Done) return true;
        if (!Deadline) Deadline = FPlatformTime::Seconds()+25;
        if (FPlatformTime::Seconds()>Deadline)
        {
            Test.AddError(FString::Printf(TEXT("Stream entry timeout trial=%d phase=%d hidden=%d"),Trial,Phase,Hidden));
            return true;
        }
        UWorld* World = GEditor->PlayWorld;
        if (!World || !World->HasBegunPlay() || Handle.IsValid()) return false;
        if (!FPackageName::DoesPackageExist(TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit")))
        {
            Test.AddInfo(TEXT("M1Entry skipped without Moonlit"));
            return true;
        }
        if (World->GetStreamingLevels().Num()!=1) return false;
        Court = World->GetStreamingLevels()[0];
        Court->SetShouldBeVisible(false);
        Handle = FWorldDelegates::OnWorldPostActorTick.AddRaw(this,&FStreamEntry::Probe);
        return false;
    }
};

// Routes engine key events through the local controller, independently of the deterministic replay.
class FExercisePIE : public IAutomationLatentCommand
{
    FAutomationTestBase& Test;
    double Deadline = 0;
    int32 Step = 0;
    const int32 Session;
    int32 Cycles = 1;
    int32 Completed = 0;
    int32 Resets = 0;
    bool JumpPressed = false;
    TWeakObjectPtr<ATrainingPawn> OriginalPawn;
    FVector Start;

    // Check the actual scene after each F5, not just the combat counters.
    void CheckReset(ATrainingPawn* Pawn)
    {
        const bool Level = FPackageName::DoesPackageExist(TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit"));
        const bool Mesh = FPackageName::DoesPackageExist(TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/SM_TrainingTarget"));
        UWorld* World = Pawn->GetWorld();
        const FLoop& S = Pawn->GetLoop();
        int32 Players = 0, Targets = 0, TransientMeshes = 0, Residue = 0;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (It->IsA<ATrainingPawn>()) ++Players;
            TInlineComponentArray<UStaticMeshComponent*> Meshes(*It);
            for (UStaticMeshComponent* Part : Meshes)
            {
                if (Part->GetStaticMesh() && (Part->GetStaticMesh()->GetFName()==TEXT("SM_TrainingTarget") || (!Mesh && Part->GetFName()=="WoodTarget")))
                {
                    ++Targets;
                    Test.TestTrue(TEXT("Reset restores the visible movable target"),
                        Part->GetOwner()==Pawn && Part->IsVisible() && Part->GetComponentLocation().Equals(S.T+FVector(0,0,Mesh ? 0 : 80),.01));
                }
                if (Part->GetOwner()==Pawn && (Part->GetFName()==TEXT("PullThread") || Part->GetFName()==TEXT("GroundWave")))
                {
                    ++TransientMeshes;
                    if (Part->IsVisible()) ++Residue;
                }
            }
        }
        TInlineComponentArray<UNiagaraComponent*> Effects(Pawn);
        for (const UNiagaraComponent* Part : Effects)
            if (Part->IsActive() || Part->IsVisible()) ++Residue;

        Test.TestTrue(TEXT("F5 preserves one court and the original player"),
            World->GetStreamingLevels().Num()==int(Level) && Players==1 && OriginalPawn.Get()==Pawn);
        Test.TestTrue(TEXT("F5 clears the six Niagara components, thread and wave"),
            Effects.Num()==(FParse::Param(FCommandLine::Get(),TEXT("M1NoFX")) ? 0 : 6) && TransientMeshes==2 && Residue==0);
        Test.TestTrue(TEXT("F5 restores the start positions and clears the impact"),
            Targets==1 && S.P.Equals(FVector(0,350,0),.01) && S.T.Equals(FVector(0,-200,0),.01) &&
            Pawn->LastImpact<0 && Pawn->LastDamage==0);
        Test.TestTrue(TEXT("F5 clears the hit, cooldown and follow-up state"),
            S.Hits==0 && S.Damage==0 && S.Chains==0 && S.Id==0 && S.ChainUntil<0 && S.BufferedUntil<0 &&
            S.PullCD==0 && S.BurstCD==0 && S.DodgeCD==0 && !S.Camera.Locked);
        Test.AddInfo(FString::Printf(TEXT("M1World session=%d round=%d players=%d targets=%d levels=%d fx=%d residue=%d"),
            Session,S.Round,Players,Targets,World->GetStreamingLevels().Num(),Effects.Num(),Residue));
        ++Resets;
    }

    void Capture(const TCHAR* Label) const
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("M1PIEShots")) ||
            FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))) return;
        const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("M1/PIE"));
        IFileManager::Get().MakeDirectory(*Dir,true);
        const FString Name = FString::Printf(TEXT("PIE_%d_%s.png"),Session,Label);
        FScreenshotRequest::RequestScreenshot(Dir/Name,false,false);
    }
public:
    FExercisePIE(FAutomationTestBase& Owner,int32 Run) : Test(Owner),Session(Run)
    {
        FParse::Value(FCommandLine::Get(),TEXT("M1PIECycles="),Cycles);
        Cycles = FMath::Clamp(Cycles,1,20);
    }
    virtual bool Update() override
    {
        if (!Deadline) Deadline = FPlatformTime::Seconds()+35;
        if (FPlatformTime::Seconds()>Deadline)
        {
            Test.AddError(FString::Printf(TEXT("PIE timeout session=%d cycle=%d step=%d"),Session,Completed+1,Step));
            return true;
        }
        UWorld* World = GEditor->PlayWorld;
        if (!World || !World->HasBegunPlay()) return false;
        auto* PC = Cast<ATrainingController>(World->GetFirstPlayerController());
        ATrainingPawn* Pawn = PC ? Cast<ATrainingPawn>(PC->GetPawn()) : nullptr;
        if (!Pawn || !Pawn->IsReady()) return false;
        const FLoop& S = Pawn->GetLoop();
        UGameViewportClient* View = World->GetGameViewport();
        if (!View || !View->Viewport) return false;
        auto Key = [View](FKey K, bool Down)
        {
            SendToViewport(View,K,Down ? IE_Pressed : IE_Released);
        };
        auto Tap = [&](FKey K) { Key(K,true); Key(K,false); };
        const int32 RoundBase = Completed*4;
        switch (Step)
        {
        case 0:
            Test.TestTrue(TEXT("PIE defaults"),S.Round==RoundBase+1 && S.Guide.Step==ELesson::Approach && !S.Camera.Locked);
            Test.TestTrue(TEXT("Player HUD"),IsValid(Cast<ATrainingHUD>(PC->GetHUD())));
            Test.TestTrue(TEXT("Spawn eye"),PC->PlayerCameraManager->GetCameraLocation().Equals(S.Camera.Eye,1.));
            Start = S.P;
            if (!Completed)
            {
                OriginalPawn = Pawn;
                Capture(TEXT("Spawn"));
            }
            Key(EKeys::W,true);
            SendToViewport(View,EKeys::MouseX,IE_Axis);
            break;
        case 1:
            if (S.P.Y>Start.Y-12) return false;
            Key(EKeys::W,false);
            Test.TestTrue(TEXT("Mouse X changes yaw"),S.Camera.Yaw>-89);
            Tap(EKeys::Tab);
            Tap(EKeys::H);
            break;
        case 2:
            if (!S.Camera.Locked || S.Guide.Step!=ELesson::Free) return false;
            Tap(EKeys::MiddleMouseButton);
            Tap(EKeys::LeftMouseButton);
            break;
        case 3:
            if (S.Move!=EMove::Punch1) return false;
            Test.TestFalse(TEXT("Middle unlock"),S.Camera.Locked);
            Tap(EKeys::F5);
            Tap(EKeys::Two);
            break;
        case 4:
            if (S.Round!=RoundBase+2) return false;
            CheckReset(Pawn);
            Test.TestTrue(TEXT("F5 beats same-frame burst"),S.Stage==EStage::Ready && S.Damage==0 && S.BurstCD==0 && S.Guide.Step==ELesson::Free);
            Test.TestTrue(TEXT("F5 keeps lit viewport"),World->GetGameViewport() &&
                !World->GetGameViewport()->EngineShowFlags.ShaderComplexity);
            Tap(EKeys::One);
            break;
        case 5:
            if (S.Hits!=1) return false;
            Tap(EKeys::Two);
            break;
        case 6:
            if (!S.Chains) return false;
            Test.TestTrue(TEXT("PIE combo"),S.Damage==85 && S.Hits==2 && FMath::IsNearlyEqual(S.Distance(),170.,.01));
            Tap(EKeys::F5);
            break;
        case 7:
            if (S.Round!=RoundBase+3) return false;
            if (!JumpPressed)
            {
                CheckReset(Pawn);
                Tap(EKeys::LeftControl);
                JumpPressed = true;
                return false;
            }
            if (S.Airborne)
            {
                Test.TestTrue(TEXT("PIE Ctrl moves the actual capsule"),FMath::IsNearlyEqual(Pawn->GetActorLocation().Z,90.+S.Height,.01));
                return false;
            }
            if (S.LandedAt<0) return false;
            Test.TestTrue(TEXT("PIE Ctrl lands on the floor"),S.Height==0 && S.VerticalSpeed==0 && FMath::IsNearlyEqual(Pawn->GetActorLocation().Z,90.,.01));
            Test.AddInfo(FString::Printf(TEXT("M1PIE Ctrl session=%d landed=%.6f"),Session,S.LandedAt));
            JumpPressed = false;
            Tap(EKeys::SpaceBar);
            break;
        case 8:
            if (S.Stage!=EStage::Dodge) return false;
            Tap(EKeys::F5);
            break;
        case 9:
            if (S.Round!=RoundBase+4) return false;
            CheckReset(Pawn);
            Test.TestTrue(TEXT("PIE dodge reset"),S.DodgeCD==0 && S.Stage==EStage::Ready && S.Hits==0);
            // Return from free practice. The rest of this session uses only
            // simulated key edges and observations from the live player pawn.
            Tap(EKeys::H);
            Tap(EKeys::Tab);
            Key(EKeys::W,true);
            break;
        case 10:
            if (S.Guide.Step!=ELesson::Punch || S.Distance()>S.StopDistance+.01) return false;
            Key(EKeys::W,false);
            Tap(EKeys::LeftMouseButton);
            break;
        case 11:
        case 12:
            if (S.Guide.Punches!=Step-10) return false;
            Tap(EKeys::LeftMouseButton);
            break;
        case 13:
            if (S.Guide.Step!=ELesson::Retreat || S.Stage!=EStage::Recovery) return false;
            Test.TestTrue(TEXT("PIE three punches"),S.Hits==3 && S.Damage==100);
            Key(EKeys::S,true);
            Tap(EKeys::SpaceBar);
            break;
        case 14:
            if (S.Stage!=EStage::Dodge && S.Guide.Step!=ELesson::Pull) return false;
            Key(EKeys::S,false);
            break;
        case 15:
            if (S.Guide.Step!=ELesson::Pull) return false;
            Test.TestTrue(TEXT("PIE S+Space opens distance"),S.Distance()>S.Rules.PullStop && S.Guide.Dodged);
            Tap(EKeys::One);
            break;
        case 16:
            if (S.Guide.Step!=ELesson::Finish || S.ChainUntil<0) return false;
            Test.TestTrue(TEXT("PIE pulled post"),S.Hits==4 && S.Damage==130);
            Tap(EKeys::Two);
            break;
        case 17:
            if (S.Guide.Step!=ELesson::Complete) return false;
            Test.TestTrue(TEXT("PIE five-step tutorial"),S.Hits==5 && S.Damage==185 && S.Chains==1);
            if (Completed+1==Cycles)
            {
                Test.AddInfo(FString::Printf(TEXT("M1PIE session=%d steps=5 hits=%d damage=%d chains=%d"),Session,S.Hits,S.Damage,S.Chains));
                Capture(TEXT("Complete"));
            }
            break;
        case 18:
            if (S.Stage!=EStage::Ready) return false;
            Key(EKeys::LeftMouseButton,true);
            Tap(EKeys::F5);
            break;
        default:
            if (S.Round!=RoundBase+5 || S.Real<.16) return false;
            CheckReset(Pawn);
            Test.TestTrue(TEXT("PIE F5 returns to first step without a held-key attack"),
                S.Guide.Step==ELesson::Approach && S.Stage==EStage::Ready && S.Hits==0 &&
                S.Damage==0 && S.Id==0 && S.PullCD==0 && S.BurstCD==0 && !S.Camera.Locked);
            Key(EKeys::LeftMouseButton,false);
            ++Completed;
            if (Cycles>1)
                Test.AddInfo(FString::Printf(TEXT("M1Cycle session=%d index=%d round=%d resets=%d"),Session,Completed,S.Round,Resets));
            if (Completed<Cycles)
            {
                Step = 0;
                Deadline = 0;
                return false;
            }
            Test.AddInfo(TEXT("M1PIE movement, locks, H, free combo, full tutorial and resets passed"));
            return true;
        }
        ++Step;
        return false;
    }
};

// Deliver complete edges through the same game viewport as a local player.
// Read the pawn only, and wait for each input to reach its next controller tick.
class FTapDodge : public IAutomationLatentCommand
{
    FAutomationTestBase& Test;
    int Step=0, Round=0;
    double Deadline=0., Prev=-1.;
public:
    static void Shot(const TCHAR* Label)
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("M1PIEShots")) || GUsingNullRHI) return;
        const FString Dir=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("M1/PIE"));
        IFileManager::Get().MakeDirectory(*Dir,true);
        FScreenshotRequest::RequestScreenshot(Dir/FString::Printf(TEXT("PIE_Edge_%s.png"),Label),false,false);
    }
    explicit FTapDodge(FAutomationTestBase& In) : Test(In) {}
    bool Update() override
    {
        if (!Deadline) Deadline=FPlatformTime::Seconds()+40.;
        if (FPlatformTime::Seconds()>Deadline)
        {
            Test.AddError(FString::Printf(TEXT("M1KeyEdge timeout step=%d"),Step));
            return true;
        }
        UWorld* World=GEditor->PlayWorld;
        if (!World) return false;
        auto* PC=World->GetFirstPlayerController();
        auto* Pawn=PC ? Cast<ATrainingPawn>(PC->GetPawn()) : nullptr;
        auto* View=World->GetGameViewport();
        if (!Pawn || !Pawn->IsReady() || !View || !View->Viewport) return false;
        const FLoop& S=Pawn->GetLoop();
        if (Round==S.Round && Prev==S.Real) return false;
        Round=S.Round;
        Prev=S.Real;
        auto Key=[&](FKey K,bool Down) { SendToViewport(View,K,Down ? IE_Pressed : IE_Released); };
        auto Tap=[&](FKey K) { Key(K,true); Key(K,false); };
        auto Check=[&](const TCHAR* Case,bool Pass)
        {
            UE_LOG(LogTemp,Display,TEXT("M1KeyEdge case=%s round=%d id=%d axis=(%.3f,%.3f) d=%.2f pass=%d"),
                Case,S.Round,S.Id,S.DodgeAxis.X,S.DodgeAxis.Y,S.Distance(),Pass);
            Test.TestTrue(Case,Pass);
        };
        switch (Step)
        {
        case 0: if (S.Guide.Step==ELesson::Free) Tap(EKeys::H); break;
        case 1: Tap(EKeys::Tab); Key(EKeys::W,true); break;
        case 2:
            if (S.Guide.Step!=ELesson::Punch || S.Distance()>S.StopDistance+.01) return false;
            Key(EKeys::W,false); Tap(EKeys::LeftMouseButton); break;
        case 3: case 4:
            if (S.Guide.Punches!=Step-2) return false;
            Tap(EKeys::LeftMouseButton); break;
        case 5:
            if (S.Hits!=3 || S.Stage!=EStage::Ready) return false;
            Key(EKeys::S,true); break;
        case 6:
            Tap(EKeys::SpaceBar); Key(EKeys::S,false); break;
        case 7:
            Check(TEXT("three-held-release"),S.DodgeCD>0 && S.DodgeAxis.Y>.999);
            Tap(EKeys::F5); break;
        case 8:
            Key(EKeys::S,true); Tap(EKeys::SpaceBar); Key(EKeys::S,false); break;
        case 9:
            Check(TEXT("same-tick-release"),S.DodgeCD>0 && S.DodgeAxis.Y>.999);
            Tap(EKeys::F5); break;
        case 10: Tap(EKeys::SpaceBar); Key(EKeys::S,true); break;
        case 11:
            Check(TEXT("neutral-before-S"),S.DodgeCD>0 && S.DodgeAxis.Y<-.999);
            Key(EKeys::S,false); Tap(EKeys::F5); break;
        case 12:
            Key(EKeys::A,true); Key(EKeys::S,true); Tap(EKeys::SpaceBar);
            Key(EKeys::A,false); Key(EKeys::S,false); break;
        case 13:
            Check(TEXT("diagonal-release"),S.DodgeCD>0 && S.DodgeAxis.Y>.70 && S.DodgeAxis.X<-.70);
            Tap(EKeys::F5); break;
        case 14:
            Key(EKeys::S,true); Tap(EKeys::SpaceBar); Key(EKeys::S,false); Tap(EKeys::F5); break;
        case 15:
            Check(TEXT("reset-priority"),S.Id==0 && S.DodgeCD==0 && S.P.Y==350);
            Tap(EKeys::LeftControl); break;
        case 16:
            if (!S.Airborne) return false;
            Key(EKeys::S,true); Tap(EKeys::SpaceBar); Key(EKeys::S,false); break;
        case 17:
            Check(TEXT("air-refusal"),S.DodgeCD==0 && S.Airborne && S.P.Y==350);
            Tap(EKeys::F5); break;
        case 18: Tap(EKeys::Tab); Key(EKeys::W,true); break;
        case 19:
            if (S.Guide.Step!=ELesson::Punch || S.Distance()>S.StopDistance+.01) return false;
            Key(EKeys::W,false); Tap(EKeys::LeftMouseButton); break;
        case 20: case 21:
            if (S.Guide.Punches!=Step-19) return false;
            Tap(EKeys::LeftMouseButton); break;
        case 22:
            if (S.Hits!=3 || S.Stage!=EStage::Ready) return false;
            Key(EKeys::S,true); break;
        case 23:
            if (S.Distance()<500.) return false;
            Key(EKeys::S,false); Tap(EKeys::One); break;
        case 24:
            if (S.ChainUntil<0.) return false;
            Check(TEXT("walk-no-dodge"),S.Guide.Step==ELesson::Retreat && !S.Guide.Dodged);
            Shot(TEXT("EarlyPull")); break;
        case 25:
            Tap(EKeys::Two); break;
        case 26:
            if (S.Chains==0) return false;
            Check(TEXT("early-chain"),S.Guide.Step==ELesson::Retreat && S.Guide.Hint.Contains(TEXT("教学还缺后闪")));
            Shot(TEXT("MissingDodge")); break;
        case 27:
            if (S.Stage!=EStage::Ready) return false;
            Key(EKeys::S,true); Tap(EKeys::SpaceBar); Key(EKeys::S,false); break;
        case 28:
            if (S.Guide.Step!=ELesson::Pull) return false;
            if (S.PullCD>0 || S.BurstCD>0 || S.Qi<50.) return false;
            Tap(EKeys::One); break;
        case 29:
            if (S.ChainUntil<0.) return false;
            Tap(EKeys::Two); break;
        case 30:
            if (S.Guide.Step!=ELesson::Complete) return false;
            Check(TEXT("missing-step-recovered"),S.Chains==2 && S.Hits==7 && S.Damage==270);
            Shot(TEXT("Recovered")); break;
        case 31:
            Tap(EKeys::H); break;
        case 32:
            Check(TEXT("free-no-missing-step"),S.Guide.Step==ELesson::Free && S.Guide.Hint.IsEmpty());
            Tap(EKeys::F5); break;
        case 33:
            Check(TEXT("free-reset"),S.Guide.Step==ELesson::Free && S.Id==0 && !S.Guide.Dodged);
            return true;
        }
        ++Step;
        return false;
    }
};

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingPIETest,"Doupo.M1.PIE",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FTrainingPIETest::RunTest(const FString& Parameters)
{
    if (!GEditor || GEditor->PlayWorld || !GEditor->GetEditorWorldContext().World() ||
        !GEditor->GetEditorWorldContext().World()->GetMapName().EndsWith(TEXT("L_Training")))
    {
        AddError(TEXT("Run from L_Training in an idle editor"));
        return false;
    }
    ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
    ADD_LATENT_AUTOMATION_COMMAND(FStreamEntry(*this));
    ADD_LATENT_AUTOMATION_COMMAND(FTapDodge(*this));
    ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
    ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.5f));
    for (int32 Run=0; Run<2; ++Run)
    {
        ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
        ADD_LATENT_AUTOMATION_COMMAND(FExercisePIE(*this,Run+1));
        ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
        ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.5f));
    }
    return true;
}
}
#endif
