#include "Training/TrainingPawn.h"
#include "Components/SkeletalMeshComponent.h"
#include "UnrealClient.h"
#include "NiagaraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

using namespace Doupo::Training;

// Deliberately staged test fixtures. The normal player and Replay never use this path.
// Pose time, hits, collisions and camera follow still run through the playable loop.
void ATrainingPawn::AuditFrame(double Dt)
{
    const int32 Frames = FMath::RoundToInt(1.0/Dt);
    const int32 Slot = Frame/Frames;
    if (FParse::Param(FCommandLine::Get(),TEXT("M1Checks")))
    {
        static const TCHAR* Steps[] = { TEXT("Retreat"),TEXT("Left"),TEXT("Right"),TEXT("Blocked"),
            TEXT("ResetBurst"),TEXT("Decay"),TEXT("Miss"),TEXT("Near"),TEXT("ResetFist") };
        if (Slot>=UE_ARRAY_COUNT(Steps))
        {
            UE_LOG(LogTemp,Display,TEXT("M1Result %s checks=%d errors=%d"),
                AuditErrors ? TEXT("FAIL") : TEXT("PASS"),UE_ARRAY_COUNT(Steps),AuditErrors);
            FPlatformMisc::RequestExit(false);
            return;
        }
        const int32 Index = Frame%Frames;
        if (!Index)
        {
            Loop.Reset();
            Present(Loop.Events[0]);
            if (Slot<3 || Slot==8) Loop.P.Y = Loop.T.Y+108;
            if (Slot<3) { Loop.Camera.Yaw = 90; Loop.Facing = FVector(0,1,0); }
            if (Slot==3) { Loop.P = FVector(75,20,0); Loop.T = FVector(75,-530,0); }
            if (Slot==4 || Slot==5 || Slot==7) Loop.T.Y = Loop.P.Y-220;
            Loop.Camera.Follow = Loop.P;
        }
        FInput In;
        if (Index==Frames/5)
        {
            In.Lock = Slot<3;
            if (Slot==0) { In.Dodge = true; In.Forward = -1; }
            if (Slot==3 || Slot==7) In.Attack = EMove::Pull;
            if (Slot>=4 && Slot<=6) In.Attack = EMove::Burst;
            if (Slot==8) In.Attack = EMove::Punch1;
        }
        if ((Slot==1 || Slot==2) && Index>=Frames/5 && Index<Frames/2) In.Right = Slot==1 ? -1 : 1;
        In.Reset = (Slot==4 || Slot==8) && Index==Frames/2;
        Loop.Advance(In,Dt);
        for (const auto& Cue : Loop.Events) Present(Cue);
        SyncPresentation(Dt);
        if (Slot==0 && Index==Frames/5 && (!Loop.Camera.Locked || Loop.Stage!=EStage::Dodge || Loop.DodgeAxis.Y<.999)) ++AuditErrors;
        if (Wave->IsVisible() && Slot!=4 && Slot!=5) ++AuditErrors;
        if (Thread->IsVisible() && (NoFX || Loop.Stage!=EStage::Travel)) ++AuditErrors;
        if (Index==Frames/2-1 && (Slot==4 || Slot==5 || Slot==8))
        {
            auto* Part = FX[Slot==8 ? 3 : 2].Get();
            if (Loop.Hits!=1 || (Part && !Part->IsActive()) ||
                Wave->IsVisible()!=(Slot!=8 && WaveMaterial!=nullptr)) ++AuditErrors;
        }
        if (In.Reset || Index==Frames-1)
        {
            int Active = 0;
            for (const auto& Part : FX) Active += Part && Part->IsActive();
            if (Active || Thread->IsVisible() || Wave->IsVisible() || WaveStart>=0) ++AuditErrors;
            if (In.Reset && (Loop.Hits || Loop.Stop || Body->GetMorphTarget(TEXT("Fist_L")) ||
                Body->GetMorphTarget(TEXT("Fist_R")) || Body->GetMorphTarget(TEXT("Blink")))) ++AuditErrors;
            if (Index==Frames-1)
            {
                if (Slot==0 && !FMath::IsNearlyEqual(Loop.Distance(),558.,.001)) ++AuditErrors;
                if ((Slot==1 || Slot==2) && (Loop.P.X*(Slot==1 ? -1 : 1)<70 || !FMath::IsNearlyEqual(Loop.Distance(),108.,.001))) ++AuditErrors;
                if (Slot>=3 && Loop.Hits!=int(Slot==5 || Slot==7)) ++AuditErrors;
                UE_LOG(LogTemp,Display,TEXT("M1Checks step=%s distance=%.2f p=%s hits=%d active=%d errors=%d"),
                    Steps[Slot],Loop.Distance(),*Loop.P.ToString(),Loop.Hits,Active,AuditErrors);
                const FString Path = CaptureDir/FString::Printf(TEXT("M1_%02d_%s.png"),Frames,Steps[Slot]);
                FScreenshotRequest::RequestScreenshot(Path,false,false);
            }
        }
        ++Frame;
        return;
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("M1Rocks")))
    {
        const int32 Rock = Slot/3;
        if (!Rocks().IsValidIndex(Rock))
        {
            UE_LOG(LogTemp,Display,TEXT("M1Result %s rocks=%d"),AuditErrors ? TEXT("FAIL") : TEXT("PASS"),Rock);
            FPlatformMisc::RequestExit(false);
            return;
        }
        const int32 Tick = Frame%Frames;
        const double Yaw = 45.+45.*(Slot%3);
        if (Tick==0)
        {
            Loop.Reset();
            Present(Loop.Events[0]);
            const auto& R = Rocks()[Rock];
            Loop.P = FVector(R.Center.X,R.Center.Y+R.Extent.Y+Loop.Rules.Radius+1,0);
            Loop.T = Loop.P+FRotator(0,Yaw,0).Vector()*430;
            Loop.Camera.Yaw = Yaw;
            Loop.Facing = (Loop.T-Loop.P).GetSafeNormal();
            Loop.P.Y += 120;
            Loop.Camera.Follow = Loop.P;
        }
        FInput Walk;
        if (Tick<Frames*.2 || (Tick>=Frames*.5 && Tick<Frames*.9))
        {
            const double Sign = Tick<Frames*.2 ? -1 : 1;
            Walk.Forward = Sign*FMath::Cos(FMath::DegreesToRadians(90.-Yaw));
            Walk.Right = Sign*FMath::Sin(FMath::DegreesToRadians(90.-Yaw));
        }
        const FVector Previous = Loop.Camera.Eye;
        Loop.Advance(Walk,Dt);
        SyncPresentation(Dt);
        const auto& View = Loop.Camera;
        if (Tick>0)
        {
            for (const auto& R : Rocks())
                if (FBox::BuildAABB(R.Center,R.Extent).IsInside(View.Eye)) ++AuditErrors;
            const double Step = FVector::Dist(Previous,View.Eye);
            if (Step>Dt*1800.) ++AuditErrors;
            UE_LOG(LogTemp,Display,TEXT("M1Rock index=%d yaw=%.0f tick=%d pos=%s step=%.2f rise=%.2f"),
                Rock,Yaw,Tick,*View.Eye.ToString(),Step,View.Rise);
        }
        if (Tick==Frames/2-1 || Tick==Frames*2/3 || Tick==Frames-1)
        {
            const FString Path = CaptureDir/FString::Printf(TEXT("M1_R%d_%03d_%02d_%02d.png"),Rock,int(Yaw),Frames,Tick);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        ++Frame;
        return;
    }
    const int32 Case = Slot==18 && Frame%Frames<Frames*.6 ? 17 : Slot;
    const int32 Index = Frame%Frames;
    const double Time = Index*Dt;
    static const TCHAR* Cases[] = { TEXT("Free550"),TEXT("Lock550"),TEXT("Free220"),TEXT("Lock220"),
        TEXT("Free170"),TEXT("Lock170"),TEXT("Punch127"),TEXT("Punch140"),TEXT("Punch168"),TEXT("Punch169"),
        TEXT("Empty"),TEXT("Rock"),TEXT("ExitRock"),TEXT("ResetTravel"),TEXT("ResetImpact"),TEXT("NearPull"),
        TEXT("BlinkOpen"),TEXT("BlinkClosed"),TEXT("BlinkOpenAgain"),TEXT("Punch141") };
    if (Case>=UE_ARRAY_COUNT(Cases))
    {
        UE_LOG(LogTemp,Display,TEXT("M1Result %s audit=%d"),AuditErrors ? TEXT("FAIL") : TEXT("PASS"),UE_ARRAY_COUNT(Cases));
        FPlatformMisc::RequestExit(false);
        return;
    }
    // Append to preserve previous image numbers and the three-frame blink sequence.
    const bool Fist = (Case>=6 && Case<=9) || Case==19;
    const bool Face = Case>=16 && Case<=18;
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
            Loop.P.Y = Loop.T.Y+(Case==19 ? 141 : Gaps[Case-6]);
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
        if (Fist)
        {
            // This set is frontal and grounded. The 141 cm case still
            // connects. The 168 cm sector edge no longer reaches the wood.
            const bool Expected=Loop.Distance()<=Loop.FistReach+26.0001 &&
                (!Loop.FistGeometry || (Case!=8 && Case!=9));
            if (Loop.Hits!=int(Expected)) ++AuditErrors;
        }
        if ((Case==10 || Case==13 || Case==14) && (Loop.Hits || Loop.Trauma || Loop.Stop)) ++AuditErrors;
        if (Case==15 && (Loop.Hits!=1 || Loop.ChainUntil>=0)) ++AuditErrors;
    }
    ++Frame;
}
