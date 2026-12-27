#include "TrainingAudio.h"
#include "Misc/PackageName.h"

#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Training/TrainingPawn.h"

UTrainingAudio::UTrainingAudio()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UTrainingAudio::BeginPlay()
{
    Super::BeginPlay();
    ATrainingPawn* Pawn = CastChecked<ATrainingPawn>(GetOwner());
    if (GetNetMode() == NM_DedicatedServer || FParse::Param(FCommandLine::Get(), TEXT("NoSound")))
    {
        SetComponentTickEnabled(false);
        return;
    }

    FParse::Value(FCommandLine::Get(), TEXT("M1Volume="), BusGain);
    BusGain = FMath::Clamp(BusGain, 0.f, 1.f);
    static const TCHAR* Keys[] = {
        TEXT("Moonlit"), TEXT("Sleeve"), TEXT("Evade"), TEXT("Step"), TEXT("Tap"), TEXT("Hook"),
        TEXT("Strike"), TEXT("Gather"), TEXT("Slide"), TEXT("Catch"), TEXT("Charge"), TEXT("Burst"), TEXT("Complete")
    };
    for (const TCHAR* Key : Keys)
    {
        const FString Path = FString::Printf(TEXT("/Game/Doupo/Audio/HillCourt/SW_%s.SW_%s"), Key, Key);
        if (!FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path))) continue;
        if (USoundWave* Clip = LoadObject<USoundWave>(nullptr, *Path))
        {
            Clips.Add(FName(Key), Clip);
            UE_LOG(LogTemp,Display,TEXT("M1Asset audio=%s"),*Clip->GetPathName());
        }
    }

    Pawn->OnTrainingCue.AddUObject(this, &UTrainingAudio::OnCue);
    LastFootPosition = Pawn->GetActorLocation();
    if (USoundWave* Bed = Clips.FindRef(TEXT("Moonlit")))
    {
        Ambience = UGameplayStatics::CreateSound2D(this, Bed, .21f * BusGain);
        if (Ambience)
        {
            Ambience->FadeIn(.7f);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("M1Audio clips=%d ambient=%d"), Clips.Num(), IsValid(Ambience.Get()));
}

void UTrainingAudio::StopActions()
{
    for (const TWeakObjectPtr<UAudioComponent>& Voice : OneShots)
    {
        if (UAudioComponent* Sound = Voice.Get())
        {
            Sound->Stop();
        }
    }
    UE_LOG(LogTemp,Verbose,TEXT("M1Audio reset stops=%d"),OneShots.Num());
    OneShots.Reset();
    Stride = 0;
    LeftFoot = false;
    LastFootPosition = GetOwner()->GetActorLocation();
}

void UTrainingAudio::EndPlay(const EEndPlayReason::Type Reason)
{
    if (ATrainingPawn* Pawn = Cast<ATrainingPawn>(GetOwner()))
    {
        Pawn->OnTrainingCue.RemoveAll(this);
    }
    StopActions();
    if (IsValid(Ambience.Get()))
    {
        Ambience->Stop();
    }
    Super::EndPlay(Reason);
}

void UTrainingAudio::Play(FName Key, float Gain, float Pitch)
{
    if (USoundWave* Clip = Clips.FindRef(Key))
    {
        OneShots.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& A) { return !A.IsValid(); });
        if (UAudioComponent* Voice = UGameplayStatics::SpawnSound2D(this, Clip, Gain * BusGain, Pitch))
        {
            OneShots.Add(Voice);
            UE_LOG(LogTemp, Verbose, TEXT("M1Audio cue=%s gain=%.3f pitch=%.3f"), *Key.ToString(), Gain, Pitch);
        }
    }
}

void UTrainingAudio::TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* Tick)
{
    Super::TickComponent(Delta, TickType, Tick);
    const ATrainingPawn* Pawn = CastChecked<ATrainingPawn>(GetOwner());
    const FVector Position = Pawn->GetActorLocation();
    if (Pawn->IsTrainingMoving())
    {
        // ANIM-02 Run has two foot contacts per 3.6 m. No footsteps against blocked surfaces.
        Stride += FMath::Min(FVector::Dist2D(LastFootPosition, Position), double(Pawn->GetTrainingSpeed() * Delta));
        if (Stride >= 180)
        {
            Stride = FMath::Fmod(Stride, 180.);
            LeftFoot = !LeftFoot;
            Play(TEXT("Step"), .32f, LeftFoot ? .94f : 1.06f);
        }
    }
    else
    {
        Stride = 135;
    }
    LastFootPosition = Position;
}

void UTrainingAudio::OnCue(FName Event, FName Move, int32 Round, int32 Action, FVector Point, double Clock)
{
    if (Event == TEXT("Reset"))
    {
        StopActions();
        UE_LOG(LogTemp,Verbose,TEXT("M1Voices round=%d event=Reset voices=%d ambient=%d"),
            Round,OneShots.Num(),IsValid(Ambience.Get()));
    }
    else if (Event == TEXT("Jump") || Event == TEXT("Land"))
    {
        Stride = 0;
        LastFootPosition = GetOwner()->GetActorLocation();
        Play(TEXT("Step"), Event=="Jump" ? .28f : .50f, Event=="Jump" ? 1.15f : .86f);
    }
    else if (Event == TEXT("Start"))
    {
        if (Move == TEXT("Dodge")) Play(TEXT("Evade"), .52f);
        else if (Move == TEXT("Pull")) Play(TEXT("Gather"), .70f);
        else if (Move == TEXT("Burst")) Play(TEXT("Charge"), .65f);
        else if (Move == TEXT("Punch1")) Play(TEXT("Sleeve"), .56f, 1.10f);
        else if (Move == TEXT("Punch2")) Play(TEXT("Sleeve"), .58f, 1.22f);
        else if (Move == TEXT("Punch3")) Play(TEXT("Sleeve"), .61f, .89f);
    }
    else if (Event == TEXT("PullStart"))
    {
        Play(TEXT("Slide"), .55f);
    }
    else if (Event == TEXT("Hit"))
    {
        if (Move == TEXT("Punch1")) Play(TEXT("Tap"), .76f);
        else if (Move == TEXT("Punch2")) Play(TEXT("Hook"), .78f);
        else if (Move == TEXT("Punch3")) Play(TEXT("Strike"), .83f);
        else if (Move == TEXT("Pull")) Play(TEXT("Catch"), .64f);
        else if (Move == TEXT("Burst")) Play(TEXT("Burst"), .84f);
    }
    else if (Event == TEXT("Chain"))
    {
        Play(TEXT("Complete"), .34f);
    }
}
