#include "Training/TrainingPawn.h"
#include "TrainingReplay.h"
#include "Animation/AnimSequence.h"
#include "TrainingPose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/LevelStreamingDynamic.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"

using namespace Doupo::Training;

void ATrainingPawn::BeginPlay()
{
    Super::BeginPlay();
    const TCHAR* Args = FCommandLine::Get();
    LogRun();
    FFraming& Rig = Loop.Camera.Framing;
    Rig.Legacy = FParse::Param(Args,TEXT("M1Legacy"));
    // GD-08 first-pass lens with obstacle recovery. Near framing is an opt-in comparison.
    if (!FParse::Param(Args,TEXT("M1CloseView")))
    {
        Rig.FreeArm = 480;
        Rig.LockArm = 580;
        Rig.Height = 170;
        Rig.BasePitch = -14;
        Rig.FarAngle = Rig.CloseAngle = 0;
        Loop.Shoulder = 45;
    }
    else Loop.Shoulder = 100;
    FParse::Value(Args,TEXT("M1Arm="),Rig.FreeArm);
    FParse::Value(Args,TEXT("M1LockArm="),Rig.LockArm);
    FParse::Value(Args,TEXT("M1Height="),Rig.Height);
    FParse::Value(Args,TEXT("M1Pitch="),Rig.BasePitch);
    FParse::Value(Args,TEXT("M1Far="),Rig.FarAngle);
    FParse::Value(Args,TEXT("M1Close="),Rig.CloseAngle);
    FParse::Value(Args,TEXT("M1Reach="),Loop.FistReach);
    FParse::Value(Args,TEXT("M1Stop="),Loop.StopDistance);
    Loop.StopDistance = FMath::Clamp(Loop.StopDistance,66.,108.);
    FParse::Value(Args,TEXT("M1Shoulder="),Loop.Shoulder);
    Loop.FistReach = FMath::Clamp(Loop.FistReach,10.,200.);
    Loop.Shoulder = FMath::Clamp(Loop.Shoulder,-140.,140.);
    Replay = FParse::Param(Args,TEXT("M1Replay"));
    Motion = Replay && FParse::Param(Args,TEXT("M1Motion"));
    Trace = Motion || FParse::Param(Args,TEXT("M1Trace"));
    Audit = FParse::Param(Args,TEXT("M1Audit"));
    Profile = FParse::Param(Args,TEXT("M1Profile"));
    Shots = FParse::Param(Args,TEXT("M1Shots"));
    Movie = FParse::Param(Args,TEXT("M1Movie"));
    Side = FParse::Param(Args,TEXT("M1Side"));
    HideOverlay = FParse::Param(Args,TEXT("M1Clean"));
    NoFX = FParse::Param(Args,TEXT("M1NoFX"));
    NoShake = FParse::Param(Args,TEXT("M1NoShake"));
    CaptureDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("M1")/(Movie ? TEXT("Frames") : TEXT("Shots")));
    if (Audit) CaptureDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("M1/Audit"));
    if (Audit && FParse::Param(Args,TEXT("M1Rocks"))) CaptureDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("M1/Rocks"));
    if (FParse::Param(Args,TEXT("M1Hits")))
    {
        CaptureDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("M1/Hits"));
        IFileManager::Get().MakeDirectory(*CaptureDir,true);
    }
    if (FParse::Param(Args,TEXT("M1Dodge")))
    {
        const TCHAR* Folder = FParse::Param(Args,TEXT("M1Unlocked")) ? TEXT("M1/FreeDodge") : TEXT("M1/Dodge");
        CaptureDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/Folder);
        IFileManager::Get().MakeDirectory(*CaptureDir,true);
    }
    if (Shots || Movie || Audit) IFileManager::Get().MakeDirectory(*CaptureDir,true);
    FString Error;
    if (!Loop.Initialize(Error))
    {
        UE_LOG(LogTemp,Error,TEXT("M1 config failed: %s"),*Error);
        if (Replay) FPlatformMisc::RequestExit(false);
        return;
    }
    PrepareScene();
#if WITH_EDITOR
    // Flush pending on-demand work at entry rather than on the first impact.
    for (UNiagaraComponent* Part : FX)
        if (Part && Part->GetAsset()) Part->GetAsset()->WaitForCompilationComplete(false,false);
