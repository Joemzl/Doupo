#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "TrainingParameters.generated.h"

class UNiagaraSystem;
UCLASS()
class UTrainingParameters : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="VFX03")
    static bool CheckPorts(UNiagaraSystem* System, bool AddMissing);
};
