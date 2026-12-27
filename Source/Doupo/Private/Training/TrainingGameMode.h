#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Training/TrainingLoop.h"
#include "TrainingGameMode.generated.h"

UCLASS()
class ATrainingGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ATrainingGameMode();
};

UCLASS()
class ATrainingController : public APlayerController
{
    GENERATED_BODY()
public:
    virtual bool InputKey(const FInputKeyEventArgs& Params) override;
    virtual void PlayerTick(float DeltaTime) override;
private:
    Doupo::Training::FInput Pending;
    uint8 ChangedAxes=0, HeldAxes=0;
};

UCLASS()
class ATrainingHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual void DrawHUD() override;
private:
    UPROPERTY(Transient)
    TObjectPtr<class UTexture2D> Abilities;
};
