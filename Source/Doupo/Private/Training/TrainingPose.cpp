#include "TrainingPose.h"
#include "TrainingCourt.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace Doupo::Training
{
const FName FLookWeights::Names[] = {TEXT("Look00"),TEXT("Look01"),TEXT("Look02"),TEXT("Look10"),
    TEXT("Look11"),TEXT("Look12"),TEXT("Look21"),TEXT("Look22")};

FLookWeights::FLookWeights(double YawDeg,double PitchDeg)
{
    // TA10 Head_Edit02. UE -Y is character left. Negative morph values are intentional.
    const double Z = FMath::DegreesToRadians(FMath::Clamp(YawDeg,-15.,15.));
    const double X = -FMath::DegreesToRadians(FMath::Clamp(PitchDeg,-10.,10.));
    const double Sz = FMath::Sin(Z), Cz = FMath::Cos(Z), Sx = FMath::Sin(X), Cx = FMath::Cos(X);
    Value[0] = float((Cz-1)/.04);
    Value[1] = float(-Sz*Cx/.26);
    Value[2] = float(Sz*Sx/.05);
    Value[3] = float(Sz/.26);
    Value[4] = float((Cz*Cx-1)/.06);
    Value[5] = float(-Cz*Sx/.18);
    Value[6] = float(Sx/.18);
    Value[7] = float((Cx-1)/.02);
}

// ANIM-02 hands.json. Time, left fist, right fist. Blink is independent.
static constexpr double Lengths[] = {3.6,.6,.28,.62,.62,.88,.733125,.9};
FVector HandWeights(EMove Move, double Age, bool Back)
{
    static const FVector Keys[][7] = {
        {{0,0,0},{.9,.16,.23},{1.8,.08,.12},{2.7,.18,.11},{3.6,0,0}},
        {{0,.58,.58},{.6,.58,.58}},
        {{0,0,0},{.05,.72,.78},{.17,.72,.78},{.28,0,0}},
        {{0,0,0},{.10,1,.88},{.34,1,.88},{.48,.66,.72},{.62,0,0}},
        {{0,0,0},{.09,.88,1},{.32,.88,1},{.47,.72,.68},{.62,0,0}},
        {{0,0,0},{.15,1,.94},{.46,1,.94},{.64,.65,.62},{.88,0,0}},
        {{0,0,0},{.085,.78,.18},{.145,.86,0},{.18,.86,0},{.283125,.86,.64},{.383125,.84,.94},{.733125,0,0}},
        {{0,0,0},{.15,.94,1},{.40,.94,1},{.64,.60,.75},{.90,0,0}}
    };
    const auto& Row = Keys[int(Move)];
    FVector Result = Row[0];
    for (int I=1; I<7 && Row[I].X>0; ++I)
    {
        Result = FMath::Lerp(Row[I-1],Row[I],FMath::SmoothStep(Row[I-1].X,Row[I].X,Age));
        if (Age<=Row[I].X) break;
    }
    if (Back && Move==EMove::Dodge)
    {
        const double Guard = FMath::SmoothStep(.033,.090,Age)*(1.-FMath::SmoothStep(.180,.255,Age));
        Result.Y = FMath::Lerp(Result.Y,.12,Guard);
    }
    const double Blink = Move==EMove::Idle ?
        FMath::SmoothStep(2.38,2.42,Age)*(1-FMath::SmoothStep(2.47,2.53,Age)) : 0;
    return {Result.Y,Result.Z,Blink};
}

double SourceTime(EMove Move, const FLoop& Loop, double SinceSwitch)
{
    if (Move==EMove::Idle || Move==EMove::Run) return FMath::Fmod(SinceSwitch,Lengths[int(Move)]);
    if (Move==EMove::Dodge && Loop.DodgeBlockedAt>=0 && !(Loop.MotionC3 && Loop.DodgeDir==EDodgeDir::Back))
    {
        const double T = Loop.Elapsed, Brake = Loop.DodgeBlockedAt;
        const double End = Loop.Rules.DodgeDuration;
        const double Weight = FMath::SmoothStep(0.,.068,T-Brake);
        return FMath::Lerp(T,FMath::Max(T,End*15.6/17.),Weight);
    }
    if (Move!=EMove::Pull || Loop.Stage==EStage::Windup) return Loop.Clock-Loop.Started;
    // Keep the palm and fingers moving during variable travel. Active and recovery
    // each have their own source interval and must not rewind to 0.18.
    if (Loop.Stage==EStage::Travel)
    {
        const double Remaining = (Loop.Distance()-Loop.Rules.PullStop)/Loop.Rules.PullSpeed;
        return .18+.103125*Loop.Elapsed/FMath::Max(1.e-6,Loop.Elapsed+Remaining);
    }
    if (Loop.Stage==EStage::Active) return .283125+Loop.Elapsed;
    return .383125+Loop.Elapsed;
}

void FCircleStep::Advance(const FLoop& Loop,const FVector& Moved,double Dt,bool Running,bool Reset)
{
    if (Reset || !Loop.Camera.Locked || Loop.Airborne || Loop.Stage!=EStage::Ready || Dt<=0)
    {
        *this={};
        return;
    }
    Returning=Active && Blend>.2 && !Running;
    if (!Running) { Active=false; Rim=false; Blend=Clock=0; return; }
    // Measure the swept arc, never key state or the optical yaw. This also
    // distinguishes a slow scrape along the boundary from standing still.
    const FVector End=Loop.T-Loop.P, Begin=End+Moved;
    const double R=.5*(Begin.Size2D()+End.Size2D());
    const double Travel=Moved.Size2D();
    const double Angle=FMath::Atan2((Begin^End).Z,Begin|End);
    const double Radial=FMath::Abs(Begin.Size2D()-End.Size2D());
    Speed=Travel/Dt;
    if (Travel<.001) return;
    const double MaxSpeed=Loop.Rules.Speed;
    const bool Slow=Speed<MaxSpeed*(Rim ? .30 : .20);
    Rim=Slow && R>191. && Loop.P.Size2D()>558 && Radial<.35*Travel;
    const double Side=1.-FMath::SmoothStep(.12,.35,Radial/Travel);
    const double Target=Rim ? 1. : Side*(1.-FMath::SmoothStep(108.,191.,R));
    const double Direction=Angle>0 ? 1. : 0.;
    if (!Active && Target>0.)
    {
        Phase=Direction>0 ? 1./6 : 2./3;
        Left=Direction;
        Active=true;
        Clock=Progress=0.;
    }
    if (!Active) return;
    Clock+=Dt;
    Left+=FMath::Clamp(Direction-Left,-Dt/.105,Dt/.105);
    Radius=Rim ? 0. : FMath::Clamp((R-66.)/42.,0.,1.);
    Blend+=FMath::Clamp(Target-Blend,-Dt/.09,Dt/.09);
    if (Blend<=0 && Target==0) { Active=false; return; }
    const double Period=.50-.10*Radius;
    const double ShortStride=Rim ? 103.67 : UE_DOUBLE_PI*FMath::Clamp(R,66.,108.)*Period;
    const double Stride=FMath::Lerp(MaxSpeed*.6,ShortStride,Target);
    Progress+=FMath::Abs(Angle)*R/Stride;
    Phase=FMath::Fmod(Phase+FMath::Abs(Angle)*R/Stride,1.);
}

EMove FTravelBlend::Update(const FLoop& Loop, const FVector& Displacement, double Dt, bool Reset, bool AllowPass)
{
    const bool OverlayWalk = Loop.AirAttack && Loop.Move>=EMove::Punch1 && Loop.Walking;
    if (Reset || (Loop.Stage!=EStage::Ready && !OverlayWalk) || Dt<=0)
    {
        *this = FTravelBlend{};
        return Loop.Move;
    }

    // Use resolved movement after sliding/orbiting. Ignore contact jitter and
    // bridge a short neutral input during A/D reversals without restarting Run.
    const double Speed = Loop.Walking ? Displacement.Size2D()/Dt : 0.;
    if (Speed<(Running ? 12. : 24.))
    {
        if (Running && Loop.Camera.Locked && (Quiet+=Dt)<.05) return EMove::Run;
        *this = FTravelBlend{};
        return EMove::Idle;
    }

    const FVector Axis = Displacement.GetSafeNormal2D();
    // Reconstruct the same pre-step heading used by FLoop::Aim. The end
    // heading would bias close diagonals toward the back clip at low FPS.
    const FVector Heading = Loop.Camera.Locked ? (Loop.T-Loop.P+Displacement).GetSafeNormal2D() : Loop.Facing;
    const double Forward = Axis | Heading;
    const double Right = Axis | FVector(-Heading.Y,Heading.X,0);
    // The chord of a close orbit has a small radial component.
    const double X = FMath::Abs(Forward)<.12 ? 0. : Forward;
    const double Y = FMath::Abs(Right)<.12 ? 0. : Right;
    const double Target[] = {FMath::Max(0.,X),FMath::Max(0.,-Y),FMath::Max(0.,Y),FMath::Max(0.,-X)};
    const double Sum = Target[0]+Target[1]+Target[2]+Target[3];
    if (Sum<=UE_SMALL_NUMBER) return Running ? EMove::Run : EMove::Idle;
    // Exact critically damped response to a new direction. No overshoot or
    // discontinuous weight velocity, even when interrupted by another turn.
    // A short lateral reversal can send the next foot to the wrong side
    // just as it lands. Ease the transfer in flight, settle during support.
    const int Side = X==0 && Quiet==0 ? (Y>0 ? 1 : -1) : 0;
    if (Side!=LastSide)
    {
        QuickTurn = Side && LastSide && SideTime>=.095 && SideTime<=.195;
        SideTime = 0;
        LastSide = Side;
    }
    // Begin settling just before contact; resolved arc chords advance the
    // gait slightly less than one nominal frame per simulation step.
    // Use resolved displacement for the very first frame and the support
    // forecast too. A full wall delta advanced a close start by ~22 ms.
    const double Stride=Loop.Camera.Locked ? Displacement.Size2D()/Loop.Rules.Speed : Dt;
    if (!Running) FirstStep=Stride;
    const double HalfStride = FMath::Fmod(RunTime+(Running ? FirstStep : 0.)+Stride+.010,.30);
    const double Landing = SideTime>.10 ? .014 : .020;
    const double Response = QuickTurn && SideTime<.22 ? (HalfStride<.13 ? Landing : .066) : .030;
    SideTime += Dt;
    const double Step = Dt/Response, Decay = Running ? FMath::Exp(-Step) : 0.;
    for (int I=0; I<4; ++I)
    {
        const double Goal = Target[I]/Sum;
        Weight[I] = Goal+Decay*(Weight[I]-Goal+Step*(Lead[I]-Goal));
        Lead[I] = Goal+Decay*(Lead[I]-Goal);
    }
    // PassSide: one support clock for both directions. Blend the stride
    // length, not the distance (a diagonal still travels the full chord).
    if (AllowPass && !Loop.Airborne && !OverlayWalk)
    {
        const double Lateral=Weight[1]+Weight[2];
        if (!Passing && Lateral>.001)
        {
            PassPhase=Running ? FMath::Fmod((RunTime+FirstStep+.1)/.6+1./24,1.) : 0.;
            Passing=true;
        }
        if (Passing)
            PassPhase=FMath::Fmod(PassPhase+Displacement.Size2D()/FMath::Lerp(360.,240.,Lateral),1.);
    }
    else Passing=false;
    if (Running)
        RunTime += Stride;
    Quiet = 0;
    Running = true;
    return EMove::Run;
}

// Blend from the actual last rendered local pose, including interrupted blends.
// No root extraction, timers, notifications or gameplay callbacks run here.
struct FPoseSampler : FAnimInstanceProxy
{
    explicit FPoseSampler(UAnimInstance* Owner) : FAnimInstanceProxy(Owner) {}
    TWeakObjectPtr<UAnimSequence> Assets[4];
    float Weights[4] = {};
    double Phase = 0, PassPhase = -1;
    FCircleStep Step;
    TWeakObjectPtr<UAnimSequence> Circle[4];
    bool Stopping=false, StopSole=false;
    bool StudyFeet=false, FreshStep=false, AtRim=false, PreviousRim=false, HasLastFeet=false;
    int Leader=0;
    FTransform FootWorld[2], Launch[2], Touch, FollowUp;
    FTransform PlantFrame;
    bool PlantValid=false;
    FQuat ReferenceFoot[2];
    float LegAlpha=1;
    int ThighIndex[2]={INDEX_NONE,INDEX_NONE};
    double FootTravel=0., ContactTime=0.;
    int32 Balls[2]={INDEX_NONE,INDEX_NONE};
    int32 PelvisIndex = INDEX_NONE, SpineIndex = INDEX_NONE;
    TWeakObjectPtr<UAnimSequence> OverlayClip;
    double UpperPhase = 0;
    float UpperWeight = 0;
    TWeakObjectPtr<UAnimSequence> CloseA, CloseB;
    double ShortWeight = 0;
    double RestWeight = 0;
    TWeakObjectPtr<UAnimSequence> RestClip;
    float Alpha = 1;
    TArray<FTransform> Last, From;
    bool Switch = false;
    // Follow the planted ankle only during its authored support window.
    // Clamp both offset and rate: a reversal cannot drag the whole body
    // across the capsule. Release during the airborne part of the cycle.
    int32 FootIndex[2] = {INDEX_NONE,INDEX_NONE};
    FTransform BodyFrame=FTransform::Identity;
    FVector Anchor = FVector::ZeroVector, Follow = FVector::ZeroVector;
    int32 Support = -1;
    double SinceLast = 0;
    bool Stabilize = false, Turn = false, WasIdle = false, Starting = false, Planted = false;
    double StartAge = 0;
    FVector FirstContact = FVector::ZeroVector;

    // Opposite-direction clips reach a similar ankle height with different
    // leg angles. Blending the angles alone extends the foot through the floor.
    // Bend only this leg in its current plane, keeping foot rotation and lengths.
    void FitAnkle(FCompactPose& Pose, int Side, FVector Shift = FVector::ZeroVector, bool Takeoff = false)
    {
        if (FootIndex[Side]==INDEX_NONE) return;
        const auto Foot = Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Side]));
        if (Foot.GetInt()==INDEX_NONE) return;
        const auto Calf = Pose.GetParentBoneIndex(Foot);
        if (Calf.GetInt()==INDEX_NONE) return;
        const auto Thigh = Pose.GetParentBoneIndex(Calf);
        if (Thigh.GetInt()==INDEX_NONE) return;
        const auto Hip = Pose.GetParentBoneIndex(Thigh);
        if (Hip.GetInt()==INDEX_NONE || Pose.GetParentBoneIndex(Hip).GetInt()!=0) return;
        const FTransform H = Pose[Hip]*Pose[FCompactPoseBoneIndex(0)];
        const FTransform A = Pose[Thigh]*H, B = Pose[Calf]*A, C = Pose[Foot]*B;
        FVector End = C.GetLocation();
        // Anchor the displayed right foot at the start of the first stance.
        // Rotate the leg as a unit until ground contact requires more bend.
        if (Takeoff && StartAge<=0.)
        {
            if (Side==0)
            {
                FirstContact = BodyFrame.TransformPosition(End);
                Planted = true;
            }
            return;
        }
        if (Takeoff && Side==0 && Planted)
        {
            FVector Pull = BodyFrame.InverseTransformPosition(FirstContact)-End;
            Pull.Z = 0;
            const double Ease = FMath::SmoothStep(0.,.06,StartAge)*(1.-FMath::SmoothStep(.19,.29,StartAge));
            const FVector Reach = End-A.GetLocation();
            const FQuat Tilt = FQuat::FindBetweenVectors(Reach,Reach+Pull.GetClampedToMaxSize(10.)*Ease);
            End = A.GetLocation()+Tilt.RotateVector(Reach);
            if (End.Z>=8.8)
            {
                Pose[Thigh].SetRotation((H.GetRotation().Inverse()*Tilt*A.GetRotation()).GetNormalized());
                Pose[Foot].SetRotation(((Tilt*B.GetRotation()).Inverse()*C.GetRotation()).GetNormalized());
                return;
            }
        }
        if (End.Z>=8.8 && Shift.IsNearlyZero()) return;
        End += Shift;
        End.Z = FMath::Max(8.8,End.Z);
        const FVector Upper = B.GetLocation()-A.GetLocation();
        const FVector Lower = C.GetLocation()-B.GetLocation();
        const FVector Axis = End-A.GetLocation();
        const double D = Axis.Size();
        if (D<1. || D>=Upper.Size()+Lower.Size()) return;
        const FVector Dir = Axis/D;
        FVector Bend = (Upper-Dir*(Upper | Dir)).GetSafeNormal();
        if (Takeoff)
        {
            const FVector OldDir = (C.GetLocation()-A.GetLocation()).GetSafeNormal();
            Bend = FQuat::FindBetweenNormals(OldDir,Dir).RotateVector((Upper-OldDir*(Upper | OldDir)).GetSafeNormal());
        }
        if (Bend.IsNearlyZero()) return;
        const double Along = (D*D+Upper.SizeSquared()-Lower.SizeSquared())/(2.*D);
        const FVector Knee = Dir*Along+Bend*FMath::Sqrt(FMath::Max(0.,Upper.SizeSquared()-Along*Along));
        const FQuat UpperQ = FQuat::FindBetweenVectors(Upper,Knee)*A.GetRotation();
        const FQuat LowerQ = FQuat::FindBetweenVectors(Lower,Axis-Knee)*B.GetRotation();
        Pose[Thigh].SetRotation((H.GetRotation().Inverse()*UpperQ).GetNormalized());
        Pose[Calf].SetRotation((UpperQ.Inverse()*LowerQ).GetNormalized());
        Pose[Foot].SetRotation((LowerQ.Inverse()*C.GetRotation()).GetNormalized());
    }

    double ShortStop=-1, BackAge=0;
    void ShortLanding(FPoseContext& Output)
    {
        // ANIM-03 ADOPT: keep the normal pelvis/guard. Sample the ankle
        // endpoints from the same compressed clip, never a previous render.
        if (ShortStop<0 || !Assets[0].IsValid()) return;
        const bool InPlace=ShortStop<.05;
        const double Trigger=FMath::Max(0.,ShortStop-.07);
        if (!InPlace && BackAge<=Trigger) return;
        FPoseContext Start(Output), Rest(Output);
        FAnimationPoseData Original(Start), PlantData(Rest);
        const auto* Clip=Assets[0].Get();
        Clip->GetAnimationPose(Original,FAnimExtractContext(Trigger/.28*Clip->GetPlayLength()));
        Clip->GetAnimationPose(PlantData,FAnimExtractContext(double(Clip->GetPlayLength())));
        auto Component=[](const FCompactPose& Pose,FCompactPoseBoneIndex Bone)
        {
            FTransform Transform=FTransform::Identity;
            for (; Bone.GetInt()!=INDEX_NONE; Bone=Pose.GetParentBoneIndex(Bone)) Transform*=Pose[Bone];
            return Transform;
        };
        for (int Side=0; Side<2; ++Side)
        {
            if (FootIndex[Side]==INDEX_NONE) continue;
            auto& Pose=Output.Pose;
            const auto Bone=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Side]));
            if (Bone.GetInt()==INDEX_NONE) continue;
            const FVector Idle=Side ? FVector(12.6,-16.9,8.8) : FVector(-13.,16.9,8.8);
            const FVector Wide=Side ? FVector(19.9,-20.6,8.8) : FVector(-20.3,20.6,8.8);
            const FTransform Begin=Component(Start.Pose,Bone);
            const double K=InPlace ? 1. : FMath::SmoothStep(0.,Side ? .083 : .070,BackAge-Trigger);
            const double ReturnAt=ShortStop+(Side ? .099 : .049);
            const double Release=InPlace ? 1. : FMath::SmoothStep(ReturnAt,ReturnAt+.048,BackAge);
            FVector Goal=FMath::Lerp(Begin.GetLocation(),Wide,K);
            Goal.Z+=4.8*FMath::Sin(UE_DOUBLE_PI*K);
            Goal=FMath::Lerp(Goal,Idle,Release);
            Goal.Z+=3.6*FMath::Sin(UE_DOUBLE_PI*Release);
            FitAnkle(Pose,Side,Goal-Component(Pose,Bone).GetLocation());
            const FQuat Desired=FQuat::Slerp(Begin.GetRotation(),Component(Rest.Pose,Bone).GetRotation(),K);
            const FQuat Shin=Component(Pose,Pose.GetParentBoneIndex(Bone)).GetRotation();
            Pose[Bone].SetRotation((Shin.Inverse()*Desired).GetNormalized());
        }
    }

    FVector StabilizeStep(FCompactPose& Pose)
    {
        const double Frame = Phase*36.;
        const int32 Side = Frame<18 ? 0 : 1;
        const double Age = Frame-18*Side;
        if (!Stabilize || Switch || SinceLast>.1)
        {
            Support = -1;
            Follow = FVector::ZeroVector;
        }
        if (!Stabilize || FootIndex[Side]==INDEX_NONE) return FVector::ZeroVector;
        FVector Goal = FVector::ZeroVector;
        if (Age<=6.0001)
        {
            auto Bone = Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Side]));
            if (Bone.GetInt()==INDEX_NONE) return FVector::ZeroVector;
            FVector Ankle = FVector::ZeroVector;
            while (Bone.GetInt()!=INDEX_NONE)
            {
                Ankle = Pose[Bone].TransformPosition(Ankle);
                Bone = Pose.GetParentBoneIndex(Bone);
            }
            if (Support!=Side) Anchor = BodyFrame.TransformPosition(Ankle);
            Support = Side;
            Goal = BodyFrame.InverseTransformPosition(Anchor)-Ankle;
            Goal.Z = 0;
            Goal = Goal.GetClampedToMaxSize(10.);
            // QY_01 resting ankle height. Opposite stride blends can dip.
            Goal.Z = FMath::Clamp(8.8-Ankle.Z,0.,5.);
        }
        else Support = -1;
        Follow += (Goal-Follow).GetClampedToMaxSize(SinceLast*(Support<0 ? 80. : 135.));
        // Ease the last 2 cm of tracking into the support leg only. Let go
        // before toe-off. The existing pelvis travel and rate caps stay fixed.
        if (Turn && Support>=0)
        {
            const double Ease = FMath::SmoothStep(0.,2.,FMath::Min(Age,6.-Age));
            FVector Residual = Goal-Follow;
            Residual.Z = 0;
            FitAnkle(Pose,Side,Residual.GetClampedToMaxSize(2.)*Ease);
        }
        return Follow;
    }


    static FTransform LocalToComponent(const FCompactPose& Pose,FCompactPoseBoneIndex Bone)
    {
        FTransform Transform=FTransform::Identity;
        for (; Bone.GetInt()!=INDEX_NONE; Bone=Pose.GetParentBoneIndex(Bone)) Transform*=Pose[Bone];
        return Transform;
    }

    void BlendCircle(FPoseContext& Output)
    {
        if (Step.Blend<=0.) return;
        // Sample authored feet at the same normalized phase for both radii.
        // There is no legacy pelvis shift or additional orbit displacement.
        // During a moving pass-to-circle handoff preserve the swinging
        // leg's clearance longer. Do not layer another foot lock on Circle.
        const bool Transfer=StudyFeet && PassPhase>=0 && !Step.Rim && !FreshStep && Step.Clock<=.09 && StartAge>.12;
        float Sum=1.f-float(Step.Blend);
        for (int I=0; I<4; ++I)
        {
            const double W=Step.Blend*(I%2 ? Step.Left : 1.-Step.Left)*(I>=2 ? Step.Radius : 1.-Step.Radius);
            if (W<.0001 || !Circle[I].IsValid()) continue;
            FPoseContext Other(Output);
            FAnimationPoseData Data(Other);
            Circle[I]->GetAnimationPose(Data,FAnimExtractContext(Step.Phase*Circle[I]->GetPlayLength()));
            Sum+=float(W);
            for (const auto Index : Output.Pose.ForEachBoneIndex())
            {
                auto& A=Output.Pose[Index];
                const auto& B=Other.Pose[Index];
                double Factor=W/Sum;
                if (Transfer)
                {
                    for (auto P=Index; P.GetInt()!=INDEX_NONE; P=Output.Pose.GetParentBoneIndex(P))
                    {
                        const int Bone=Output.Pose.GetBoneContainer().MakeMeshPoseIndex(P).GetInt();
                        if (Bone!=ThighIndex[0] && Bone!=ThighIndex[1]) continue;
                        Factor=W*Step.Blend/(1.-Step.Blend*Step.Blend+(Sum-1.+Step.Blend)*Step.Blend);
                        break;
                    }
                }
                A.SetRotation(FQuat::Slerp(A.GetRotation(),B.GetRotation(),Factor));
                A.SetTranslation(FMath::Lerp(A.GetTranslation(),B.GetTranslation(),Factor));
            }
        }
    }

    void StrikeFeet(FCompactPose& Pose)
    {
        // Combat seconds freeze in hit-stop. The left foot reaches early,
        // the right one unloads as the one real capsule sweep takes place.
        // Only thigh, calf and ankle rotations change. No pelvis/root offset.
        if (FootTravel<=0. || ContactTime<-.11 || ContactTime>=.15) return;
        const bool Before=ContactTime<0.;
        for (int Side=0; Side<2; ++Side)
        {
            const double K=Before ? FMath::SmoothStep(-.11,-.015,ContactTime) :
                1.-FMath::SmoothStep(Side ? .065 : .0,Side ? .15 : .095,ContactTime);
            const double DX=(Side ? (Before ? .52 : -.48) : (Before ? .25 : -.67))*FootTravel*K;
            const double H=Side ? 3.6*FMath::Sin(UE_DOUBLE_PI*K) : (.18*FootTravel)*K;
            const double Scale=FMath::Min(1.,FootTravel/16.);
            // When a long strike leaves the desired step beyond leg reach,
            // limit the horizontal correction without stretching either bone.
            const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Side]));
            if (Foot.GetInt()==INDEX_NONE) continue;
            const auto Calf=Pose.GetParentBoneIndex(Foot);
            const auto Thigh=Pose.GetParentBoneIndex(Calf);
            const double Length=Pose[Foot].GetTranslation().Size()+Pose[Calf].GetTranslation().Size()-.08;
            FVector Leg=LocalToComponent(Pose,Foot).GetLocation()-LocalToComponent(Pose,Thigh).GetLocation();
            const double DZ=H*Scale;
            Leg.Z+=DZ;
            const double Limit=FMath::Sqrt(FMath::Max(0.,Length*Length-Leg.Y*Leg.Y-Leg.Z*Leg.Z));
            FitAnkle(Pose,Side,FVector(FMath::Clamp(Leg.X+DX,-Limit,Limit)-Leg.X,0.,DZ));
        }
    }

    // First step only. The previous rendered ankle is the reference;
    // after release the authored circular stride owns both feet again.
    void FirstStance(FPoseContext& Output, bool Entering)
    {
        auto& Pose=Output.Pose;
        if (Entering || !Step.Active || !HasLastFeet)
        {
            FreshStep=Entering && HasLastFeet && Step.Active && !Step.Rim && Step.Speed>0;
            AtRim=false;
            Leader=Step.Left>.5 ? 1 : 0;
            if (FreshStep)
                for (int I=0; I<2; ++I) Launch[I]=FootWorld[I];
        }
        if (Step.Rim && !PreviousRim && HasLastFeet && Step.Left<.1 &&
            FootWorld[1].GetLocation().Z<11. && FootWorld[0].GetLocation().Z>13.)
        {
            AtRim=true;
            for (int I=0; I<2; ++I) Launch[I]=FootWorld[I];
            Touch=FTransform(BodyFrame.GetRotation()*ReferenceFoot[0],
                BodyFrame.TransformPosition(FVector(-3.4,30.4+.18*Step.Speed,8.8)));
        }
        PreviousRim=Step.Rim;
        if (Step.Rim || !PlantValid || FMath::Abs(Step.Left-Leader)>.02 || Step.Progress>.58) FreshStep=false;
        if (!Step.Rim || Step.Left>.05 || Step.Clock>.70) AtRim=false;
        if (!FreshStep && !AtRim) return;
        for (int I=0; I<2; ++I)
        {
            const auto Bone=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
            if (Bone.GetInt()==INDEX_NONE) continue;
            const auto Original=LocalToComponent(Pose,Bone)*BodyFrame;
            auto Target=Original;
            auto MoveTo=[&](const FTransform& A,const FTransform& B,double U,double Lift,double Power=1.)
            {
                U=FMath::Clamp(U,0.,1.);
                Target.Blend(A,B,FMath::SmoothStep(0.,1.,1.-FMath::Pow(1.-U,Power)));
                Target.AddToTranslation(FVector(0,0,Lift*FMath::Square(FMath::Sin(UE_DOUBLE_PI*U))));
            };
            if (AtRim)
            {
                if (Step.Clock<=.18 || Step.Clock-SinceLast<=.18)
                    FollowUp=FTransform(BodyFrame.GetRotation()*ReferenceFoot[1],
                        BodyFrame.TransformPosition(FVector(9.8,.24*Step.Speed-17.6,8.8)));
                if (I==0) MoveTo(Launch[I],Touch,Step.Clock/.18,0);
                else MoveTo(Launch[I],FollowUp,(Step.Clock-.18)/.24,4.9);
                const auto PlantedPose=Target;
                MoveTo(PlantedPose,Original,(Step.Clock-.52)/.18,0.);
            }
            else if (I!=Leader)
                MoveTo(Launch[I],Original,(Step.Progress-1./6)/.41,4.5,1.85);
            else if (Step.Progress<1./3)
            {
                auto Dest=Original;
                for (int K=0; K<2; ++K)
                {
                    auto* Clip=Circle[2*K+I].Get();
                    if (!Clip) return;
                    FPoseContext Sample(Output);
                    FAnimationPoseData Data(Sample);
                    Clip->GetAnimationPose(Data,FAnimExtractContext((I ? .5 : 0.)*Clip->GetPlayLength()));
                    const auto Goal=LocalToComponent(Sample.Pose,Bone)*PlantFrame;
                    if (!K) Dest=Goal;
                    else Dest.BlendWith(Goal,Step.Radius);
                }
                MoveTo(Launch[I],Dest,Step.Progress*3.,6.1);
            }
            else continue;
            const auto Goal=Target.GetRelativeTransform(BodyFrame);
            FitAnkle(Pose,I,Goal.GetLocation()-LocalToComponent(Pose,Bone).GetLocation());
            const auto Parent=LocalToComponent(Pose,Pose.GetParentBoneIndex(Bone));
            Pose[Bone].SetRotation((Parent.GetRotation().Inverse()*Goal.GetRotation()).GetNormalized());
        }
    }

    // ANIM-03 BRIDGE. Only one support solver owns a foot at a time.
    // Cache component-space release poses. Only the landing support is world-space.
    bool Landing=false, Releasing=false;
    int Brace=-1;
    FVector TravelDirection=FVector::ZeroVector;
    FTransform FootStart[2], Destination[2];

    void PrepareBridge(FCompactPose& Pose, bool Entering)
    {
        if (Entering || StartAge>=.20 || !StudyFeet || Step.Active) Brace=-1;
        if ((!Landing && !Releasing) || StartAge>=.20 || Step.Active || !StudyFeet ||
            (!Entering && Brace<0)) return;
        for (int I=0; I<2; ++I)
        {
            const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
            if (Foot.GetInt()==INDEX_NONE) { Brace=-1; return; }
            Destination[I]=LocalToComponent(Pose,Foot);
        }
    }

    void BridgeFeet(FCompactPose& Pose, bool Entering)
    {
        if (Entering && StudyFeet && !Step.Active && (Landing || Releasing))
        {
            if (StartAge>=.20) return;
            double Best=-DBL_MAX;
            for (int I=0; I<2; ++I)
            {
                const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
                if (Foot.GetInt()==INDEX_NONE) { Brace=-1; return; }
                FootStart[I]=LocalToComponent(Pose,Foot);
                const FVector P=FootStart[I].GetLocation();
                if (Landing && P.Z>12.) continue;
                const double Rank=Landing ? (BodyFrame.TransformVector(P)|TravelDirection) : -P.Z;
                if (Rank>Best) { Best=Rank; Brace=I; }
            }
            if (Landing && Brace>=0) FootStart[Brace]*=BodyFrame;
        }
        if (Brace<0) return;
        for (int I=0; I<2; ++I)
        {
            const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
            FTransform Start=FootStart[I], Goal;
            const double T=StartAge;
            double Weight=0, Lift=0;
            if (Landing)
            {
                if (I==Brace)
                {
                    Start=Start.GetRelativeTransform(BodyFrame);
                    Weight=FMath::SmoothStep(.05,.155,T);
                    Lift=5.5*FMath::Square(FMath::Sin(PI*FMath::Clamp((T-.05)/.15,0.,1.)));
                }
                else Weight=FMath::Min(1.,T/.105);
            }
            else
            {
                if (I==Brace)
                {
                    const double Roll=FMath::SmoothStep(0.,.045,T);
                    FVector Point=Start.GetLocation();
                    Point.Z=FMath::Lerp(Point.Z,8.8,Roll);
                    Start.SetLocation(Point);
                    const auto Up=(Start.GetRotation()*ReferenceFoot[I].Inverse()).GetAxisZ();
                    const auto Flat=FQuat::FindBetweenNormals(Up,FVector::UpVector)*Start.GetRotation();
                    Start.SetRotation(FQuat::Slerp(Start.GetRotation(),Flat,Roll));
                }
                const double U=FMath::Clamp((T-(I==Brace ? .1 : 0.))/.1,0.,1.);
                Weight=FMath::SmoothStep(0.,1.,U);
                Lift=4.4*FMath::Square(FMath::Sin(PI*U));
            }
            Goal.Blend(Start,Destination[I],float(Weight));
            Goal.AddToTranslation(FVector(0,0,Lift));
            const auto Actual=LocalToComponent(Pose,Foot);
            const auto Calf=Pose.GetParentBoneIndex(Foot);
            const auto Thigh=Pose.GetParentBoneIndex(Calf);
            const double Reach=Pose[Foot].GetTranslation().Size()+Pose[Calf].GetTranslation().Size();
            if (FVector::Dist(Goal.GetLocation(),LocalToComponent(Pose,Thigh).GetLocation())>=Reach)
            {
                // Release an unreachable support instead of stretching a knee.
                if (I==Brace) { Brace=-1; return; }
                continue;
            }
            FitAnkle(Pose,I,Goal.GetLocation()-Actual.GetLocation());
            Pose[Foot].SetRotation((LocalToComponent(Pose,Calf).GetRotation().Inverse()*Goal.GetRotation()).GetNormalized());
        }
    }

    // The first free lateral step replaces, never stacks
    // with, CarrySupport. Retain the measured stride including tick one.
    int LateralStart=0;
    double SideAge=0;
    FTransform Home[2], Touchdown[2], PrevBody=FTransform::Identity;
    bool SideStep(FPoseContext& Output,bool Entering)
    {
        if (!LateralStart || !StudyFeet || Step.Active || !HasLastFeet || PassPhase<0) return false;
        auto& Pose=Output.Pose;
        if (Entering)
        {
            const auto* Clip=Assets[LateralStart>0 ? 2 : 1].Get();
            if (!Clip) { LateralStart=0; return false; }
            FPoseContext Half(Output);
            FAnimationPoseData HalfData(Half);
            Clip->GetAnimationPose(HalfData,FAnimExtractContext(.5*Clip->GetPlayLength()));
            for (int I=0; I<2; ++I)
            {
                const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
                if (Foot.GetInt()==INDEX_NONE) { LateralStart=0; return false; }
                Home[I]=FootWorld[I].GetRelativeTransform(PrevBody);
                Touchdown[I]=LocalToComponent(Half.Pose,Foot);
            }
        }
        for (int I=0; I<2; ++I)
        {
            const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
            if (Foot.GetInt()==INDEX_NONE) { LateralStart=0; return false; }
            const int S=LateralStart;
            const double Hold=I==(S>0 ? 0 : 1) ? (S>0 ? .05 : 1./30.) : 0.;
            const double Span=.20-Hold;
            const double U=FMath::Clamp((SideAge-Hold)/Span,0.,1.);
            const double Wave=FMath::Square(FMath::Sin(PI*U));
            FTransform Goal;
            Goal.Blend(Home[I],Touchdown[I],float(FMath::SmoothStep(0.,1.,U)));
            FVector V=Goal.GetLocation();
            const double Y0=Home[I].GetLocation().Y-S*600.*FMath::Min(SideAge,Hold);
            const double Y1=Touchdown[I].GetLocation().Y;
            V.Y=FMath::Lerp(Y0,Y1,FMath::SmoothStep(0.,1.,U))-S*600.*Span*U*FMath::Square(1.-U);
            if (I==1) V.Y+=S*600.*Span*U*U*(1.-U);
            if (S>0)
            {
                // Feet are indexed right, left. Keep the insteps apart
                // during the swing and ease back before the phase handoff.
                const double Arc=FMath::Clamp((SideAge-(I==0 ? .05 : 1./30.))/(I==0 ? .10 : .12),0.,1.);
                V.Y+=(I==0 ? 16.4 : -16.4)*Wave+(I==0 ? 6. : -5.)*FMath::Square(FMath::Sin(PI*Arc));
            }
            else if (I==1)
            {
                constexpr double Ramp=.19;
                const double F=(U<Ramp ? U*U/(2*Ramp) : U>1.-Ramp ?
                    1.-Ramp-FMath::Square(1.-U)/(2*Ramp) : U-.5*Ramp)/(1.-Ramp);
                // A travels along local -Y. Evaluate in world travel
                // first, then subtract the capsule's signed displacement.
                const double TravelY=S*600.*Span;
                V.Y=Y0+(Y1-Y0+TravelY)*F-TravelY*U;
            }
            V.Z+=(I==0 ? 8.7 : S>0 ? 4.3 : 4.4)*Wave;
            const auto Calf=Pose.GetParentBoneIndex(Foot);
            const auto Thigh=Pose.GetParentBoneIndex(Calf);
            if (FVector::Dist(V,LocalToComponent(Pose,Thigh).GetLocation())>=
                Pose[Foot].GetTranslation().Size()+Pose[Calf].GetTranslation().Size()) continue;
            FitAnkle(Pose,I,V-LocalToComponent(Pose,Foot).GetLocation());
            Pose[Foot].SetRotation((LocalToComponent(Pose,Calf).GetRotation().Inverse()*Goal.GetRotation()).GetNormalized());
        }
        return true;
    }

    int PassSupport=-1;
    FTransform RestingFoot;
    double CircleRelease=0., SupportDt=0.;
    void CarrySupport(FCompactPose& Pose,bool Entering)
    {
        // Release the outgoing diagonal stance once. The normal circle
        // support takes over on its own phase, without a second anchor.
        if (StudyFeet && Step.Active && !Step.Rim && !FreshStep && HasLastFeet &&
            !Entering && PassSupport>=0 && (CircleRelease>0. || FootWorld[PassSupport].GetLocation().Z<=10.))
        {
            const int Leg=PassSupport;
            const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Leg]));
            CircleRelease+=SupportDt;
            if (Foot.GetInt()!=INDEX_NONE && CircleRelease<.05-1.e-6)
            {
                const auto Actual=LocalToComponent(Pose,Foot);
                const FVector Delta=BodyFrame.InverseTransformPosition(RestingFoot.GetLocation())-Actual.GetLocation();
                const double T=FMath::SmoothStep(0.,.043,CircleRelease);
                FitAnkle(Pose,Leg,FVector(Delta.X,Delta.Y,0)*(1.-T));
                return;
            }
        }
        CircleRelease=0.;
        if (!StudyFeet || PassPhase<0 || Step.Active || !HasLastFeet)
        {
            PassSupport=-1;
            return;
        }
        const int Leg=PassPhase<.5 ? 0 : 1;
        const double U=PassPhase-.5*Leg;
        const bool Start=StartAge<.1 && Weights[1]+Weights[2]>.98;
        const bool Diagonal=Weights[1]+Weights[2]>.10 && Weights[0]+Weights[3]>.10;
        if (U>.30 || (!Start && !Diagonal)) { PassSupport=-1; return; }
        const auto Bone=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Leg]));
        if (Bone.GetInt()==INDEX_NONE) return;
        const auto Actual=LocalToComponent(Pose,Bone);
        if (Entering || PassSupport!=Leg)
        {
            if (Actual.GetLocation().Z>10.) { PassSupport=-1; return; }
            PassSupport=Leg;
            RestingFoot=Entering ? FootWorld[Leg] : Actual*BodyFrame;
        }
        const auto Goal=RestingFoot.GetRelativeTransform(BodyFrame);
        const auto Slip=Goal.GetLocation()-Actual.GetLocation();
        const double Weight=(1.-FMath::SmoothStep(.20,.30,U))*(1.-FMath::SmoothStep(17.,34.,Slip.Size2D()));
        // Release as reach runs out. Never stretch for a missed stance.
        const double Lift=Start ? 3.5*FMath::SmoothStep(12.,36.,Slip.Size2D()) : 0.;
        FitAnkle(Pose,Leg,Slip*Weight+FVector(0,0,Lift));
    }

    void GroundStop(FCompactPose& Pose)
    {
        for (int Side=0; Side<2; ++Side)
        {
            if (Balls[Side]==INDEX_NONE || FootIndex[Side]==INDEX_NONE) continue;
            const auto Toe=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(Balls[Side]));
            const auto Foot=Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[Side]));
            if (Toe.GetInt()==INDEX_NONE || Foot.GetInt()==INDEX_NONE) continue;
            const FTransform End=LocalToComponent(Pose,Foot);
            const FQuat Delta=End.GetRotation()*ReferenceFoot[Side].Inverse();
            const double F=Delta.GetAxisX().Z;
            const double Floor=8.8*Delta.GetAxisZ().Z+5.7*FMath::Abs(Delta.GetAxisY().Z)+FMath::Max(-16.*F,7.*F);
            const double Rise=FMath::Max(3.4-LocalToComponent(Pose,Toe).GetLocation().Z,
                (StopSole ? Floor : 8.8)-End.GetLocation().Z);
            if (Rise>0.) FitAnkle(Pose,Side,FVector(0.,0.,Rise));
        }
    }

    virtual bool Evaluate(FPoseContext& Output) override
    {
        float Total = 0;
        for (int I=0; I<4; ++I)
        {
            if (Weights[I]<.001f) continue;
            const auto* Clip = Assets[I].Get();
            if (!Clip) continue;
            const double U=PassPhase>=0 && (I==1 || I==2) ? PassPhase : Phase;
            const FAnimExtractContext Context(U*Clip->GetPlayLength());
            if (Total==0)
            {
                FAnimationPoseData Data(Output);
                Clip->GetAnimationPose(Data,Context);
            }
            else
            {
                FPoseContext Other(Output);
                FAnimationPoseData Data(Other);
                Clip->GetAnimationPose(Data,Context);
                const float Fraction = Weights[I]/(Total+Weights[I]);
                for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
                {
                    FTransform& Bone = Output.Pose[Index];
                    Bone.SetRotation(FQuat::Slerp(Bone.GetRotation(),Other.Pose[Index].GetRotation(),Fraction));
                    Bone.SetTranslation(FMath::Lerp(Bone.GetTranslation(),Other.Pose[Index].GetTranslation(),Fraction));
                }
            }
            Total += Weights[I];
        }
        if (Total==0) { Output.ResetToRefPose(); return true; }
        if (CloseA.IsValid() && CloseB.IsValid() && SpineIndex!=INDEX_NONE)
        {
            const auto Spine = Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(SpineIndex));
            if (Spine.GetInt()!=INDEX_NONE)
            {
                FPoseContext A(Output), B(Output);
                FAnimationPoseData DataA(A), DataB(B);
                CloseA->GetAnimationPose(DataA,FAnimExtractContext(Phase*CloseA->GetPlayLength()));
                CloseB->GetAnimationPose(DataB,FAnimExtractContext(Phase*CloseB->GetPlayLength()));
                for (const auto Index : Output.Pose.ForEachBoneIndex())
                {
                    auto Parent = Index;
                    while (Parent.GetInt()>0 && Parent!=Spine) Parent = Output.Pose.GetParentBoneIndex(Parent);
                    if (Parent==Spine)
                        Output.Pose[Index].SetRotation(FQuat::Slerp(A.Pose[Index].GetRotation(),B.Pose[Index].GetRotation(),ShortWeight));
                }
            }
        }

        BlendCircle(Output);
        if (RestClip.IsValid() && RestWeight>0)
        {
            FPoseContext Rest(Output);
            FAnimationPoseData RestData(Rest);
            RestClip->GetAnimationPose(RestData,FAnimExtractContext(0.));
            for (const auto Index : Output.Pose.ForEachBoneIndex())
                Output.Pose[Index].BlendWith(Rest.Pose[Index],float(RestWeight));
        }
        if (Stabilize && Turn && Weights[1]>.001 && Weights[2]>.001 && Weights[0]+Weights[3]<.001)
        {
            FitAnkle(Output.Pose,0);
            FitAnkle(Output.Pose,1);
        }
        const FVector Shift = StabilizeStep(Output.Pose);
        SupportDt=SinceLast;
        SinceLast = 0;
        if (PelvisIndex!=INDEX_NONE && !Shift.IsNearlyZero())
        {
            const auto Hip = Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(PelvisIndex));
            if (Hip.GetInt()!=INDEX_NONE)
            {
                const auto Root = Output.Pose.GetParentBoneIndex(Hip);
                if (Root.GetInt()==0) Output.Pose[Hip].AddToTranslation(Output.Pose[Root].InverseTransformVector(Shift));
            }
        }
        const int32 Num = Output.Pose.GetNumBones();
        const bool Entering=Switch;
        PrepareBridge(Output.Pose,Entering);
        if (Switch) { From = Last; Switch = false; }
        Last.SetNumUninitialized(Num);
        if ((Alpha<1 || LegAlpha<1) && From.Num()==Num)
        {
            for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
            {
                FTransform& Local = Output.Pose[Index];
                FTransform Blended;
                float Amount=Alpha;
                if (LegAlpha<Alpha)
                    for (auto Parent=Index; Parent.GetInt()!=INDEX_NONE; Parent=Output.Pose.GetParentBoneIndex(Parent))
                    {
                        const auto MeshBone=Output.Pose.GetBoneContainer().MakeMeshPoseIndex(Parent);
                        if (MeshBone.GetInt()==ThighIndex[0] || MeshBone.GetInt()==ThighIndex[1])
                        {
                            Amount=LegAlpha;
                            break;
                        }
                    }
                Blended.Blend(From[Index.GetInt()],Local,Amount);
                Local = Blended;
            }
        }
        StrikeFeet(Output.Pose);
        if (StudyFeet) FirstStance(Output,Entering);
        BridgeFeet(Output.Pose,Entering);
        if (Brace<0 && !SideStep(Output,Entering)) CarrySupport(Output.Pose,Entering);
        else { PassSupport=-1; CircleRelease=0.; }
        if (Stopping) GroundStop(Output.Pose);
        if (CircleRelease>0. && PassSupport>=0)
        {
            // GroundStop already established the sole clearance. Lift the
            // departing foot from that surface, not from the raw ankle.
            const double Lift=1.45*FMath::Square(FMath::Sin(PI*CircleRelease/.05));
            FitAnkle(Output.Pose,PassSupport,FVector(0,0,Lift));
        }
        ShortLanding(Output);
        // Correct after the crossfade and keep that pose for interrupted starts.
        if (Starting && Step.Blend<=0. && PassPhase<0 && StartAge<.29 && From.Num()==Num)
        {
            FitAnkle(Output.Pose,0,FVector::ZeroVector,true);
            FitAnkle(Output.Pose,1,FVector::ZeroVector,true);
        }
        for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
            Last[Index.GetInt()] = Output.Pose[Index];
        HasLastFeet=StudyFeet;
        for (int I=0; I<2 && HasLastFeet; ++I)
        {
            const auto Bone=Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(FootIndex[I]));
            if (Bone.GetInt()==INDEX_NONE) HasLastFeet=false;
            else FootWorld[I]=LocalToComponent(Output.Pose,Bone)*BodyFrame;
        }
        // Last stores the base only. A landing must not re-blend the attack
        // from an already composited pose or move pelvis and legs.
        if (UpperWeight>0 && SpineIndex!=INDEX_NONE && OverlayClip.IsValid())
        {
            const auto Spine = Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(SpineIndex));
            if (Spine.GetInt()==INDEX_NONE) return true;
            FPoseContext Other(Output);
            FAnimationPoseData Data(Other);
            OverlayClip->GetAnimationPose(Data,FAnimExtractContext(UpperPhase*OverlayClip->GetPlayLength()));
            for (const auto Index : Output.Pose.ForEachBoneIndex())
            {
                auto Parent = Index;
                while (Parent.GetInt()>0 && Parent!=Spine) Parent = Output.Pose.GetParentBoneIndex(Parent);
                if (Parent!=Spine) continue;
                FTransform Blended;
                Blended.Blend(Output.Pose[Index],Other.Pose[Index],UpperWeight);
                Output.Pose[Index] = Blended;
            }
        }
        return true;
    }
};
}

