#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "Training/TrainingLoop.h"
#include "../../../../Tools/VFX/VFX03/TrainingFX.h"
#include "TrainingPawn.generated.h"

class UNiagaraComponent;
class ULevelStreamingDynamic;
class UAnimSequence;
class UMaterialInstanceDynamic;
class UMaterialInterface;

DECLARE_MULTICAST_DELEGATE_SixParams(FTrainingCue, FName, FName, int32, int32, FVector, double);

enum class ETrainingEntry : uint8 { Loading, Ready, Configuration, Court, Character, Effects, StreamTimeout, Materials };

UCLASS()
class DOUPO_API ATrainingPawn : public APawn
{
    GENERATED_BODY()
public:
    ATrainingPawn();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;
    FTrainingCue OnTrainingCue;
    bool IsTrainingMoving() const { return Loop.Walking && !Loop.Airborne; }
    float GetTrainingSpeed() const;
    const Doupo::Training::FLoop& GetLoop() const { return Loop; }
    void PlayFrame(const Doupo::Training::FInput& LiveInput, double Delta);
    double LastImpact = -10;
    int32 LastDamage = 0;
    FVector ImpactPoint = FVector::ZeroVector;
    bool IsReady() const { return Entry==ETrainingEntry::Ready; }
    ETrainingEntry GetEntry() const { return Entry; }
#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
    void AgeStartupForTest() { if (StreamWait>0) WaitSince-=31.; }
#endif
    bool StepReview = false, BodyReview = false;
    bool GarmentDriver = false, DriverChecked = false;
    bool TrialBody = false;
    void LogProjection() const;
    bool HideOverlay = false;
    bool Technical = true;
private:
    Doupo::Training::FLoop Loop;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Dummy;
    UPROPERTY() TObjectPtr<UMaterialInterface> SolidPost;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Veil;
    double BlockedTime=0., VeilAmount=0.;
    void UpdatePostVisibility(double Delta, bool Reset=false);
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Thread;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> PalmStroke;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> StrokeMaterial;
    double StrokeBorn = -1;
    bool RetainStroke=false;
    void StartStroke(const Doupo::Training::FCue& Event, FVector End);
    void EndStroke(const TCHAR* Reason);
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Wave;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> WaveMaterial;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> LeadHand;
    UPROPERTY() TObjectPtr<ULevelStreamingDynamic> Environment;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Clips;
    UPROPERTY() TObjectPtr<UAnimSequence> TravelClips[3];
    UPROPERTY() TObjectPtr<UAnimSequence> Circles[4];
    UPROPERTY() TObjectPtr<UAnimSequence> PassClips[2];
    // ANIM-03: back, left, right, jump, land, five upper actions, back settle.
    UPROPERTY() TObjectPtr<UAnimSequence> Specials[11];
    // Four starts, four stops. Optional research clips stay outside the 30.
    UPROPERTY() TObjectPtr<UAnimSequence> RunEdges[8];
    UPROPERTY() TObjectPtr<UAnimSequence> CloseStudy[15];
    bool UseCloseStudy = false;
    UPROPERTY() TObjectPtr<UAnimSequence> ArcClips[27];

    UPROPERTY() TArray<TObjectPtr<UNiagaraComponent>> FX;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> DevCourt;
    ETrainingEntry Entry = ETrainingEntry::Loading;
    void FailEntry(ETrainingEntry Reason);
    double WaitSince = 0;
    bool Initialized = false, Replay = false, Shots = false, Movie = false, Completed = false;
    double DummyLift = 0, WaveStart = -1;
    bool NoFX = false;
    int32 PrewarmFrames = 0, StreamWait = 0;
    Doupo::VFX03::Router FXRouter;
    uint64 JumpSerial = 0;
    struct FPendingEffect
    {
        Doupo::Training::FCue Cue;
        FVector Contact, Normal;
    };
    TArray<FPendingEffect,TInlineAllocator<8>> PendingFX;
    void StopSlots(unsigned Mask);
    void RouteFX(const Doupo::Training::FCue& Event, FVector Contact, FVector Normal);
    FVector Palm() const;
    bool Side = false, NoShake = false, Profile = false;
    int32 Frame = 0, Passes = 0, LastClip = -1, Warmup = 0;
    TSharedPtr<class FTrainingRecorder> Recorder;
    bool Finishing = false;
    double PreviousDelta = 0;
    double ReplayTime = 0, LastFrameStamp = 0, LastCombat = 0;
    FString CaptureDir;
    TArray<double> FrameTimes, GameTimes, DrawTimes, GPUTimes;
    void PrepareScene();
    void SyncPresentation(double Delta);
    void Present(const Doupo::Training::FCue& Cue);
    void Capture(double Delta);
    void AuditFrame(double Dt);
    bool Study = false;
    bool Motion = false, Trace = false, Seeding = false;
    int32 MotionFrames = 0, CueSerial = 0;
    void CheckMotion(double Dt);
    FString RunIdentity;
    void LogRun();
    void LogSample(const Doupo::Training::FInput& Input);
    Doupo::Training::FInput MotionInput(double Dt);
    bool Audit = false;
    int32 AuditErrors = 0;
    void ClearFX();
};
