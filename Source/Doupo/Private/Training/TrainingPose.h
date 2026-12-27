#pragma once
#include "Animation/AnimInstance.h"
#include "Training/TrainingLoop.h"
#include "TrainingPose.generated.h"

namespace Doupo::Training
{
// Direction slots are Run, RunLeft, RunRight and RunBack. Only the latter
// three are optional. The gameplay move stays Run across direction changes.
struct FLookWeights
{
    static const FName Names[8];
    float Value[8];
    FLookWeights(double YawDeg,double PitchDeg);
};

struct FTravelBlend
{
    double Weight[4] = {1,0,0,0};
    double Lead[4] = {1,0,0,0};
    double Quiet = 0, RunTime = 0;
    bool Running = false;
    bool QuickTurn = false;
    int LastSide = 0;
    double SideTime = 0;

    EMove Update(const FLoop& Loop, const FVector& Displacement, double Dt, bool Reset);
};
}

UCLASS(Transient)
class UTrainingPose : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    Doupo::Training::FTravelBlend Travel;
    bool Compensate = true;
    void Sample(UAnimSequence* Sequence, Doupo::Training::EMove Move, const Doupo::Training::FLoop& Loop,
        bool Reset, TConstArrayView<TObjectPtr<UAnimSequence>> Variants,
        double BasePhase = -1, UAnimSequence* Overlay = nullptr,
        TConstArrayView<TObjectPtr<UAnimSequence>> Edges = {}, UAnimSequence* Rest = nullptr);
private:
    TWeakObjectPtr<UAnimSequence> Previous;
    FVector Weights = FVector::ZeroVector, Incoming = FVector::ZeroVector;
    double SwitchTime = 0, PreviousTime = 0;
    int32 LastId = -1, Pelvis = INDEX_NONE;
    bool HasLook = false, LastBack = false, PullBlend = false, GroundRun = false;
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