FAnimInstanceProxy* UTrainingPose::CreateAnimInstanceProxy()
{
    return new Doupo::Training::FPoseSampler(this);
}

void UTrainingPose::NativeInitializeAnimation()
{
    Super::NativeInitializeAnimation();
    if (auto* Mesh = GetSkelMeshComponent()->GetSkeletalMeshAsset())
    {
        Pelvis = GetSkelMeshComponent()->GetBoneIndex(TEXT("pelvis"));
        auto& Proxy = GetProxyOnGameThread<Doupo::Training::FPoseSampler>();
        Proxy.SpineIndex = GetSkelMeshComponent()->GetBoneIndex(TEXT("spine_01"));
        Proxy.FootIndex[0] = GetSkelMeshComponent()->GetBoneIndex(TEXT("foot_r"));
        Proxy.ThighIndex[0]=GetSkelMeshComponent()->GetBoneIndex(TEXT("thigh_r"));
        Proxy.ThighIndex[1]=GetSkelMeshComponent()->GetBoneIndex(TEXT("thigh_l"));
        Proxy.Balls[0]=GetSkelMeshComponent()->GetBoneIndex(TEXT("ball_r"));
        Proxy.Balls[1]=GetSkelMeshComponent()->GetBoneIndex(TEXT("ball_l"));
        Proxy.FootIndex[1] = GetSkelMeshComponent()->GetBoneIndex(TEXT("foot_l"));
        const auto& Rig=Mesh->GetRefSkeleton();
        for (int Side=0; Side<2; ++Side)
        {
            FTransform Rest=FTransform::Identity;
            for (int I=Proxy.FootIndex[Side]; I!=INDEX_NONE; I=Rig.GetParentIndex(I)) Rest*=Rig.GetRefBonePose()[I];
            Proxy.ReferenceFoot[Side]=Rest.GetRotation();
        }
        Compensate = FParse::Param(FCommandLine::Get(),TEXT("M1TrialFootIK"));
        HasLeft = Mesh->FindMorphTarget(TEXT("Fist_L"))!=nullptr;
        HasRight = Mesh->FindMorphTarget(TEXT("Fist_R"))!=nullptr;
        HasBlink = Mesh->FindMorphTarget(TEXT("Blink"))!=nullptr;
        HasLook = true;
        for (const FName Key : Doupo::Training::FLookWeights::Names)
            HasLook &= Mesh->FindMorphTarget(Key)!=nullptr;
        UE_LOG(LogTemp,Display,TEXT("M1Look signed=%d"),HasLook);
        UE_LOG(LogTemp,Display,TEXT("M1Morph left=%d right=%d blink=%d"),HasLeft,HasRight,HasBlink);
    }
}

