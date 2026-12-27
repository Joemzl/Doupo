#pragma once
#include "Animation/AnimInstance.h"
#include "Training/TrainingLoop.h"
#include "TrainingPose.generated.h"

namespace Doupo::Training
{
struct FLookWeights
{
    static const FName Names[8];
    float Value[8];
    FLookWeights(double YawDeg,double PitchDeg);
};

// Trial stepping follows the resolved polar angle, without moving the root.
struct FCircleStep
{
    double Phase=0., Blend=0., Radius=0., Left=0., Clock=0., Progress=0., Speed=0.;
    bool Rim=false, Active=false, Returning=false;
    void Advance(const FLoop& Loop,const FVector& Moved,double Dt,bool Running,bool Reset);
};

// Weights are ordered Run, RunLeft, RunRight and RunBack.
struct FTravelBlend
{
    double Weight[4] = {1,0,0,0};
    double Lead[4] = {1,0,0,0};
    double Quiet = 0, RunTime = 0, FirstStep = 0;
    double PassPhase = 0;
    bool Passing = false;
    bool Running = false;
    bool QuickTurn = false;
    int LastSide = 0;
    double SideTime = 0;

    EMove Update(const FLoop& Loop, const FVector& Displacement, double Dt, bool Reset, bool AllowPass=false);
};
}

UCLASS(Transient)
class UTrainingPose : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    Doupo::Training::FTravelBlend Travel;
    Doupo::Training::FCircleStep Step;
    TWeakObjectPtr<UAnimSequence> Steps[4];
    TWeakObjectPtr<UAnimSequence> Pass[2];
    bool Compensate = true;
    void Sample(UAnimSequence* Sequence, Doupo::Training::EMove Move, const Doupo::Training::FLoop& Loop,
        bool Reset, TConstArrayView<TObjectPtr<UAnimSequence>> Variants,
        double BasePhase = -1, UAnimSequence* Overlay = nullptr,
        TConstArrayView<TObjectPtr<UAnimSequence>> Edges = {}, UAnimSequence* Rest = nullptr,
        UAnimSequence* ShortA = nullptr, UAnimSequence* ShortB = nullptr);
private:
    TWeakObjectPtr<UAnimSequence> Previous;
    FVector Weights = FVector::ZeroVector, Incoming = FVector::ZeroVector;
    double SwitchTime = 0, PreviousTime = 0;
    int32 LastId = -1, Pelvis = INDEX_NONE;
    bool HasLook = false, LastBack = false, PullBlend = false, GroundRun = false;
    bool RunningJump=false;
    double StopAt = -1, RunOffset = 0;
    FVector2D Gaze = FVector2D::ZeroVector;
    bool HasLeft = false, HasRight = false, HasBlink = false;
    virtual void NativeInitializeAnimation() override;
};

namespace Doupo::Training
{
double SourceTime(EMove Move, const FLoop& Loop, double SinceSwitch);
FVector HandWeights(EMove Move, double Age, bool Back = false);
}
