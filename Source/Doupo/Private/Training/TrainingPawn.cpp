#include "Training/TrainingPawn.h"
#include "TrainingContact.h"
#include "QYFitB.h"
#include "TrainingReplay.h"
#include "Animation/AnimSequence.h"
#include "TrainingPose.h"
#include "TrainingRecorder.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/LevelStreamingDynamic.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/Material.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"

using namespace Doupo::Training;

void ATrainingPawn::FailEntry(ETrainingEntry Reason)
{
    Entry = Reason;
    Initialized = false;
    UE_LOG(LogTemp,Error,TEXT("M1EntryFailed reason=%d"),int(Reason));
    if (Replay) FPlatformMisc::RequestExit(false);
}

void ATrainingPawn::BeginPlay()
{
    Super::BeginPlay();
    const TCHAR* Args = FCommandLine::Get();
    Replay = FParse::Param(Args,TEXT("M1Replay"));
    LogRun();
    const bool ValidTuning=Loop.ReadHillCourt(RunIdentity);
    FFraming& Rig = Loop.Camera.Framing;
    Rig.Legacy = FParse::Param(Args,TEXT("M1Legacy"));
    if (FParse::Param(Args,TEXT("M1CloseView")))
    {
        Rig=FFraming();
        Rig.Legacy=false;
        Loop.Shoulder=100;
    }
    FParse::Value(Args,TEXT("M1Arm="),Rig.FreeArm);
    FParse::Value(Args,TEXT("M1LockArm="),Rig.LockArm);
    FParse::Value(Args,TEXT("M1Height="),Rig.Height);
    FParse::Value(Args,TEXT("M1Pitch="),Rig.BasePitch);
    FParse::Value(Args,TEXT("M1Far="),Rig.FarAngle);
    FParse::Value(Args,TEXT("M1Close="),Rig.CloseAngle);
    FParse::Value(Args,TEXT("M1Reach="),Loop.FistReach);
    FParse::Value(Args,TEXT("M1Stop="),Loop.StopDistance);
#if WITH_EDITOR
    int Orbit=-1;
    if (FParse::Value(Args,TEXT("M1Orbit="),Orbit) && (Orbit==0 || Orbit==180 || Orbit==210))
        Loop.OrbitLimit=Orbit;
#endif
    Loop.StopDistance = FMath::Clamp(Loop.StopDistance,66.,108.);
    FParse::Value(Args,TEXT("M1Shoulder="),Loop.Shoulder);
    Loop.FistReach = FMath::Clamp(Loop.FistReach,10.,200.);
    Loop.Shoulder = FMath::Clamp(Loop.Shoulder,-140.,140.);
    if (Replay && FParse::Param(Args,TEXT("M1Realtime")) && FParse::Param(Args,TEXT("RenderOffscreen")) &&
        FParse::Param(Args,TEXT("game")) && !FApp::UseFixedTimeStep())
    {
        Recorder = MakeShared<FTrainingRecorder>();
    }
    Motion = Replay && FParse::Param(Args,TEXT("M1Motion"));
    Study = Motion && FParse::Param(Args,TEXT("M1Study"));
    BodyReview=Study && FParse::Param(Args,TEXT("M1Wear"));
    Rig.DodgeView=Study && FParse::Param(Args,TEXT("M1DodgeView"));
    Rig.CloseTrial=Study && FParse::Param(Args,TEXT("M1NearTrial"));
    if (Study && FParse::Param(Args,TEXT("M1ContactShots")))
        FParse::Value(Args,TEXT("M1StaticTest="),Rig.StaticTest);
    StepReview=Study && FParse::Param(Args,TEXT("M1Footwork"));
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
    if (!ValidTuning || !Loop.Initialize(Error))
    {
        UE_LOG(LogTemp,Error,TEXT("M1 config failed: %s"),*Error);
        FailEntry(ETrainingEntry::Configuration);
        return;
    }
    PrepareScene();
    if (Entry!=ETrainingEntry::Loading) return;
#if WITH_EDITOR
    // Flush pending on-demand work at entry rather than on the first impact.
    for (UNiagaraComponent* Part : FX)
        if (Part && Part->GetAsset()) Part->GetAsset()->WaitForCompilationComplete(false,false);
#endif
    for (const auto& Part : FX)
        if (Part && Part->GetAsset())
            UE_LOG(LogTemp,Display,TEXT("M1FX ready=%d name=%s"),Part->GetAsset()->IsReadyToRun(),*Part->GetAsset()->GetName());
    if (!Clips.IsEmpty()) Body->SetAnimInstanceClass(UTrainingPose::StaticClass());
    // Only the gameplay pose sampler evaluates this body. A second component
    // evaluation would discard the garment curves after the explicit refresh.
    if (GarmentDriver) Body->SetComponentTickEnabled(false);
    Initialized = true;
    for (const FCue& Cue : Loop.Events) Present(Cue);
    SyncPresentation(0);
    // Exercise each draw path in the frustum, behind the opaque loading HUD.
    // Moving these proxies below the floor skipped first-use render work.
    if (!NoFX && FApp::CanEverRender() && !GUsingNullRHI)
    {
        const FVector Prime = Loop.Camera.Eye + Loop.Camera.Angles.Vector()*250.;
        for (const auto& Part : FX)
        {
            if (!Part || !Part->GetAsset()->IsReadyToRun()) continue;
            Part->SetWorldLocation(Prime);
            Part->SetVisibility(true);
            Part->Activate(true);
            Part->AdvanceSimulation(1,.016f);
        }
        // Prime the forward pass inside the frustum, at sub-pixel size.
        // Out-of-frustum meshes may defer their first draw until gameplay.
        if (WaveMaterial)
        {
            WaveMaterial->SetScalarParameterValue(TEXT("Phase"),1);
            Wave->SetWorldLocation(FVector(0,100,4));
            Wave->SetVisibility(true);
        }
        if (StrokeMaterial)
        {
            // Use a real, front-facing footprint while the opaque loading
            // HUD is up. A subpixel plane can be culled before its first draw.
            StrokeMaterial->SetScalarParameterValue(TEXT("Gain"),0.f);
            StrokeMaterial->SetScalarParameterValue(TEXT("Phase"),0.f);
            FMinimalViewInfo View;
            CalcCamera(0,View);
            const FVector Normal=View.Rotation.Vector();
            PalmStroke->SetWorldTransform(FTransform(
                FRotationMatrix::MakeFromXZ(View.Rotation.RotateVector(FVector::RightVector),
                    -Normal).ToQuat(),View.Location+Normal*150.,FVector(.46,.24,1.)));
            PalmStroke->SetVisibility(true);
        }
        Thread->SetWorldLocation(FVector(0,100,4));
        Thread->SetWorldScale3D(FVector(.0001));
        Thread->SetVisibility(true);
        PrewarmFrames = 6;
    }
    UE_LOG(LogTemp,Display,TEXT("M1Contact stop=%.2f reach=%.2f"),Loop.StopDistance,Loop.FistReach);
    UE_LOG(LogTemp,Display,TEXT("M1Start map=%s reach=%.1f shoulder=%.1f replay=%d run=%s"),
        *GetWorld()->GetMapName(),Loop.FistReach,Loop.Shoulder,Replay,*RunIdentity);
}

