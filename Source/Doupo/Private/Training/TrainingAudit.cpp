#include "Training/TrainingPawn.h"
#include "Components/SkeletalMeshComponent.h"
#include "UnrealClient.h"

using namespace Doupo::Training;

// Deliberately staged test fixtures. The normal player and Replay never use this path.
// Pose time, hits, collisions and camera follow still run through the playable loop.
void ATrainingPawn::AuditFrame(double Dt)
{
    const int32 Frames = FMath::RoundToInt(1.0/Dt);
    const int32 Slot = Frame/Frames;
    const int32 Case = Slot==18 && Frame%Frames<Frames*.6 ? 17 : Slot;
    const int32 Index = Frame%Frames;
    const double Time = Index*Dt;
    static const TCHAR* Cases[] = { TEXT("Free550"),TEXT("Lock550"),TEXT("Free220"),TEXT("Lock220"),
        TEXT("Free170"),TEXT("Lock170"),TEXT("Punch127"),TEXT("Punch140"),TEXT("Punch168"),TEXT("Punch169"),
        TEXT("Empty"),TEXT("Rock"),TEXT("ExitRock"),TEXT("ResetTravel"),TEXT("ResetImpact"),TEXT("NearPull"),
        TEXT("BlinkOpen"),TEXT("BlinkClosed"),TEXT("BlinkOpenAgain") };
    if (Case>=UE_ARRAY_COUNT(Cases))
    {
        UE_LOG(LogTemp,Display,TEXT("M1Result %s audit=%d"),AuditErrors ? TEXT("FAIL") : TEXT("PASS"),UE_ARRAY_COUNT(Cases));
        FPlatformMisc::RequestExit(false);
        return;
    }
    const bool Fist = Case>=6 && Case<=9;
    const bool Face = Case>=16;
    if (Index==0 && Case!=12 && Case!=17 && Case!=18)
    {
        Loop.Reset();
        Present(Loop.Events[0]);
        if (Case<6)
        {
            const double Distances[] = {550,220,170};
            Loop.T.Y = Loop.P.Y-Distances[Case/2];
        }
        if (Fist)
        {
            const double Gaps[] = {127,140,168,169};
            Loop.P.Y = Loop.T.Y+Gaps[Case-6];
        }
        if (Case==10) Loop.Camera.Yaw = 90;
        if (Case==11)
        {
            Loop.P = FVector(-60,-288,0);
            Loop.T = FVector(-60,200,0);
            Loop.Camera.Yaw = 90;
            Loop.Facing = FVector(0,1,0);
        }
        if (Case==15) Loop.T.Y = Loop.P.Y-220;
        if (Face) Loop.Facing = FVector(0,1,0);
        Loop.Camera.Follow = Loop.P;
    }
    auto At = [&](double Second){ return Time+.00001>=Second && Time-Dt+.00001<Second; };
    FInput Input;
    Input.Lock = Case<6 && Case%2 && Index==0;
    if (Fist && At(.6)) Input.Attack = EMove::Punch1;
    if (Case==10 && At(.5)) Input.Attack = EMove::Burst;
    if ((Case==13 || Case==14 || Case==15) && At(.3)) Input.Attack = EMove::Pull;
    Input.Reset = (Case==13 && At(.52)) || (Case==14 && At(.60));
    if (Case==12 && Time<.55) Input.Forward = 1;
    Loop.Advance(Input,Dt);
    for (const auto& Cue : Loop.Events) Present(Cue);
    SyncPresentation(Dt);
    bool CaptureNow = At(.8);
    if (Fist) CaptureNow = At(.82-Dt+1.e-4);
    if (Face)
    {
        const double TargetTime = Case==16 ? .9 : Case==17 ? 2.44 : 2.7;
        CaptureNow = FMath::Abs(Loop.Clock-TargetTime)<Dt*.499;
        Side = false;
        Loop.Camera.Eye = Loop.P+FVector(0,98,157);
        Loop.Camera.Angles = FRotator(0,-90,0);
    }
    if (CaptureNow)
    {
        const FString Path = CaptureDir/FString::Printf(TEXT("M1_%02d_%s.png"),Case,Cases[Case]);
        FScreenshotRequest::RequestScreenshot(Path,false,false);
        UE_LOG(LogTemp,Display,TEXT("M1Audit case=%s d=%.3f p=%s camera=%s arm=%.3f yaw=%.2f hits=%d damage=%d blink=%.2f fists=%.2f,%.2f"),
            Cases[Case],Loop.Distance(),*Loop.P.ToString(),*Loop.Camera.Eye.ToString(),Loop.Camera.Arm,Loop.Camera.Angles.Yaw,
            Loop.Hits,Loop.Damage,Body->GetMorphTarget(TEXT("Blink")),Body->GetMorphTarget(TEXT("Fist_L")),Body->GetMorphTarget(TEXT("Fist_R")));
        if (Fist && (Loop.Hits==1)!=(Loop.Distance()<=Loop.FistReach+26.0001)) ++AuditErrors;
        if ((Case==10 || Case==13 || Case==14) && (Loop.Hits || Loop.Trauma || Loop.Stop)) ++AuditErrors;
        if (Case==15 && (Loop.Hits!=1 || Loop.ChainUntil>=0)) ++AuditErrors;
    }
    ++Frame;
}
