#include "TrainingGameMode.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Training/TrainingPawn.h"
#include "Editor.h"
#include "Engine/GameViewportClient.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationEditorCommon.h"
#include "Tests/AutomationCommon.h"

namespace Doupo::Training
{
// Routes engine key events through the local controller, independently of the deterministic replay.
class FExercisePIE : public IAutomationLatentCommand
{
    FAutomationTestBase& Test;
    double Deadline = 0;
    int32 Step = 0;
    FVector Start;
public:
    explicit FExercisePIE(FAutomationTestBase& Owner) : Test(Owner) {}
    virtual bool Update() override
    {
        if (!Deadline) Deadline = FPlatformTime::Seconds()+35;
        if (FPlatformTime::Seconds()>Deadline)
        {
            Test.AddError(FString::Printf(TEXT("PIE timed out at input step %d"),Step));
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
        switch (Step)
        {
        case 0:
            if (S.Real<.05) return false;
            Test.TestTrue(TEXT("PIE defaults"),S.Round==1 && S.Guide.Step==ELesson::Approach && !S.Camera.Locked);
            Test.TestTrue(TEXT("Player HUD"),IsValid(Cast<ATrainingHUD>(PC->GetHUD())));
            Test.TestTrue(TEXT("Spawn eye"),PC->PlayerCameraManager->GetCameraLocation().Equals(S.Camera.Eye,1.));
            Start = S.P;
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
            if (S.Round!=2) return false;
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
            if (S.Round!=3) return false;
            Tap(EKeys::SpaceBar);
            break;
        case 8:
            if (S.Stage!=EStage::Dodge) return false;
            Tap(EKeys::F5);
            break;
        default:
            if (S.Round!=4) return false;
            Test.TestTrue(TEXT("PIE dodge reset"),S.DodgeCD==0 && S.Stage==EStage::Ready && S.Hits==0);
            Test.AddInfo(TEXT("M1PIE spawn, movement, mouse, both locks, modes, punch, 1+2, dodge and resets passed"));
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
        ADD_LATENT_AUTOMATION_COMMAND(FExercisePIE(*this));
        ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
        ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.5f));
    }
    return true;
}
}
#endif