#endif
    for (const auto& Part : FX)
        if (Part && Part->GetAsset())
            UE_LOG(LogTemp,Display,TEXT("M1FX ready=%d name=%s"),Part->GetAsset()->IsReadyToRun(),*Part->GetAsset()->GetName());
    if (!Clips.IsEmpty()) Body->SetAnimInstanceClass(UTrainingPose::StaticClass());
    Ready = true;
    for (const FCue& Cue : Loop.Events) Present(Cue);
    SyncPresentation(0);
    // Register the translucent render proxies during level streaming, below
    // the floor. Clear them before sampling any input or dispatching cues.
    if (!NoFX && FApp::CanEverRender() && !GUsingNullRHI)
    {
        const FVector Below(0,-100,-800);
        for (const auto& Part : FX)
        {
            if (!Part || !Part->GetAsset()->IsReadyToRun()) continue;
            Part->SetWorldLocation(Below);
            Part->SetVisibility(true);
            Part->Activate(true);
        }
        // Prime the forward pass inside the frustum, at sub-pixel size.
        // Out-of-frustum meshes may defer their first draw until gameplay.
        if (WaveMaterial)
        {
            WaveMaterial->SetScalarParameterValue(TEXT("Phase"),1);
            Wave->SetWorldLocation(FVector(0,100,4));
            Wave->SetVisibility(true);
        }
        Thread->SetWorldLocation(FVector(0,100,4));
        Thread->SetWorldScale3D(FVector(.0001));
        Thread->SetVisibility(true);
        PrewarmFrames = 3;
        Ready = false;
    }
    UE_LOG(LogTemp,Display,TEXT("M1Contact stop=%.2f reach=%.2f"),Loop.StopDistance,Loop.FistReach);
    UE_LOG(LogTemp,Display,TEXT("M1Start map=%s reach=%.1f shoulder=%.1f replay=%d"),
        *GetWorld()->GetMapName(),Loop.FistReach,Loop.Shoulder,Replay);
}

void ATrainingPawn::EndPlay(const EEndPlayReason::Type Reason)
{
    ClearFX();
    OnTrainingCue.Clear();
    Super::EndPlay(Reason);
}

float ATrainingPawn::GetTrainingSpeed() const
{
    return !Loop.Walking || Loop.Airborne ? 0.f : Loop.Rules.Speed*(Loop.Stage==EStage::Recovery ? .35f : 1.f);
}

void ATrainingPawn::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
    OutResult.FOV = 68;
    OutResult.PerspectiveNearClipPlane = 8;
    OutResult.Location = Loop.Camera.Eye;
    OutResult.Rotation = Loop.Camera.Angles;
    // Behind the rocks the elevated boom can pass through the canopy.
    // Cull only foreground geometry in this view, preserving the player's
    // head, hands and any contact in front of the pawn.
    if (!Side && !Loop.Camera.Framing.Legacy)
    {
        const FVector Focus = Loop.Feet()+FVector(0,0,90)-OutResult.Location;
        const double Depth = Focus | OutResult.Rotation.Vector();
        const double Clearance = FMath::Clamp(Depth-130.,10.,190.);
        OutResult.PerspectiveNearClipPlane = FMath::Lerp(8.,Clearance,FMath::SmoothStep(0.,70.,Loop.Camera.Rise));
    }
    if (Side)
    {
        const FVector Point = (Loop.P+Loop.T)*.5+FVector(0,0,95);
        OutResult.Location = Point+FVector(560,0,45);
        OutResult.Rotation = (Point-OutResult.Location).Rotation();
    }
}

void ATrainingPawn::ClearFX()
{
    for (UNiagaraComponent* Part : FX) if (IsValid(Part))
    {
        Part->SetVisibility(false);
        Part->DeactivateImmediate();
    }
    for (auto& Id : LastFXEvent) Id = -1;
    for (auto& End : FXUntil) End = -1;
    WaveStart = -1;
    Wave->SetVisibility(false);
    if (WaveMaterial) WaveMaterial->SetScalarParameterValue(TEXT("Phase"),0);
    Thread->SetVisibility(false);
    LastImpact = -10;
    LastDamage = 0;
    LastClip = -1;
    LastCombat = 0;
}

