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
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace Doupo::Training
{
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
        auto Key = [PC](FKey K, bool Down)
        {
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down ? IE_Pressed : IE_Released,Down ? 1.f : 0.f));
        };
        auto Tap = [&](FKey K) { Key(K,true); Key(K,false); };
        const int32 RoundBase = Completed*4;
        switch (Step)
        {
        case 0:
            if (S.Real<.05) return false;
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
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX,IE_Axis,24.f,1));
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
