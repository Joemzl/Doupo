#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "TrainingAudio.generated.h"

class UAudioComponent;
class USoundWave;

/** Audio follows the training simulation. It never schedules gameplay events. */
UCLASS()
class UTrainingAudio final : public UActorComponent
{
    GENERATED_BODY()

public:
    UTrainingAudio();

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* Tick) override;

private:
    void OnCue(FName Event, FName Move, int32 Round, int32 Action, FVector Point, double Clock);
    void Play(FName Key, float Gain, float Pitch = 1.f);
    void StopActions();

    UPROPERTY(Transient)
    TMap<FName, TObjectPtr<USoundWave>> Clips;
    UPROPERTY(Transient)
    TObjectPtr<UAudioComponent> Ambience;
    TArray<TWeakObjectPtr<UAudioComponent>> OneShots;

    FVector LastFootPosition = FVector::ZeroVector;
    double Stride = 0;
    bool LeftFoot = false;
    float BusGain = 1.f;
};