FVector ATrainingPawn::Palm() const
{
    static const FName Wrist(TEXT("hand_r"));
    if (Body->GetSkeletalMeshAsset() && Body->GetBoneIndex(Wrist)!=INDEX_NONE)
        return Body->GetSocketLocation(Wrist)+Loop.Facing*8+FVector(0,0,4);
    return Loop.Feet()+Loop.Facing*82+FVector(-Loop.Facing.Y,Loop.Facing.X,0)*16+FVector(0,0,125);
}

void ATrainingPawn::Present(const FCue& C)
{
    if (C.Round!=Loop.Round) return;
    const FVector Axis = (C.Target-C.Player).GetSafeNormal2D();
    const double Level = C.Move==EMove::Punch3 ? 138 : C.Move==EMove::Punch1 || C.Move==EMove::Punch2 ? 130 :
        C.Move==EMove::Burst ? 121 : 110;
    const FVector Contact = C.Target-Axis*(C.Move==EMove::Pull ? 26 : 18.5)+FVector(0,0,Level);
    const FVector Surface = C.Target-Axis*26;
    auto Fire = [&](int Index, FVector Location, FVector Direction)
    {
        if (LastFXEvent[Index]==C.Id) return false;
        LastFXEvent[Index] = C.Id;
        if (auto* Part = FX[Index].Get())
        {
            static constexpr double Lifetime[] = {.180,.103,.210,.125};
            FXUntil[Index] = C.Clock+Lifetime[Index];
            Part->SetWorldLocationAndRotation(Location,Direction.Rotation());
            Part->SetVisibility(true);
            Part->Activate(true);
            if (Index>=2 && Part->IsActive() && Part->GetAsset()->IsReadyToRun())
                Part->AdvanceSimulation(1,.002f);
            if (Replay) UE_LOG(LogTemp,Display,TEXT("M1FX frame=%d round=%d id=%d index=%d active=%d pos=%s"),
                Frame,C.Round,C.Id,Index,Part->IsActive(),*Location.ToString());
        }
        return true;
    };
    if (C.Kind==TEXT("Reset"))
    {
        ClearFX();
        CueSerial = 0;
    }
    ++CueSerial;
    const TCHAR* Source = C.Kind!=TEXT("Reset") ? TEXT("action") :
        C.Round==1 ? TEXT("entry") : Seeding ? TEXT("fixture") : TEXT("F5");
    UE_LOG(LogTemp,Display,TEXT("M1Detail frame=%d round=%d serial=%d event=%s source=%s z=%.5f facing=(%.5f,%.5f)"),
        Frame,C.Round,CueSerial,*C.Kind.ToString(),Source,C.Player.Z,C.Facing.X,C.Facing.Y);
    if (C.Kind==TEXT("Start") && C.Move==EMove::Pull) Fire(0,Palm(),C.Facing);
    if (C.Kind==TEXT("PullStart")) Fire(1,Contact,-Axis);
    if (C.Kind==TEXT("Arrive") || C.Kind==TEXT("Blocked"))
    {
        if (FX[1])
        {
            FXUntil[1] = -1;
            FX[1]->SetVisibility(false);
            FX[1]->DeactivateImmediate();
        }
        Thread->SetVisibility(false);
    }
    if (C.Kind==TEXT("Hit"))
    {
        LastImpact = C.Real;
        ImpactPoint = Contact;
        LastDamage = FMath::RoundToInt(C.Move==EMove::Burst ? Loop.Rules.Burst.Damage :
            C.Move==EMove::Pull ? Loop.Rules.Pull.Damage : Loop.Rules.Combo[int(C.Move)-int(EMove::Punch1)].Damage);
        const FVector Outward = Surface-Axis*6;
        if (C.Move==EMove::Burst && Fire(2,Outward+FVector(0,0,117),-Axis) && WaveMaterial)
        {
            WaveStart = C.Clock;
            Wave->SetWorldLocation(C.Target+FVector(0,0,3));
            WaveMaterial->SetScalarParameterValue(TEXT("Phase"),0);
            Wave->SetVisibility(true);
        }
        if (C.Move>=EMove::Punch1 && C.Move<=EMove::Punch3)
        {
            // ANIM-02 v02 leading knuckle heights on the wrapped post,
            // independent of gameplay, HUD coordinates and target recoil.
            constexpr double Heights[] = {112.63,111.19,113.99};
            Fire(3,Outward+FVector(0,0,Heights[int(C.Move)-int(EMove::Punch1)]),-Axis);
        }
    }
    const bool AtTarget = C.Kind==TEXT("Hit") || C.Kind==TEXT("PullStart") || C.Kind==TEXT("Arrive");
    OnTrainingCue.Broadcast(C.Kind,FName(Doupo::Training::Name(C.Move)),C.Round,C.Id,AtTarget ? Contact : C.Player,C.Clock);
    UE_LOG(LogTemp,Display,TEXT("M1Event round=%d id=%d event=%s action=%s t=%.6f real=%.6f p=(%.3f,%.3f) target=(%.3f,%.3f) d=%.3f qi=%.3f regen=%.3f hits=%d damage=%d frame=%d"),
        C.Round,C.Id,*C.Kind.ToString(),Doupo::Training::Name(C.Move),C.Clock,C.Real,C.Player.X,C.Player.Y,
        C.Target.X,C.Target.Y,C.Range,C.Qi,C.Regen,C.Hits,C.Damage,Frame);
}

