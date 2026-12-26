#pragma once
#include "Animation/AnimInstance.h"
#include "Training/TrainingLoop.h"
#include "TrainingPose.generated.h"

UCLASS(Transient)
class UTrainingPose : public UAnimInstance
{
    GENERATED_BODY()
public:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    void Sample(UAnimSequence* Sequence, Doupo::Training::EMove Move, const Doupo::Training::FLoop& Loop, bool Reset);
private:
    TWeakObjectPtr<UAnimSequence> Previous;
    FVector Weights = FVector::ZeroVector, Incoming = FVector::ZeroVector;
    double SwitchTime = 0;
    int32 LastId = -1;
    bool HasLeft = false, HasRight = false, HasBlink = false;
    virtual void NativeInitializeAnimation() override;
};

namespace Doupo::Training
{
double SourceTime(EMove Move, const FLoop& Loop, double SinceSwitch);
FVector HandWeights(EMove Move, double Age);
}