void ATrainingPawn::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Recorder) Recorder->Finish();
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
    OutResult.FOV = Loop.Camera.Framing.Fov;
    OutResult.AspectRatio=4.f/3.f;
    OutResult.AspectRatioAxisConstraint=AspectRatio_MaintainYFOV;
    OutResult.PerspectiveNearClipPlane = 8;
    OutResult.Location = Loop.Camera.Eye;
    OutResult.Rotation = Loop.Camera.Angles;
    // Keep the physical near plane ahead of the lens only. Cutting at
    // pawn depth sliced open the foreground boulder on the raised boom.
    if (BodyReview && !Side && !Loop.Camera.Framing.CloseTrial && Loop.Round<=2)
    {
        const FVector Point=Loop.P+FVector(0,0,90);
        OutResult.Location=Point+FVector(Loop.Round==1 ? 250 : -220,Loop.Round==1 ? 160 : -200,20);
        OutResult.Rotation=(Point-OutResult.Location).Rotation();
        OutResult.PerspectiveNearClipPlane=8;
    }
    else if (StepReview && (Loop.Round!=3))
    {
        const FVector Direction=Loop.Facing.RotateAngleAxis(-50.,FVector::UpVector);
        const FVector Point=Loop.P+FVector(0,0,75);
        OutResult.Location=Point-Direction*218.+FVector(0,0,55.);
        OutResult.Rotation=(Point-OutResult.Location).Rotation();
        OutResult.PerspectiveNearClipPlane=8;
    }
    else if (Side)
    {
        const FVector Point = (Loop.P+Loop.T)*.5+FVector(0,0,95);
        OutResult.Location = Point+FVector(560,0,45);
        OutResult.Rotation = (Point-OutResult.Location).Rotation();
    }
}

void ATrainingPawn::UpdatePostVisibility(double Delta,bool Reset)
{
    if (!Veil) return;
    // Test the opaque wooden core, not the rope ends. Require both sight
    // lines to pass well inside it. Never change actor or camera transforms.
    const FVector Eye=Loop.Camera.Eye;
    auto Occluded=[&](FName Bone)
    {
        const FVector Ray=Body->GetBoneLocation(Bone)-Eye;
        const double Sq=Ray.SizeSquared2D();
        if (Sq<1.) return false;
        const double U=FVector::DotProduct((Loop.T-Eye)*FVector(1,1,0),Ray)/Sq;
        if (U<=0. || U>=1.) return false;
        const FVector Hit=Eye+Ray*U-Loop.T;
        const double Radius=VeilAmount>0. ? 18. : 14.;
        return Hit.Z>0. && Hit.Z<160. && Hit.SizeSquared2D()<Radius*Radius;
    };
    // Preserve an established silhouette through a back-facing whiff
    // or a blocked roll. Never initiate a fade during an action.
    const bool Hit=Loop.Events.ContainsByPredicate([](const FCue& C){return C.Kind=="Hit";});
    const bool Continue=VeilAmount>0. && BlockedTime>=.25-1.e-6 &&
        (Loop.Move==EMove::Dodge || (Loop.Facing | (Loop.T-Loop.P))<=0.);
    const bool Hidden=!Reset && !Hit && !Loop.Camera.Locked &&
        (Loop.Stage==EStage::Ready || Continue) && Occluded(TEXT("pelvis")) && Occluded(TEXT("spine_02"));
    BlockedTime=Hidden ? BlockedTime+Delta : 0.;
    const bool Fade=BlockedTime>=.25-1.e-6;
    const double Prev=VeilAmount;
    VeilAmount=(Reset || Hit) ? 0. : FMath::Clamp(Prev+(Fade ? Delta/.12 : -Delta/.10),0.,1.);
    if (VeilAmount<1.e-6) VeilAmount=0.;
    if (VeilAmount>0. && Prev==0.)
    {
        Veil->SetScalarParameterValue(TEXT("OcclusionFade"),0.f);
        Dummy->SetMaterial(0,Veil);
    }
    const float Alpha=float(FMath::SmoothStep(0.,1.,VeilAmount));
    if (Prev!=VeilAmount) Veil->SetScalarParameterValue(TEXT("OcclusionFade"),Alpha);
    if (VeilAmount==0. && (Prev>0. || Reset)) Dummy->SetMaterial(0,SolidPost);
    if (Trace)
        UE_LOG(LogTemp,Display,TEXT("M1Veil frame=%d round=%d reset=%d blocked=%d duration=%.4f alpha=%.5f solid=%d"),
            Frame,Loop.Round,Reset,Hidden,BlockedTime,Alpha,Dummy->GetMaterial(0)==SolidPost);
}

void ATrainingPawn::ClearFX()
{
    for (UNiagaraComponent* Part : FX) if (IsValid(Part))
    {
        Part->SetVisibility(false);
        Part->DeactivateImmediate();
    }
    PendingFX.Reset();
    EndStroke(TEXT("clear"));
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
    if (Body->GetSkeletalMeshAsset() && Body->DoesSocketExist(TEXT("Palm_R")))
        return Body->GetSocketLocation(TEXT("Palm_R"));
    static const FName Wrist(TEXT("hand_r"));
    if (Body->GetSkeletalMeshAsset() && Body->GetBoneIndex(Wrist)!=INDEX_NONE)
        return Body->GetSocketLocation(Wrist);
    return Loop.Feet()+Loop.Facing*82+FVector(-Loop.Facing.Y,Loop.Facing.X,0)*16+FVector(0,0,125);
}