void ATrainingPawn::SyncPresentation(double Delta)
{
    FVector Displacement = Loop.P-GetActorLocation();
    Displacement.Z = 0;
    SetActorLocationAndRotation(Loop.Feet()+FVector(0,0,90),Loop.Facing.Rotation());
    const double ImpactAge = Loop.Real-LastImpact;
    const double SwayTime = FMath::Max(0.,ImpactAge-.075);
    const double Rock = SwayTime<.33 ? FMath::Sin(SwayTime*38)*FMath::Exp(-SwayTime*10)*1.6 : 0;
    const FVector N = (Loop.T-Loop.P).GetSafeNormal();
    const FQuat Tilt(N ^ FVector::UpVector,FMath::DegreesToRadians(-Rock));
    const FVector Anchor = Loop.T;
    Dummy->SetWorldLocationAndRotation(Anchor+Tilt.RotateVector(FVector(0,0,DummyLift)),
        Tilt*FRotator::ZeroRotator.Quaternion());
    if (!Clips.IsEmpty())
    {
        if (auto* Instance = Cast<UTrainingPose>(Body->GetAnimInstance()))
        {
            const EMove Current = Instance->Travel.Update(Loop,Displacement,Delta,LastClip<0);
            const int Clip = Clips[int(Current)] ? int(Current) : 0;
            if (auto* Animation = Clips[Clip].Get())
            {
                Instance->Sample(Animation,EMove(Clip),Loop,LastClip<0,TravelClips);
                LastClip = Clip;
                Body->TickAnimation(0.f,false);
                Body->RefreshBoneTransforms();
            }
        }
    }
    if (LeadHand)
    {
        double Extend = 0;
        if (Loop.Move>=EMove::Punch1)
            Extend = Loop.Stage==EStage::Windup ? Loop.Elapsed/Loop.Spec().Windup :
                Loop.Stage==EStage::Recovery ? 1-Loop.Elapsed/Loop.Spec().Recovery : 1;
        LeadHand->SetRelativeLocationAndRotation({12+37*Extend,26-13*Extend,22+5*Extend},FRotator(85*Extend,0,0));
    }
    if (WaveStart>=0 && WaveMaterial)
    {
        const double Phase = FMath::Clamp((Loop.Clock-WaveStart)/.24,0.,1.);
        WaveMaterial->SetScalarParameterValue(TEXT("Phase"),Phase);
        if (Phase>=1)
        {
            WaveStart = -1;
            Wave->SetVisibility(false);
        }
    }
    const FVector Hand = !NoFX && Loop.Move==EMove::Pull ? Palm() : FVector::ZeroVector;
    if (Loop.Move==EMove::Pull && Loop.Stage==EStage::Windup && FX[0])
        FX[0]->SetWorldLocationAndRotation(Hand,Loop.Facing.Rotation());
    const bool Linked = Loop.Stage==EStage::Travel && !NoFX;
    Thread->SetVisibility(Linked);
    if (Linked)
    {
        const FVector End = Loop.T-N*26+FVector(0,0,110);
        Thread->SetWorldLocationAndRotation((Hand+End)*.5,FRotationMatrix::MakeFromZ(End-Hand).Rotator());
        Thread->SetWorldScale3D({.36,.36,(End-Hand).Size()/100});
    }
    const float Rate = Delta>0 ? float(FMath::Clamp((Loop.Clock-LastCombat)/Delta,.05,1.)) : 1;
    // A stateless emitter can exhaust its sprites before the reusable
    // component goes inactive. Cap activity at the authored combat duration.
    for (int32 Index=0; Index<FX.Num(); ++Index)
    {
        auto* Part = FX[Index].Get();
        if (!Part || FXUntil[Index]<0) continue;
        if (Loop.Clock+1.e-6>=FXUntil[Index])
        {
            Part->SetVisibility(false);
            Part->DeactivateImmediate();
            FXUntil[Index] = -1;
        }
        else Part->SetCustomTimeDilation(Rate);
    }
    LastCombat = Loop.Clock;
}

