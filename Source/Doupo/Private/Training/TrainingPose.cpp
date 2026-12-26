#include "TrainingPose.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace Doupo::Training
{
// ANIM-02 hands.json. Time, left fist, right fist. Blink is independent.
static constexpr double Lengths[] = {3.6,.6,.28,.62,.62,.88,.733125,.9};
FVector HandWeights(EMove Move, double Age)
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
    const double Blink = Move==EMove::Idle ?
        FMath::SmoothStep(2.38,2.44,Age)*(1-FMath::SmoothStep(2.44,2.53,Age)) : 0;
    return {Result.Y,Result.Z,Blink};
}

double SourceTime(EMove Move, const FLoop& Loop, double SinceSwitch)
{
    if (Move==EMove::Idle || Move==EMove::Run) return FMath::Fmod(SinceSwitch,Lengths[int(Move)]);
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

// Blend from the actual last rendered local pose, including interrupted blends.
// No root extraction, timers, notifications or gameplay callbacks run here.
struct FPoseSampler : FAnimInstanceProxy
{
    explicit FPoseSampler(UAnimInstance* Owner) : FAnimInstanceProxy(Owner) {}
    TWeakObjectPtr<UAnimSequence> Asset;
    double Time = 0;
    float Alpha = 1;
    TArray<FTransform> Last, From;
    bool Switch = false;

    virtual bool Evaluate(FPoseContext& Output) override
    {
        const auto* Clip = Asset.Get();
        if (!Clip) { Output.ResetToRefPose(); return true; }
        FAnimationPoseData Data(Output);
        Clip->GetAnimationPose(Data,FAnimExtractContext(Time));
        const int32 Num = Output.Pose.GetNumBones();
        if (Switch) { From = Last; Switch = false; }
        Last.SetNumUninitialized(Num);
        for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
        {
            FTransform& Local = Output.Pose[Index];
            if (Alpha<1 && From.Num()==Num)
            {
                FTransform Blended;
                Blended.Blend(From[Index.GetInt()],Local,Alpha);
                Local = Blended;
            }
            Last[Index.GetInt()] = Local;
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
        HasLeft = Mesh->FindMorphTarget(TEXT("Fist_L"))!=nullptr;
        HasRight = Mesh->FindMorphTarget(TEXT("Fist_R"))!=nullptr;
        HasBlink = Mesh->FindMorphTarget(TEXT("Blink"))!=nullptr;
        UE_LOG(LogTemp,Display,TEXT("M1Morph left=%d right=%d blink=%d"),HasLeft,HasRight,HasBlink);
    }
}

void UTrainingPose::Sample(UAnimSequence* Sequence, Doupo::Training::EMove Move,
    const Doupo::Training::FLoop& Loop, bool Reset)
{
    using namespace Doupo::Training;
    auto& Proxy = GetProxyOnGameThread<FPoseSampler>();
    if (Previous.Get()!=Sequence || LastId!=Loop.Id || Reset)
    {
        SwitchTime = Reset ? 0. : Move<=EMove::Run ? Loop.Clock : Loop.Started;
        LastId = Loop.Id;
        Previous = Sequence;
        Proxy.Asset = Sequence;
        Proxy.Switch = true;
        Incoming = Reset ? FVector::ZeroVector : Weights;
    }
    if (Reset) { Proxy.From.Reset(); Proxy.Last.Reset(); }
    const double Elapsed = Loop.Clock-SwitchTime;
    const double Duration = Move<=EMove::Run ? .13 : Move==EMove::Dodge ? .055 : .085;
    const double Alpha = Reset ? 1 : FMath::SmoothStep(0.,Duration,Elapsed);
    const double Age = SourceTime(Move,Loop,Elapsed);
    Proxy.Alpha = float(Alpha);
    Proxy.Time = FMath::Clamp(Age/Lengths[int(Move)],0.,1.)*Sequence->GetPlayLength();
    Weights = Reset ? FVector::ZeroVector : FMath::Lerp(Incoming,HandWeights(Move,Age),Alpha);
    if (HasLeft) GetSkelMeshComponent()->SetMorphTarget(TEXT("Fist_L"),float(Weights.X));
    if (HasRight) GetSkelMeshComponent()->SetMorphTarget(TEXT("Fist_R"),float(Weights.Y));
    if (HasBlink) GetSkelMeshComponent()->SetMorphTarget(TEXT("Blink"),float(Weights.Z));
    if (Loop.Move==EMove::Pull && Loop.Stage==EStage::Travel && FParse::Param(FCommandLine::Get(),TEXT("M1Shots")))
        UE_LOG(LogTemp,Display,TEXT("M1Palm t=%.5f source=%.5f left=%.3f right=%.3f"),Loop.Clock,Age,Weights.X,Weights.Y);
}