void ATrainingPawn::StopSlots(unsigned Mask)
{
    namespace V = Doupo::VFX03;
    for (int I=0; I<FX.Num(); ++I)
        if ((Mask & (1u<<I)) && FX[I])
        {
            FX[I]->SetVisibility(false);
            FX[I]->DeactivateImmediate();
        }
    if (Mask & V::Bit(V::Impact)) EndStroke(TEXT("slot"));
    if (Mask & V::Bit(V::Thread)) Thread->SetVisibility(false);
    if (Mask & V::Bit(V::Wave))
    {
        WaveStart = -1;
        Wave->SetVisibility(false);
        if (WaveMaterial) WaveMaterial->SetScalarParameterValue(TEXT("Phase"),0);
    }
}

void ATrainingPawn::EndStroke(const TCHAR* Reason)
{
    if (StrokeBorn>=0 && Replay)
        UE_LOG(LogTemp,Display,TEXT("M1Stroke frame=%d visible=0 reason=%s born=%.6f"),Frame,Reason,StrokeBorn);
    StrokeBorn=-1;
    if (PalmStroke) PalmStroke->SetVisibility(false);
}

void ATrainingPawn::StartStroke(const FCue& C, FVector End)
{
    if (!StrokeMaterial || Body->GetBoneIndex(TEXT("hand_r"))==INDEX_NONE) return;
    const FVector Hand=Body->GetBoneLocation(TEXT("hand_r"));
    const double D=(End-Hand).Size();
    FMinimalViewInfo POV;
    CalcCamera(0,POV);
    const auto* Client=GetWorld()->GetGameViewport();
    if (!Client || !Client->Viewport) return;
    const FIntPoint Size=Client->Viewport->GetSizeXY();
    if (Size.X<=0 || Size.Y<=0) return;
    // Match CalcCamera's maintained vertical FOV at this frame's pose,
    // before the player camera manager caches the new view.
    const double H=640.*Size.Y/Size.X;
    const double Focal=H*POV.AspectRatio/FMath::Tan(FMath::DegreesToRadians(POV.FOV*.5));
    auto Project=[&](FVector World,FVector2D& Pixel)
    {
        const FVector Local=POV.Rotation.UnrotateVector(World-POV.Location);
        if (Local.X<=POV.PerspectiveNearClipPlane) return false;
        Pixel=FVector2D(Local.Y,-Local.Z)*(Focal/Local.X);
        return FMath::Abs(Pixel.X)<640 && FMath::Abs(Pixel.Y)<H;
    };
    FVector2D A,B;
    const double Pixels=Project(Hand,A) && Project(End,B) ? (B-A).Size() : 0.;
    const bool Show=D>24 && Pixels>12 && ((End-Hand)|C.Facing)>0;
    const double Weight=FMath::Clamp((Pixels-12.)/44.,0.,1.);
    const double Gain=Show ? .24+.76*Weight : 0.;
    if (Replay)
        UE_LOG(LogTemp,Display,TEXT("M1StrokeStart frame=%d round=%d id=%d D=%.3f P=%.3f gain=%.4f show=%d real=%.6f"),
            Frame,C.Round,C.Id,D,Pixels,Gain,Show,Loop.Real);
    if (!Show) return;
    const double Span=FMath::Min(D-14.,52.)*(.70+.30*Weight);
    const FVector X=(End-Hand)/D, Center=Hand+X*(9.+Span*.5);
    PalmStroke->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(X,POV.Location-Center).ToQuat(),Center,FVector(.01*Span,.24,1.)));
    StrokeBorn=Loop.Real;
    StrokeMaterial->SetScalarParameterValue(TEXT("Gain"),Gain);
    StrokeMaterial->SetScalarParameterValue(TEXT("Phase"),0);
    PalmStroke->SetVisibility(true);
}

void ATrainingPawn::RouteFX(const FCue& C, FVector Contact, FVector Normal)
{
    namespace V = Doupo::VFX03;
    using Signal = V::Cue;
    if (NoFX) return;
    V::Change Change;
    const bool Back = Loop.DodgeDir==EDodgeDir::Back && C.Move==EMove::Dodge;
    auto Send = [&](Signal Kind) { return FXRouter.Event(C.Round,C.Id,C.Clock,Kind); };
    if (C.Kind=="Reset")
    {
        JumpSerial = 0;
        Change = FXRouter.Reset(C.Round);
    }
    else if (C.Kind=="Jump") Change = FXRouter.Event(C.Round,++JumpSerial,C.Clock,Signal::JumpTakeoff);
    else if (C.Kind=="Land") Change = FXRouter.Event(C.Round,JumpSerial,C.Clock,Signal::Land);
    else if (Back && C.Kind=="DodgePush") Change = Send(Signal::BackstepPush);
    else if (Back && C.Kind=="DodgePlant") Change = Send(Signal::BackstepPlant);
    else if (C.Kind=="Start" && C.Move==EMove::Dodge) Change = Send(Signal::Interrupt);
    else if (C.Kind=="Start" && C.Move==EMove::Pull) Change = Send(Signal::PullWindup);
    else if (C.Kind=="PullStart") Change = Send(Signal::PullStart);
    else if (C.Kind=="Arrive") Change = Send(Signal::Arrive);
    else if (C.Kind=="Blocked") Change = Send(Signal::Blocked);
    else if (C.Kind=="Miss") Change = Send(Signal::Miss);
    else if (C.Kind=="Hit")
    {
        switch (C.Move)
        {
        case EMove::Punch1: Change = Send(Signal::HitPunch1); break;
        case EMove::Punch2: Change = Send(Signal::HitPunch2); break;
        case EMove::Punch3: Change = Send(Signal::HitPunch3); break;
        case EMove::Pull: Change = Send(Signal::HitPull); break;
        case EMove::Burst: Change = Send(Signal::HitBurst); break;
        default: break;
        }
    }
    if (!Change.Start && !Change.Stop) return;
    StopSlots(Change.Stop | Change.Start);
    if ((Change.Start & V::Bit(V::Impact)) && C.Kind=="Hit" && C.Move==EMove::Burst)
        StartStroke(C,Contact+Normal*5.);
    if ((Change.Start & V::Bit(V::Wave)) && WaveMaterial)
    {
        WaveStart = C.Clock;
        Wave->SetWorldLocation(C.Target+FVector(0,0,3));
        Wave->SetVisibility(true);
    }
    for (int I=0; I<FX.Num(); ++I)
    {
        if (!(Change.Start & (1u<<I)) || !FX[I]) continue;
        auto* Part = FX[I].Get();
        FVector Location = Contact+Normal*5., Direction = Normal;
        if (I==V::Qi) { Location = Palm(); Direction = C.Facing; }
        if (I==V::Pull)
        {
            Location = Contact;
            Direction = (Palm()-Location).GetSafeNormal();
            Part->SetVariablePosition(TEXT("User.Start"),Palm());
            Part->SetVariablePosition(TEXT("User.End"),Contact);
        }
        if (I==V::Punch) Part->SetVariableInt(TEXT("User.Combo"),int(C.Move)-int(EMove::Punch1)+1);
        if (I==V::Step)
        {
            Location = C.Kind=="DodgePush" ? Loop.DodgeOrigin : C.Player;
            const FName Foot = C.Kind=="DodgePush" ? TEXT("ball_l") : TEXT("ball_r");
            if (Body->GetSkeletalMeshAsset() && Body->GetBoneIndex(Foot)!=INDEX_NONE)
            {
                const FVector Offset = Body->GetSocketLocation(Foot)-GetActorLocation();
                Location += FVector(Offset.X,Offset.Y,0);
            }
            Location.Z = 3;
            Direction = C.Facing;
        }
        Part->SetWorldLocationAndRotation(Location,Direction.Rotation());
        Part->SetWorldScale3D(FVector(Change.Strength));
        Part->SetVisibility(true);
        Part->Activate(true);
        if (I>=V::Impact && Part->IsActive() && Part->GetAsset()->IsReadyToRun())
            Part->AdvanceSimulation(1,.002f);
        if (Replay) UE_LOG(LogTemp,Display,TEXT("M1FX frame=%d round=%d id=%d index=%d active=%d pos=%s"),
            Frame,C.Round,C.Id,I,Part->IsActive(),*Location.ToString());
    }
}