void ATrainingPawn::PlayFrame(const FInput& LiveInput, double Delta)
{
    if (PrewarmFrames>0)
    {
        if (--PrewarmFrames>0) return;
        ClearFX();
        Ready = true;
    }
    if (!Ready || Delta<=0) return;
    if (Environment && !Environment->IsLevelVisible())
    {
        if (++Warmup<1800) return;
        UE_LOG(LogTemp,Error,TEXT("M1 environment failed to stream"));
        if (Replay) FPlatformMisc::RequestExit(false);
        Ready = false;
        return;
    }
    if (Replay && Warmup++<45) return;
    if (Replay && Audit) { AuditFrame(Delta); return; }
    FInput Input = Motion ? MotionInput(Delta) : Replay ? Doupo::Training::Replay(ReplayTime,Delta) : LiveInput;
    if (Replay && FParse::Param(FCommandLine::Get(),TEXT("M1Unlocked"))) Input.Lock = false;
    const ELesson Before = Loop.Guide.Step;
    Loop.Advance(Input,Delta);
    if (NoShake) Loop.Camera.Update(Loop.P,Loop.T,0,0,Loop.Real,Loop.Shoulder);
    for (const FCue& C : Loop.Events)
    {
        Present(C);
        if (C.Kind==TEXT("Chain") && Loop.Guide.Step==ELesson::Free && C.Hits==2 && C.Damage==85) ++Passes;
    }
    SyncPresentation(Delta);
    if (Trace) LogSample(Input);
    if (Motion) CheckMotion(Delta);
    if (Loop.Guide.Step!=Before)
        UE_LOG(LogTemp,Display,TEXT("M1Lesson step=%d t=%.6f frame=%d"),int(Loop.Guide.Step),Loop.Clock,Frame);
    Completed |= Loop.Guide.Step==ELesson::Complete;
    if (Replay) Capture(Delta);
    ++Frame;
}

