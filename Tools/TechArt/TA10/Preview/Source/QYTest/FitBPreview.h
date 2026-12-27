#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "FitBPreview.generated.h"

UCLASS()
class QYTEST_API UFitBPreview : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="TA10")
    static FString Sample(USkeletalMeshComponent* Body, UAnimSequence* Clip, float T, bool Corrected, float Fist, float Blink);
    UFUNCTION(BlueprintCallable,Category="TA10")
    static void Capture(USceneCaptureComponent2D* Camera);
};
