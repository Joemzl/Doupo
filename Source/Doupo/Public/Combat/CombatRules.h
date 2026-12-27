#pragma once

#include "CoreMinimal.h"

namespace Doupo::Combat
{
// Explicitly loaded baseline rules. No world, pawn or asset dependencies.
struct DOUPO_API FStrike
{
    float Windup, Active, Recovery, Range, Arc, Damage, Stop, Lunge;
};

struct DOUPO_API FRules
{
    float Radius, HalfHeight, Speed, Attack, ChainRatio;
    float DodgeDistance, DodgeDuration, Invulnerability, Cooldown, Perfect;
    FStrike Combo[3];
    float JumpHeight, JumpTime;
    float QiMax, QiInitial, Regen, Gain[3];
    float PullSpeed, PullStop, PullCost, PullCooldown, BurstCost, BurstCooldown;
    FStrike Pull, Burst;
    bool Read(FString& Error);
};

enum class EPhase : uint8 { Ready, Windup, Active, Recovery, Dodge };

// Durations use combat seconds. Buffered presses carry an absolute real-time deadline.
struct DOUPO_API FAction
{
    EPhase Phase = EPhase::Ready;
    float Elapsed = 0, Cooldown = 0, Chain = 0;
    double BufferUntil = -1;
    int32 Step = -1;
    FVector Facing = FVector::ForwardVector;
    FString LastReason;
    bool Invincible(const FRules& R) const { return Phase == EPhase::Dodge && Elapsed < R.Invulnerability; }
    bool Dodge(const FRules& R, FVector Direction, bool Grounded);
    void Advance(const FRules& R, float Dt, double Now, FVector Aim,
        TFunctionRef<void(FVector)> Move, TFunctionRef<void(const FStrike&)> Strike);
    static bool Intersects(const FStrike& Spec, FVector Facing, FVector Delta, float TargetRadius);
};
}