void ATrainingPawn::Present(const FCue& C)
{
    if (C.Round!=Loop.Round) return;
    const FVector Axis = (C.Target-C.Player).GetSafeNormal2D();
    double Level = C.Move==EMove::Burst ? 117 : 104;
    if (C.Move>=EMove::Punch1 && C.Move<=EMove::Punch3)
    {
        const auto Band = Loop.FistBand[int(C.Move)-int(EMove::Punch1)];
        Level = FMath::Clamp(C.Player.Z+(Band.X+Band.Y)*.5,0.,160.);
    }
    const FVector Contact = C.Target-Axis*26+FVector(0,0,Level);
    if (C.Kind==TEXT("Reset"))
    {
        ClearFX();
        UpdatePostVisibility(0.,true);
        CueSerial = 0;
    }
    ++CueSerial;
    const TCHAR* Source = C.Kind!=TEXT("Reset") ? TEXT("action") :
        C.Round==1 ? TEXT("entry") : Seeding ? TEXT("fixture") : TEXT("F5");
    UE_LOG(LogTemp,Display,TEXT("M1Detail frame=%d round=%d serial=%d event=%s source=%s z=%.5f facing=(%.5f,%.5f)"),
        Frame,C.Round,CueSerial,*C.Kind.ToString(),Source,C.Player.Z,C.Facing.X,C.Facing.Y);
    if (!NoFX) PendingFX.Add({C,Contact,-Axis});
    if (C.Kind==TEXT("Hit"))
    {
        LastImpact = C.Real;
        ImpactPoint = Contact;
        LastDamage = FMath::RoundToInt(C.Move==EMove::Burst ? Loop.Rules.Burst.Damage :
            C.Move==EMove::Pull ? Loop.Rules.Pull.Damage : Loop.Rules.Combo[int(C.Move)-int(EMove::Punch1)].Damage);
    }
    const bool AtTarget = C.Kind==TEXT("Hit") || C.Kind==TEXT("PullStart") || C.Kind==TEXT("Arrive");
    if (Loop.FistGeometry && C.Move>=EMove::Punch1 && C.Move<=EMove::Punch3 &&
        (C.Kind==TEXT("Hit") || C.Kind==TEXT("Miss")))
    {
        const int Low=Loop.PunchFit.ArcLow;
        UE_LOG(LogTemp,Display,TEXT("M1ArcEvent frame=%d round=%d id=%d event=%s air=%d fit=%.4f low=%d high=%d alpha=%.6f sector=%d end=%u swept=%u t=%.7f real=%.7f"),
            Frame,C.Round,C.Id,*C.Kind.ToString(),Loop.AirAttack,Loop.PunchFit.Distance,
            FContactGeometry::Bands[Low],FContactGeometry::Bands[Low+1],Loop.PunchFit.Weight,
            Loop.SectorPass,Loop.EndParts,Loop.SweptParts,C.Clock,C.Real);
    }
    if (Loop.MotionC3 && C.Move==EMove::Dodge && (C.Kind==TEXT("Start") || C.Kind==TEXT("DodgeBlock") || C.Kind==TEXT("DodgeEnd")))
        UE_LOG(LogTemp,Display,TEXT("M1Brake frame=%d round=%d id=%d event=%s dir=%d room=%.4f prediction=%.7f elapsed=%.7f displacement=%.4f"),
            Frame,C.Round,C.Id,*C.Kind.ToString(),int(Loop.DodgeDir),Loop.DodgeRoom,Loop.AnticipateStop,
            C.Clock-Loop.DodgeStarted,FVector::Dist2D(Loop.DodgeOrigin,C.Player));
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
            for (int I=0; I<2; ++I) Instance->Pass[I]=PassClips[I];
            EMove Current = Instance->Travel.Update(Loop,Displacement,Delta,LastClip<0,PassClips[0]!=nullptr);
            UAnimSequence* Upper = nullptr;
            if (Loop.AirAttack && Loop.Move>=EMove::Punch1)
                Upper = Specials[5+int(Loop.Move)-int(EMove::Punch1)].Get();
            if (Upper) Current = Loop.Walking ? EMove::Run : EMove::Idle;
            else if (Loop.Move>=EMove::Punch1) Current = Loop.Move;
            double Phase = -1;
            UAnimSequence* Clip = Clips[int(Current)].Get();
            auto Base = [&](int I, double U)
            {
                if (!Specials[I]) return;
                Current = EMove::Idle;
                Clip = Specials[I].Get();
                Phase = FMath::Clamp(U,0.,1.);
            };
            if (Current==EMove::Dodge && Loop.DodgeDir!=EDodgeDir::Forward)
            {
                if (auto* Direction = Specials[int(Loop.DodgeDir)-1].Get()) Clip = Direction;
            }
            if (Current<=EMove::Run)
            {
                if (Loop.Airborne) Base(3,Loop.AirTime/Loop.Rules.JumpTime);
                else if (Current==EMove::Idle && Loop.LandedAt>=0 && Loop.Clock-Loop.LandedAt<.20)
                    Base(4,(Loop.Clock-Loop.LandedAt)/.20);
                else if (Current==EMove::Idle && Loop.SettleAt>=0 && Loop.Clock-Loop.SettleAt<.20)
                    Base(10,(Loop.Clock-Loop.SettleAt)/.20);
            }
            if (!Clip) { Current = EMove::Idle; Clip = Clips[0].Get(); }
            if (Clip)
            {
                const bool Fit = UseCloseStudy && Loop.PunchFit.Eligible() && Loop.PunchIndex() && Current==Loop.Move;
                const int Low = (Loop.PunchIndex()-1)*5+Loop.PunchFit.Low;
                UAnimSequence* A=Fit ? CloseStudy[Low].Get() : nullptr;
                UAnimSequence* B=Fit ? CloseStudy[Low+1].Get() : nullptr;
                if (Loop.FistGeometry && Loop.PunchIndex() && !Loop.AirAttack && Current==Loop.Move)
                {
                    const int K=(Loop.PunchIndex()-1)*9+Loop.PunchFit.ArcLow;
                    A=ArcClips[K].Get();
                    B=ArcClips[K+1].Get();
                }
                if (Circles[0])
                {
                    const bool WasCircling=Instance->Step.Active;
                    Instance->Step.Advance(Loop,Displacement,Delta,Current==EMove::Run && !Upper && Phase<0,LastClip<0);
                    // Authored support centres differ by one sample. A live
                    // circular stride owns the clock until it is released.
                    auto& Step=Instance->Step;
                    auto& Travel=Instance->Travel;
                    if (Step.Active && Travel.Passing)
                    {
                        if (!WasCircling && Travel.RunTime>0.)
                            Step.Phase=FMath::Fmod(Travel.PassPhase+1./24,1.);
                        Travel.PassPhase=FMath::Fmod(Step.Phase+23./24,1.);
                    }
                    for (int I=0; I<4; ++I) Instance->Steps[I]=Circles[I];
                }
                Instance->Sample(Clip,Current,Loop,LastClip<0,TravelClips,Phase,Upper,RunEdges,Clips[0].Get(),A,B);
                LastClip = int(Current);
                Body->TickAnimation(0.f,false);
                Body->RefreshBoneTransforms();
                if (GarmentDriver)
                {
                    if (!QYFitB::Apply(*Body))
                    {
                        FailEntry(ETrainingEntry::Character);
                        return;
                    }
                    if (!DriverChecked)
                    {
                        TMap<FName,float> Keys;
                        if (!QYFitB::Weights(*Body,Keys) || Keys.Num()!=28)
                        {
                            FailEntry(ETrainingEntry::Character);
                            return;
                        }
                        for (const auto& Key : Keys)
                            if (!Body->GetSkeletalMeshAsset()->FindMorphTarget(Key.Key))
                            {
                                UE_LOG(LogTemp,Error,TEXT("M1MissingMorph %s"),*Key.Key.ToString());
                                FailEntry(ETrainingEntry::Character);
                                return;
                            }
                        DriverChecked=true;
                        UE_LOG(LogTemp,Display,TEXT("M1Garment afterPose=1 driver=307af89"));
                    }
                }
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
    // A cue keeps its substep clock, but sockets must come from this frame.
    for (const auto& Pending : PendingFX) RouteFX(Pending.Cue,Pending.Contact,Pending.Normal);
    PendingFX.Reset();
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
    StopSlots(FXRouter.Tick(Loop.Clock,Loop.Stage==EStage::Travel).Stop);
    if (StrokeBorn>=0)
    {
        const double Phase=(Loop.Real-StrokeBorn)/.090;
        if (Phase>=1. || Phase<0. || NoFX) EndStroke(TEXT("expiry"));
        else
        {
            StrokeMaterial->SetScalarParameterValue(TEXT("Phase"),Phase);
            if (Replay) UE_LOG(LogTemp,Display,TEXT("M1Stroke frame=%d visible=1 phase=%.6f born=%.6f"),Frame,Phase,StrokeBorn);
        }
    }
    const bool Linked = (FXRouter.Active() & Doupo::VFX03::Bit(Doupo::VFX03::Thread))!=0;
    Thread->SetVisibility(Linked && Thread->GetStaticMesh());
    if (Linked)
    {
        const FVector End = Loop.T-N*26+FVector(0,0,104);
        if (FX[1])
        {
            FX[1]->SetVariablePosition(TEXT("User.Start"),Hand);
            FX[1]->SetVariablePosition(TEXT("User.End"),End);
        }
        if (End.Equals(Hand)) Thread->SetVisibility(false);
        Thread->SetWorldLocationAndRotation((Hand+End)*.5,FRotationMatrix::MakeFromZ(End-Hand).Rotator());
        Thread->SetWorldScale3D({.36,.36,(End-Hand).Size()/100});
    }
    const float Rate = Delta>0 ? float(FMath::Clamp((Loop.Clock-LastCombat)/Delta,.05,1.)) : 1;
    for (const auto& Part : FX)
        if (Part && Part->IsActive()) Part->SetCustomTimeDilation(Rate);
    if (Trace && !NoFX && Delta>0)
    {
        unsigned Active = 0;
        for (int I=0; I<FX.Num(); ++I)
            if (FX[I] && FX[I]->IsActive() && FX[I]->IsVisible()) Active |= 1u<<I;
        UE_LOG(LogTemp,Display,TEXT("M1FXState frame=%d mask=%u line=%d wave=%d active=%u"),
            Frame,FXRouter.Active(),Thread->IsVisible(),Wave->IsVisible(),Active);
        if (Linked)
        {
            const FVector End = Loop.T-N*26+FVector(0,0,104);
            FVector2D A = FVector2D::ZeroVector, B = FVector2D::ZeroVector;
            const auto* PC = Cast<APlayerController>(Controller);
            const bool Visible = PC && PC->ProjectWorldLocationToScreen(Hand,A,true) && PC->ProjectWorldLocationToScreen(End,B,true);
            UE_LOG(LogTemp,Display,TEXT("M1Thread frame=%d start=(%.3f,%.3f,%.3f) end=(%.3f,%.3f,%.3f) projected=%d a=(%.2f,%.2f) b=(%.2f,%.2f)"),
                Frame,Hand.X,Hand.Y,Hand.Z,End.X,End.Y,End.Z,Visible,A.X,A.Y,B.X,B.Y);
        }
    }
    LastCombat = Loop.Clock;
}

void ATrainingPawn::PlayFrame(const FInput& LiveInput, double Delta)
{
    if (Finishing)
    {
        Recorder->Finish();
        FPlatformMisc::RequestExit(false);
        return;
    }
    if (!Initialized || Delta<=0) return;
    const bool Hidden = Environment && !Environment->IsLevelVisible();
    bool Shading = false;
#if WITH_EDITOR
    if (!IsReady() && FApp::CanEverRender() && !GUsingNullRHI && Body->GetSkeletalMeshAsset())
    {
        const int BodySlots=Body->GetNumMaterials();
        for (int I=0; I<BodySlots+int(Veil!=nullptr)+int(StrokeMaterial!=nullptr); ++I)
        {
            UMaterialInterface* Material = I<BodySlots ? Body->GetMaterial(I) :
                (I==BodySlots && Veil) ? Veil.Get() : StrokeMaterial.Get();
            UMaterial* Base = Material ? Material->GetMaterial() : nullptr;
            // A whole shader map can stay incomplete with on-demand compilation.
            // Check the current feature level and outstanding compilation instead.
            const bool Missing = !Base || Base->IsCompilingOrHadCompileError(GShaderPlatformForFeatureLevel[GetWorld()->GetFeatureLevel()]);
            Shading |= Missing || Material->IsCompiling();
            if (StreamWait==0 || StreamWait%600==599)
                UE_LOG(LogTemp,Display,TEXT("M1Material slot=%d name=%s missing=%d compiling=%d complete=%d"),I,
                    *GetNameSafe(Material),Missing,Material && Material->IsCompiling(),Material && Material->IsComplete());
        }
    }
#endif
    if (Hidden || Shading)
    {
        if (!StreamWait++)
        {
            WaitSince=FPlatformTime::Seconds();
            Entry=ETrainingEntry::Loading;
        }
        if (StreamWait==1 || StreamWait%600==0)
            UE_LOG(LogTemp,Display,TEXT("M1Waiting stream=%d material=%d"),Hidden,Shading);
        if (FPlatformTime::Seconds()-WaitSince>=30)
        {
            const ETrainingEntry Reason=Hidden ? ETrainingEntry::StreamTimeout : ETrainingEntry::Materials;
            // Bound unattended evidence collection. An interactive session
            // keeps polling the real level and shader jobs after the warning.
            if (Replay) { FailEntry(Reason); return; }
            if (Entry!=Reason)
            {
                UE_LOG(LogTemp,Display,TEXT("M1SlowEntry stream=%d material=%d retry=auto"),Hidden,Shading);
                Entry=Reason;
            }
        }
        return;
    }
    if (Entry==ETrainingEntry::StreamTimeout || Entry==ETrainingEntry::Materials)
    {
        UE_LOG(LogTemp,Display,TEXT("M1EntryRecovered wait=%.3f"),FPlatformTime::Seconds()-WaitSince);
        Entry=ETrainingEntry::Loading;
    }
    if (PrewarmFrames>0)
    {
        if (PrewarmFrames==6)
        {
            if (Veil)
            {
                // First-use PSO creation can hide a freshly swapped mesh for
                // one render. Exercise both slots before exposing the world.
                Veil->SetScalarParameterValue(TEXT("OcclusionFade"),.5f);
                Dummy->SetMaterial(0,Veil);
            }
            if (StrokeMaterial)
            {
                // Prime behind the loading HUD. No combat ID or cue is
                // allocated. The first Hit resets phase and projected gain.
                StrokeMaterial->SetScalarParameterValue(TEXT("Gain"),1.f);
                StrokeMaterial->SetScalarParameterValue(TEXT("Phase"),.12f);
                PalmStroke->SetVisibility(true);
                UE_LOG(LogTemp,Display,TEXT("M1StrokeWarm run=%s frames=6 center=%s"),*RunIdentity,*PalmStroke->GetComponentLocation().ToString());
            }
            // Re-prime once after streaming. A long load can outlive a burst.
            for (auto& Part : FX)
            {
                if (!Part || !Part->GetAsset()->IsReadyToRun()) continue;
                Part->Activate(true);
                Part->AdvanceSimulation(1,.016f);
            }
        }
        if (Veil && PrewarmFrames==3)
        {
            Dummy->SetMaterial(0,SolidPost);
            Veil->SetScalarParameterValue(TEXT("OcclusionFade"),0.f);
            UE_LOG(LogTemp,Display,TEXT("M1VeilWarm run=%s restored=%d"),*RunIdentity,Dummy->GetMaterial(0)==SolidPost);
        }
        if (--PrewarmFrames>0) return;
        ClearFX();
    }
    if (!IsReady())
    {
        if (Replay && Warmup++<(Recorder ? 120 : 45)) return;
        UE_LOG(LogTemp,Display,TEXT("M1Ready streamWait=%d replay=%d shading=%s inputFov=%.1f reach=%.1f stop=%.1f shoulder=%.1f free=%.1f lock=%.1f height=%.1f close=%.1f orbit=%.1f run=%s"),
            StreamWait,Replay,GUsingNullRHI ? TEXT("NullRHI") : TEXT("ready"),Loop.Camera.Framing.Fov,Loop.FistReach,Loop.StopDistance,Loop.Shoulder,Loop.Camera.Framing.FreeArm,
            Loop.Camera.Framing.LockArm,Loop.Camera.Framing.Height,Loop.Camera.Framing.CloseAngle,Loop.OrbitLimit,*RunIdentity);
        StreamWait = 0;
        Entry = ETrainingEntry::Ready;
        // This tick publishes the first interactive HUD. Its input belongs to
        // the previous (loading) frame and must never fire on arrival.
        if (!Replay) return;
    }
    if (Replay && Frame==0 && !Motion && !Audit && !FParse::Param(FCommandLine::Get(),TEXT("M1Tour")))
        UE_LOG(LogTemp,Display,TEXT("M1Walk run=%s realtime=%d begin=1.400 end=%.3f"),*RunIdentity,Recorder.IsValid(),Recorder ? 2.15 : 2.10);
    if (Recorder && Frame==0)
    {
        if (!GetWorld()->GetGameViewport() || !Recorder->Open(GetWorld()->GetGameViewport()->GetWindow()))
        {
            UE_LOG(LogTemp,Error,TEXT("M1Recorder cannot open game surface or new run file"));
            Recorder.Reset();
            FPlatformMisc::RequestExit(false);
            return;
        }
    }
    if (Replay && Audit) { AuditFrame(Delta); return; }
    FInput Input = Motion ? MotionInput(Delta) : Replay ? Doupo::Training::Replay(
        ReplayTime,Recorder && PreviousDelta>0 ? PreviousDelta : Delta,Recorder.IsValid()) : LiveInput;
    PreviousDelta = Delta;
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
    if (Veil) UpdatePostVisibility(Delta);
    // Read-only residency snapshots. Do not pin mips or change streaming policy.
    if (GDynamicRHI && !GUsingNullRHI && (Frame==0 || Frame==30 || Frame==120 || Frame==300 || (Shots && TrialBody && Frame%15==0)))
    {
        const auto* Stream=IConsoleManager::Get().FindConsoleVariable(TEXT("r.TextureStreaming"));
        for (int Slot=0; Slot<Body->GetNumMaterials(); ++Slot)
        {
            const UMaterialInterface* Mat=Body->GetMaterial(Slot);
            if (!Mat) continue;
            TArray<UTexture*> Used;
            Mat->GetUsedTextures(Used);
            for (auto* Item : Used)
            {
                const UTexture2D* Tex=Cast<UTexture2D>(Item);
                if (!Tex) continue;
                const int Mips=Tex->GetNumMips(), Resident=Tex->GetNumResidentMips();
                const int Shift=FMath::Clamp(Mips-Resident,0,30);
                UE_LOG(LogTemp,Display,TEXT("M1Texture run=%s frame=%d slot=%d stream=%d name=%s full=%dx%d resident=%d/%d top=%dx%d"),
                    *RunIdentity,Frame,Slot,Stream ? Stream->GetInt() : -1,*Tex->GetPathName(),
                    Tex->GetSizeX(),Tex->GetSizeY(),Resident,Mips,
                    Resident ? FMath::Max(1,Tex->GetSizeX()>>Shift) : 0,Resident ? FMath::Max(1,Tex->GetSizeY()>>Shift) : 0);
            }
        }
    }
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
    if (Recorder)
    {
        Recorder->Mark(Frame);
        UE_LOG(LogTemp,Display,TEXT("M1Realtime frame=%d round=%d at=%.9f delta=%.9f wall=%.9f stamp=%.9f"),
            Frame,Loop.Round,ReplayTime,Delta,LastFrameStamp==0 ? 0. : Stamp-LastFrameStamp,Stamp);
    }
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
    if (Motion && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1FistProof")))
    {
        const double Time=2.*(Frame%MotionSpan)/MotionSpan;
        Snap=Time>=.50 && Time<=.80;
    }
    if (Study && Shots)
    {
        const int Tick = Frame%MotionSpan;
        const int Step = MotionSpan/2;
        Snap |= Tick==Step/2 || Tick==Step+Step/2;
        const int SceneIndex = Frame/MotionSpan;
        if (SceneIndex==26 || SceneIndex==4)
            Snap |= Tick>=.84*Step && Tick<=1.10*Step;
        if (SceneIndex>=15)
            Snap |= Tick>=Step*.4 && Tick<=Step*.90 && Tick%FMath::Max(1,Step/15)==0;
        if (SceneIndex==13 || SceneIndex==8 || SceneIndex==7 || SceneIndex==24 || SceneIndex==25)
            Snap |= Tick%FMath::Max(1,Step/5)==0 || Tick==1;
        for (const auto& E : Loop.Events)
            Snap |= E.Kind=="Hit" || E.Kind=="Apex" || E.Kind=="Land" || E.Kind=="DodgePlant" || E.Kind=="DodgeBlock";
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1ContactShots")))
    {
        const int Slot=Frame/MotionSpan;
        const double T=2.*(Frame%MotionSpan)/MotionSpan;
        const bool Combo=Slot==3 || Slot==4 || Slot==14 || Slot==26 || Slot==27 || Slot==33 || Slot==34;
        Snap=(Combo && T>=.8 && T<=1.14) || (Slot==3 && T>=.35 && T<=.54) ||
            (Slot==13 && T>=.25 && T<1.28) || (Slot==8 && T>=.63 && T<1.18);
        if (Loop.Camera.Framing.CloseTrial)
            Snap |= ((Slot==7 || Slot==24 || Slot==25) && T>=.22 && T<1.58) ||
                ((Slot==3 || Slot==4 || Slot==14) && T>=.10 && T<1.85) ||
                (Slot==13 && T>=.1 && T<=1.65);
        if (Loop.Camera.Framing.StaticTest)
            Snap=Combo && T>=.84 && T<=1.06;
        else if (!Side)
        {
            Snap |= (Slot==5 || Slot==16) && T>=.34 && T<=.77;
            Snap |= (Slot==17 || Slot==23) && T>=.80 && T<=1.22;
            Snap |= Slot>=28 && Slot<=32 && T>=.28 && T<=1.15;
            Snap |= Slot==20 && T>=1.43;
            Snap |= Slot<=2 && (Frame%MotionSpan==MotionSpan/4 || Frame%MotionSpan==3*MotionSpan/4);
        }
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1CoverShots")))
    {
        const int Slot=Frame/MotionSpan;
        const double T=2.*(Frame%MotionSpan)/MotionSpan;
        Snap=(Slot<=2 && (Frame%MotionSpan==MotionSpan/4 || Frame%MotionSpan==3*MotionSpan/4)) ||
            ((Slot==7 || Slot==8 || Slot==24 || Slot==25) && T>=1.10) ||
            ((Slot==10 || Slot==11 || Slot==13 || Slot==18 || Slot>=27) && T>=.30);
        if (FParse::Param(FCommandLine::Get(),TEXT("M1ControlProof")))
            Snap=(Slot<=2 && (Frame%MotionSpan==MotionSpan/4 || Frame%MotionSpan==3*MotionSpan/4)) ||
                ((Slot==13 || Slot==28 || Slot>=29) && ((T>=.32 && T<=.98) || (T>=1.26 && T<1.70) ||
                 Frame%MotionSpan==MotionSpan-1 || (Slot==39 && T>=1.60) ||
                 (Slot==36 && T>=.965 && T<1.26) || Slot==28));
        if (FParse::Param(FCommandLine::Get(),TEXT("M1HoldProof")))
        {
            const int Case=Slot/3;
            const double Age=T+2.*(Slot%3);
            Snap=(Veil && ((Age>=1.65 && Age<=2.30) || (Age>=2.92 && Age<3.35) ||
                  (Case==4 && Age>4.3 && Age<4.7) ||
                  ((Case==7 || Case==8 || Case==11) && Age>=3.35 && Age<=4.20))) || Frame%10==0 || Frame%MotionSpan==MotionSpan-1 ||
                (Case<2 && ((Age>=1.62 && Age<2.10) || (Age>=3. && Age<3.50))) ||
                (Case==2 && Age>=4. && Age<4.50) || (Case==3 && Age>=.3 && Age<2.10);
        }
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1ResetProof")))
    {
        const double T=2.*Frame/MotionSpan;
        Snap=T<=1. || Frame%(MotionSpan/4)==0 || (T>=5.4 && T<=6.) || (T>=7. && T<7.7) ||
            (T>=10.9 && T<=11.5) || (T>=12.5 && FMath::Fmod(T-12.5,2.)<1.1);
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1OmitProof")))
    {
        const double T=2.*Frame/MotionSpan;
        Snap=Frame%(MotionSpan/4)==0 || (T>=4.7 && T<=6.4) || (T>=13. && T<=14.3);
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1ResourceProof")))
    {
        const double T=2.*Frame/MotionSpan;
        Snap=Frame%(MotionSpan/4)==0 || (T>=.87 && T<1.4) || (T>=5.5 && T<5.9) || (T>=7.3 && T<7.95) ||
            (T>=9.95 && T<=10.15) || (T>=10.95 && T<=11.3) || (T>=16.9 && T<=17.2) ||
            (T>=17.95 && T<=18.5) || (T>=19.9 && T<=20.55) ||
            (T>=22. && (FMath::Abs(FMath::Fmod(T-22.,12.)-7.)<.4 || FMath::Abs(FMath::Fmod(T-22.,12.)-10.)<.4));
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1RetryProof")))
    {
        const double T=2.*Frame/MotionSpan;
        Snap=Frame%(MotionSpan/4)==0 || (T>=4.1 && T<=4.5) || (T>=5.15 && T<5.65) ||
            (T>=10. && T<10.5) || (T>=16.45 && T<17.55) ||
            (T>=19. && T<=23.5 && Frame%3==0);
    }
    if (Shots && BodyReview && FParse::Param(FCommandLine::Get(),TEXT("M1PalmProof")))
    {
        const int Slot=Frame/MotionSpan;
        const double T=2.*(Frame%MotionSpan)/MotionSpan;
        Snap=(Slot==14 && T>=.05 && T<=1.5) || (Slot>=16 && T>=.56 && T<=1.02);
    }
    if (Shots && BodyReview && Loop.Camera.Framing.DodgeView)
    {
        const int Slot=Frame/MotionSpan;
        const double At=2.*(Frame%MotionSpan)/MotionSpan;
        Snap=Slot>=4 && Slot<=12 && At>=.30 && At<=1.20;
    }
    if (Study && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1ClothShots")))
    {
        const int Slot=Frame/MotionSpan;
        const double T=2.*(Frame%MotionSpan)/MotionSpan;
        if (BodyReview)
            Snap=(Slot<2 && T>=.16 && T<=1.05) || (Slot==2 && T>=.64 && T<1.7) ||
                ((Slot==8 || Slot==11) && T>=.35 && T<=.88);
        else if (StepReview) Snap=(Slot<2 || Slot>=4) && T>=.13 && T<1.1;
        else Snap=Slot>=4 ? T>=.05 && T<=1.8 : T>=.78 && T<1.41;
    }
    if (Motion && Shots && FParse::Param(FCommandLine::Get(),TEXT("M1Feedback")))
    {
        // Deliberately keep the six framing shots. Add the live palm and
        // blocking transitions, then every step of the same-round retry.
        const int Slot = Frame/MotionSpan;
        // Capture actual landing frames, including the airborne attacks
        // where hit-stop moves the landing away from the nominal .85 s.
        for (const auto& C : Loop.Events) Snap |= C.Kind=="Land";
        if (Slot>=30)
        {
            const int Hz = MotionSpan/2, Tick = Frame%MotionSpan;
            constexpr double Sample[] = {.50,.70,.76667,.46667,.68,.60,.65,.48,.90};
            const int Center = FMath::RoundToInt(Sample[Slot-30]*Hz);
            Snap |= FMath::Abs(Tick-Center)<=1 || Tick==MotionSpan-2;
            if (Slot==38) Snap |= Tick==FMath::RoundToInt(.73333*Hz);
            if (Slot==36) Snap |= Tick==Hz || Tick==FMath::RoundToInt(1.6*Hz);
        }
        if (Slot>=24)
        {
            for (const auto& C : Loop.Events)
                Snap |= C.Kind=="PullStart" || C.Kind=="Hit" || C.Kind=="Blocked" ||
                    C.Kind=="DodgePush" || C.Kind=="DodgePlant" || C.Kind=="DodgeBlock";
        }
    }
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
    if (Shots && TrialBody && FParse::Param(FCommandLine::Get(),TEXT("M1CL05")))
    {
        if (!Motion) Snap |= Frame==0 || Frame==1 || Frame==30 || Frame==60 || Frame==120;
        if (FParse::Param(FCommandLine::Get(),TEXT("M1Portrait")))
            Snap=Frame==0 || Frame==1 || Frame%(MotionSpan/4)==MotionSpan/4-1;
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
            Frame+1,Num,Total>0 ? 1000.*Num/Total : 0.,!GUsingNullRHI,Recorder.IsValid() || Movie || Shots || FParse::Param(FCommandLine::Get(),TEXT("M1Hits")) || FParse::Param(FCommandLine::Get(),TEXT("M1Dodge")));
        const bool Pass = Motion ? MotionFrames>0 && !AuditErrors : Touring ? Completed && Passes==1 && Loop.Chains==1 && Loop.Round==2 :
            Completed && Passes==3 && Loop.Chains==1 && Loop.Round==5;
        UE_LOG(LogTemp,Display,TEXT("M1Result %s tutorial=%d free=%d rounds=%d frames=%d wallAvgMs=%.3f wallP95Ms=%.3f"),
            Pass ? TEXT("PASS") : TEXT("FAIL"),Completed,Passes,Loop.Round,Frame+1,
            Num ? Total/Num : 0,Num ? FrameTimes[int32((Num-1)*.95)] : 0);
        if (Recorder) Finishing = true;
        else FPlatformMisc::RequestExit(false);
    }
}