void UTrainingPose::Sample(UAnimSequence* Sequence, Doupo::Training::EMove Move,
    const Doupo::Training::FLoop& Loop, bool Reset, TConstArrayView<TObjectPtr<UAnimSequence>> Variants,
    double BasePhase, UAnimSequence* Overlay,
    TConstArrayView<TObjectPtr<UAnimSequence>> Edges, UAnimSequence* Rest, UAnimSequence* ShortA, UAnimSequence* ShortB)
{
    using namespace Doupo::Training;
    auto& Proxy = GetProxyOnGameThread<FPoseSampler>();
    const bool Back = Move==EMove::Dodge && Loop.DodgeDir==EDodgeDir::Back;
    const bool Settle = BasePhase>=0 && Loop.SettleAt>=0 && !Loop.Airborne;
    bool Complete = Edges.Num()==8 && Variants[0] && Variants[1] && Variants[2];
    for (const auto& Edge : Edges) Complete &= Edge!=nullptr;
    const bool FootStudy=Pass[0].IsValid() && (!FParse::Param(FCommandLine::Get(),TEXT("M1FitA")) ||
        FParse::Param(FCommandLine::Get(),TEXT("M1Rim")));
    const FVector TravelDelta=Loop.P-Proxy.BodyFrame.GetLocation();
    const bool PrevIdle=Proxy.WasIdle;
    const bool SideRelease=FootStudy && !Step.Active && !Proxy.Step.Active && TravelDelta.Size2D()<.01 && GroundRun && Move==EMove::Idle && Proxy.PassPhase>=0 && Proxy.Weights[1]+Proxy.Weights[2]>.65;
    if (Previous.Get()!=Sequence || (!Overlay && LastId!=Loop.Id) || Reset)
    {
        SwitchTime = Reset ? 0. : Move<=EMove::Run ? Loop.Clock : Loop.Started;
        PullBlend = !Reset && LastBack && Move==EMove::Pull;
        if (Settle) SwitchTime = Loop.SettleAt;
        RunningJump=!Reset && GroundRun && Loop.Airborne && BasePhase>=0;
        StopAt = !SideRelease && !Reset && GroundRun && !Step.Returning && Move==EMove::Idle && BasePhase<0 && !Overlay ? Loop.Clock : -1;
        GroundRun = !Reset && Complete && Move==EMove::Run && !Loop.Airborne && !Overlay;
        Proxy.Landing=FootStudy && GroundRun && !Step.Active && !Reset && Loop.LandedAt>=0 &&
            Loop.Clock-Loop.LandedAt<=.05 && TravelDelta.Size2D()>.01;
        Proxy.Releasing=SideRelease && !Reset && !Overlay && BasePhase<0;
        Proxy.TravelDirection=TravelDelta.GetSafeNormal2D();
        RunOffset = GroundRun ? Travel.FirstStep : 0.;
        LastId = Loop.Id;
        Previous = Sequence;
        Proxy.Assets[0] = Sequence;
        Proxy.Starting = !Reset && Proxy.WasIdle && Move==EMove::Run && Compensate && Variants[0] && Variants[1] && Variants[2];
        Proxy.Planted = false;
        Proxy.WasIdle = Move==EMove::Idle;
        Proxy.Switch = true;
        Incoming = Reset ? FVector::ZeroVector : Weights;
    }
    LastBack = Back || Settle;
    if (Reset) { Proxy.From.Reset(); Proxy.Last.Reset(); }
    const double Elapsed = Loop.Clock-SwitchTime;
    Proxy.StartAge = Elapsed;
    const bool Stopping = StopAt>=0 && Loop.Clock-StopAt<.2 && Complete;
    if ((Proxy.Landing && (TravelDelta.GetSafeNormal2D()|Proxy.TravelDirection)<.5) ||
        (Proxy.Releasing && TravelDelta.Size2D()>.01) || Step.Active)
    {
        Proxy.Landing=Proxy.Releasing=false;
        Proxy.Brace=-1;
    }
    Proxy.StudyFeet=FootStudy && (GroundRun || (Move==EMove::Idle && !Loop.Airborne && BasePhase<0));
    if (Reset || !Proxy.StudyFeet) Proxy.HasLastFeet=Proxy.FreshStep=Proxy.AtRim=Proxy.PreviousRim=false;
    Proxy.PlantValid=false;
    if (FootStudy && Step.Active && !Step.Rim && Loop.Distance()<=108.01 && Step.Progress<.58)
    {
        const double Angle=FMath::Max(0.,1./3-Step.Progress)*(.50-.1*Step.Radius)*Loop.OrbitLimit*(Step.Left>.5 ? 1 : -1);
        const FVector End=Loop.T+(Loop.P-Loop.T).RotateAngleAxis(Angle,FVector::UpVector);
        const double Margin=Loop.Distance()*(1.-FMath::Cos(FMath::DegreesToRadians(Angle*.5)));
        Proxy.PlantValid=End.Size2D()+Margin<=600.-Loop.Rules.Radius &&
            SweepRocks(Loop.P,End-Loop.P,Loop.Rules.Radius+Margin)>=1.;
        Proxy.PlantFrame=FTransform((Loop.T-End).Rotation(),End);
    }
    Proxy.StopSole=Stopping || (GroundRun && Travel.Passing);
    Proxy.Stopping=Stopping || GroundRun || (Move==EMove::Idle && BasePhase<0 && !Overlay && !Loop.Airborne);
    Proxy.FootTravel=Loop.MotionC3 && !Loop.AirAttack && !Loop.Airborne &&
        (Loop.PunchIndex() || Loop.Move==EMove::Burst) ? Loop.FootTravel : 0.;
    Proxy.ContactTime=Proxy.FootTravel>0. ? Loop.Clock-Loop.Started-Loop.Spec().Windup : 0.;
    Proxy.Step=Step;
    for (int I=0; I<4; ++I) Proxy.Circle[I]=Steps[I];
    const bool Passing=GroundRun && Travel.Passing && Pass[0].IsValid() && Pass[1].IsValid();
    const double StartFade=Pass[0].IsValid() && (Step.Active || Passing) ? .10 : .033;
    const double Duration = PullBlend ? .105 : GroundRun ? StartFade : Stopping ? .075 :
        BasePhase>=0 || Move==EMove::Dodge ? .28/17 : Move<=EMove::Run ? .13 : .085;
    const bool FirstCircle=FootStudy && GroundRun && Step.Active && !Step.Rim && Step.Clock<=.12 && Elapsed<.12;
    const double Alpha = Reset ? 1 : FirstCircle ? FMath::SmoothStep(0.,.108,Step.Clock) : FMath::SmoothStep(0.,Duration,Elapsed);
    const double Age = SourceTime(Move,Loop,Move==EMove::Run ? Travel.RunTime : Elapsed);
    Proxy.ShortStop=Loop.MotionC3 && Back ? Loop.AnticipateStop : -1.;
    Proxy.BackAge=Age;
    if (FirstCircle) Proxy.Step.Blend=1.;
    Proxy.Alpha = Proxy.Releasing ? float(FMath::SmoothStep(.058,.2,Elapsed)) : float(Alpha);
    const bool RunningLand=FootStudy && GroundRun && Loop.LandedAt>=0 && Loop.Clock-Loop.LandedAt<.12;
    Proxy.LegAlpha=RunningLand ? float(FMath::Clamp((Loop.Clock-Loop.LandedAt)/.090,0.,1.)) : RunningJump ? float(FMath::Clamp(Elapsed/.09,0.,1.)) : Proxy.Alpha;
    Proxy.Phase = BasePhase>=0 ? BasePhase : FMath::Clamp(Age/Lengths[int(Move)],0.,1.);
    Proxy.OverlayClip = Overlay;
    const double UpperAge = Overlay ? SourceTime(Loop.Move,Loop,0) : 0.;
    const double End = Lengths[int(Loop.Move)];
    Proxy.UpperPhase = FMath::Clamp(UpperAge/End,0.,1.);
    Proxy.UpperWeight = float(FMath::SmoothStep(0.,.055,UpperAge)*(1.-FMath::SmoothStep(End-.1,End,UpperAge)));
    Proxy.CloseA = ShortA;
    Proxy.CloseB = ShortB;
    Proxy.ShortWeight = Loop.PunchFit.Weight;
    Proxy.RestClip = Rest;
    Proxy.RestWeight = Step.Rim ? .42*Step.Blend : Settle ? FMath::SmoothStep(.5,1.,BasePhase) : 0.;
    Proxy.Assets[0] = Sequence;
    if (!Stopping)
    {
        Proxy.Weights[0] = 1;
        for (int I=1; I<4; ++I)
        {
            Proxy.Assets[I] = Variants[I-1].Get();
            Proxy.Weights[I] = Move==EMove::Run && Variants[I-1] ? float(Travel.Weight[I]) : 0.f;
            Proxy.Weights[0] -= Proxy.Weights[I];
        }
    }
    const double RunAge = Travel.RunTime+RunOffset;
    Proxy.PassPhase=-1;
    if (Passing && Step.Blend<1.)
    {
        Proxy.Assets[1]=Pass[0];
        Proxy.Assets[2]=Pass[1];
        Proxy.PassPhase=Travel.PassPhase;
        Proxy.Phase=FMath::Fmod(Travel.PassPhase+1.-1./24,1.);
    }
    else if (Stopping || (GroundRun && RunAge<.2))
    {
        for (int I=0; I<4; ++I) Proxy.Assets[I] = Edges[I+(Stopping ? 4 : 0)].Get();
        Proxy.Phase = (Stopping ? Loop.Clock-StopAt : RunAge)/.2;
    }
    else if (GroundRun) Proxy.Phase = FMath::Fmod(RunAge+.1,.6)/.6;
    Proxy.PelvisIndex = Pelvis;
    Proxy.Stabilize = !Passing && Step.Blend==0. && Move==EMove::Run && Loop.Camera.Locked && Compensate && Variants[0] && Variants[1] && Variants[2];
    Proxy.Turn = Travel.QuickTurn && Travel.SideTime<.25;
    Proxy.PrevBody=Proxy.BodyFrame;
    Proxy.BodyFrame = FTransform(Loop.Facing.Rotation(),Loop.P);
    const double SideDt=Loop.Clock-PreviousTime;
    const auto LocalDelta=Proxy.BodyFrame.InverseTransformVector(TravelDelta);
    const int Sign=LocalDelta.Y>0 ? 1 : -1;
    const bool Eligible=FootStudy && !Reset && Passing && !Step.Active && !Loop.Camera.Locked &&
        !Proxy.Landing && SideDt>0 && FMath::Abs(LocalDelta.X)<.001 &&
        FMath::Abs(FMath::Abs(LocalDelta.Y)-600.*SideDt)<.001 &&
        Proxy.BodyFrame.GetRotation().Equals(Proxy.PrevBody.GetRotation(),.0001);
    if (Proxy.Switch || !Eligible || Proxy.LateralStart!=Sign)
    {
        Proxy.LateralStart=Proxy.Switch && Proxy.HasLastFeet && PrevIdle && Eligible ? Sign : 0;
        Proxy.SideAge=0.;
    }
    if (Proxy.LateralStart && (Proxy.SideAge+=FMath::Abs(LocalDelta.Y)/600.)>=.2-1.e-6) Proxy.LateralStart=0;
    Proxy.SinceLast = FMath::Max(0.,Loop.Clock-PreviousTime);
    PreviousTime = Loop.Clock;
    static const bool Trace = FParse::Param(FCommandLine::Get(),TEXT("M1TravelTrace"));
    if (Trace && Passing)
        UE_LOG(LogTemp,Display,TEXT("M1PassPhase clock=%.5f phase=%.6f circle=%.3f"),Loop.Clock,Travel.PassPhase,Step.Blend);
    if (Trace && Step.Active)
        UE_LOG(LogTemp,Display,TEXT("M1Step clock=%.5f phase=%.6f left=%.4f radius=%.4f blend=%.4f rim=%d"),
            Loop.Clock,Step.Phase,Step.Left,Step.Radius,Step.Blend,Step.Rim);
    if (Trace && Move==EMove::Run)
        UE_LOG(LogTemp,Display,TEXT("M1Gait clock=%.4f phase=%.4f forward=%.4f left=%.4f right=%.4f back=%.4f"),
            Loop.Clock,Proxy.Phase,Proxy.Weights[0],Proxy.Weights[1],Proxy.Weights[2],Proxy.Weights[3]);
    Weights = Reset ? FVector::ZeroVector : FMath::Lerp(Incoming,HandWeights(Move,Age,Back),Alpha);
    if (Overlay) Weights = FMath::Lerp(Weights,HandWeights(Loop.Move,UpperAge),double(Proxy.UpperWeight));
    if (HasLeft) GetSkelMeshComponent()->SetMorphTarget(TEXT("Fist_L"),float(Weights.X));
    if (HasRight) GetSkelMeshComponent()->SetMorphTarget(TEXT("Fist_R"),float(Weights.Y));
    if (HasLook)
    {
        // Track the post inside the front hemisphere. Recenter independently
        // of blinking. The assumed sight line is provisional pending QY_01.
        const FVector To = Loop.T-Loop.P;
        FVector2D Goal = FVector2D::ZeroVector;
        if ((To | Loop.Facing)>0)
        {
            Goal.X = FMath::Clamp(-FMath::FindDeltaAngleDegrees(Loop.Facing.Rotation().Yaw,To.Rotation().Yaw),-15.,15.);
            Goal.Y = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(-45.-Loop.Height,To.Size2D())),-10.,10.);
        }
        Gaze = Reset ? FVector2D::ZeroVector : FMath::Lerp(Gaze,Goal,1.-FMath::Exp(-12.*Proxy.SinceLast));
        const FLookWeights Look(Gaze.X,Gaze.Y);
        for (int I=0; I<8; ++I) GetSkelMeshComponent()->SetMorphTarget(Look.Names[I],Look.Value[I]);
    }
    if (HasBlink) GetSkelMeshComponent()->SetMorphTarget(TEXT("Blink"),float(Weights.Z));
    if (Loop.Move==EMove::Pull && Loop.Stage==EStage::Travel && FParse::Param(FCommandLine::Get(),TEXT("M1Shots")))
        UE_LOG(LogTemp,Display,TEXT("M1Palm t=%.5f source=%.5f left=%.3f right=%.3f"),Loop.Clock,Age,Weights.X,Weights.Y);
}