void ATrainingPawn::Capture(double Delta)
{
    const double Stamp = FPlatformTime::Seconds();
    if (LastFrameStamp!=0) FrameTimes.Add((Stamp-LastFrameStamp)*1000);
    LastFrameStamp = Stamp;
    if (Profile && Frame>0)
    {
        GameTimes.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));
        DrawTimes.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));
        GPUTimes.Add(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
    }
    const int MotionSpan = 2*FMath::RoundToInt(1./Delta);
    bool Snap = Movie || (Motion && Shots && Frame/MotionSpan>=20 && Frame/MotionSpan<=22 &&
        (Frame%MotionSpan==MotionSpan/2-1 || Frame%MotionSpan==MotionSpan-2));
    if (FParse::Param(FCommandLine::Get(),TEXT("M1Dodge")) &&
        ReplayTime+1.e-5>=4.5 && ReplayTime+1.e-5<5.1)
    {
        Snap = true;
        UE_LOG(LogTemp,Display,TEXT("M1Dodge frame=%d d=%.2f lag=%.2f face=%.3f lock=%d"),
            Frame,Loop.Distance(),(Loop.Camera.Follow-Loop.P).Size(),
            Loop.Facing | (Loop.T-Loop.P).GetSafeNormal(),Loop.Camera.Locked);
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("M1Hits")))
    {
        // Trigger from real hit events. Include two following frames even at 60 Hz.
        for (const auto& C : Loop.Events)
        {
            if (C.Kind!=TEXT("Hit")) continue;
            UE_LOG(LogTemp,Display,TEXT("M1HitPose frame=%d action=%s d=%.2f L=%.3f R=%.3f wristL=%s wristR=%s"),
                Frame,Doupo::Training::Name(C.Move),C.Range,Body->GetMorphTarget(TEXT("Fist_L")),
                Body->GetMorphTarget(TEXT("Fist_R")),*Body->GetSocketLocation(TEXT("hand_l")).ToString(),
                *Body->GetSocketLocation(TEXT("hand_r")).ToString());
        }
        Snap |= Loop.Real-LastImpact<Delta*3.-1.e-6;
    }
    if (Shots && !Motion)
    {
        for (double Sec : {.5,2.18,2.6,2.9,3.46,4.16,4.82,5.6,5.73,5.83,6.28,7.1,7.8,8.95,9.16,9.31,9.65,14.5})
            Snap |= ReplayTime+1.e-5>=Sec && ReplayTime-Delta+1.e-5<Sec;
    }
    if (Snap)
    {
        const FString Filename = FParse::Param(FCommandLine::Get(),TEXT("M1Hits")) ?
            FString::Printf(TEXT("M1_%02d_%05d.png"),FMath::RoundToInt(1./Delta),Frame) :
            FString::Printf(TEXT("M1_%05d.png"),Frame);
        const FString Path = CaptureDir/Filename;
        FScreenshotRequest::RequestScreenshot(Path,false,false);
        if (!Movie) UE_LOG(LogTemp,Display,TEXT("M1Shot frame=%d eye=%s arm=%.1f d=%.2f locked=%d"),Frame,
            *Loop.Camera.Eye.ToString(),Loop.Camera.Arm,Loop.Distance(),Loop.Camera.Locked);
    }
    ReplayTime += Delta;
    const bool Touring = FParse::Param(FCommandLine::Get(),TEXT("M1Tour"));
    if (Motion ? Frame+1>=MotionFrames : ReplayTime+1.e-5>=(Touring ? 22. : 15.2))
    {
        {
            auto Summary = [](const TCHAR* Unit, TArray<double>& Values)
            {
                if (Values.IsEmpty()) return;
                Values.Sort();
                double Sum = 0;
                int Over = 0;
                for (double Sample : Values) { Sum += Sample; Over += Sample>1000./60; }
                UE_LOG(LogTemp,Display,TEXT("M1Profile unit=%s n=%d avg=%.3f p95=%.3f p99=%.3f max=%.3f over60=%d"),
                    Unit,Values.Num(),Sum/Values.Num(),Values[int((Values.Num()-1)*.95)],
                    Values[int((Values.Num()-1)*.99)],Values.Last(),Over);
            };
            Summary(TEXT("Wall"),FrameTimes);
            Summary(TEXT("Game"),GameTimes);
            Summary(TEXT("Draw"),DrawTimes);
            Summary(TEXT("GPU"),GPUTimes);
        }
        double Total = 0;
        for (double Value : FrameTimes) Total += Value;
        const int32 Num = FrameTimes.Num();
        UE_LOG(LogTemp,Display,TEXT("M1Timing timer=FPlatformTime frames=%d intervals=%d wallFps=%.3f rendered=%d capture=%d"),
            Frame+1,Num,Total>0 ? 1000.*Num/Total : 0.,!GUsingNullRHI,Movie);
        const bool Pass = Motion ? MotionFrames>0 && !AuditErrors : Touring ? Completed && Passes==1 && Loop.Chains==1 && Loop.Round==2 :
            Completed && Passes==3 && Loop.Chains==1 && Loop.Round==5;
        UE_LOG(LogTemp,Display,TEXT("M1Result %s tutorial=%d free=%d rounds=%d frames=%d wallAvgMs=%.3f wallP95Ms=%.3f"),
            Pass ? TEXT("PASS") : TEXT("FAIL"),Completed,Passes,Loop.Round,Frame+1,
            Num ? Total/Num : 0,Num ? FrameTimes[int32((Num-1)*.95)] : 0);
        FPlatformMisc::RequestExit(false);
    }
}
