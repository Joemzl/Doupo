#include "TrainingGameMode.h"
#include "Training/TrainingPawn.h"
#include "InputKeyEventArgs.h"

ATrainingGameMode::ATrainingGameMode()
{
    DefaultPawnClass = ATrainingPawn::StaticClass();
    PlayerControllerClass = ATrainingController::StaticClass();
    HUDClass = ATrainingHUD::StaticClass();
}

bool ATrainingController::InputKey(const FInputKeyEventArgs& Params)
{
    using namespace Doupo::Training;
    // PlayerInput resolves queued edges in PlayerTick. Overlay changes from
    // this tick only, including releases before Space, then forget the mask.
    const FKey* Axes[]={&EKeys::W,&EKeys::S,&EKeys::D,&EKeys::A};
    const bool Press=Params.Event==IE_Pressed || Params.Event==IE_DoubleClick;
    if (Press || Params.Event==IE_Released)
    {
        for (int I=0; I<4; ++I)
        {
            if (Params.Key!=*Axes[I]) continue;
            ChangedAxes|=1<<I;
            if (Press) HeldAxes|=1<<I;
            else HeldAxes&=~(1<<I);
        }
    }
    if (Press)
    {
        const ATrainingPawn* Body = Cast<ATrainingPawn>(GetPawn());
        if (!Body || !Body->IsReady())
            return Params.Key==EKeys::F5 || Super::InputKey(Params);
        const FKey Key = Params.Key;
        if (Key==EKeys::LeftMouseButton) Pending.Attack = EMove::Punch1;
        if (Key==EKeys::One) Pending.Attack = EMove::Pull;
        if (Key==EKeys::Two) Pending.Attack = EMove::Burst;
        Pending.Lock |= Key==EKeys::Tab || Key==EKeys::MiddleMouseButton;
        Pending.Jump |= Key==EKeys::LeftControl || Key==EKeys::RightControl;
        if (Key==EKeys::SpaceBar && !Pending.Dodge)
        {
            auto Held=[&](int I) -> int
            {
                const uint8 Mask=1<<I;
                return ChangedAxes&Mask ? int((HeldAxes&Mask)!=0) : int(IsInputKeyDown(*Axes[I]));
            };
            Pending.Dodge=Pending.HasDodgeInput=true;
            Pending.DodgeForward=Held(0)-Held(1);
            Pending.DodgeRight=Held(2)-Held(3);
        }
        Pending.Mode |= Key==EKeys::H;
        Pending.Reset |= Key==EKeys::F5;
    }
    // F5 is also UE's ShaderComplexity shortcut in development builds.
    // Consume both edges so resetting never changes the rendered view.
    if (Params.Key==EKeys::F5) return true;
    return Super::InputKey(Params);
}

void ATrainingController::PlayerTick(float DeltaTime)
{
    Super::PlayerTick(DeltaTime);
    // A paused/zero tick does not consume a tap after the HUD is visible.
    if (DeltaTime<=0) return;
    if (ATrainingPawn* Body = Cast<ATrainingPawn>(GetPawn()))
    {
        Pending.Forward = int(IsInputKeyDown(EKeys::W))-int(IsInputKeyDown(EKeys::S));
        Pending.Right = int(IsInputKeyDown(EKeys::D))-int(IsInputKeyDown(EKeys::A));
        double X, Y;
        GetInputMouseDelta(X,Y);
        Pending.Yaw = X*FMath::RadiansToDegrees(.0026);
        Pending.Pitch = Y*FMath::RadiansToDegrees(.0026);
        Body->PlayFrame(Pending,DeltaTime);
    }
    ChangedAxes=HeldAxes=0;
    Pending = {};
}
