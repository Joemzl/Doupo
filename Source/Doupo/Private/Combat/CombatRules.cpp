#include "Combat/CombatRules.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace Doupo::Combat
{
bool FRules::Read(FString& Error)
{
    const FString Path = FPaths::ProjectDir() / TEXT("data/combat_params.json");
    FString Json;
    Error = Path;
    if (!FFileHelper::LoadFileToString(Json, *Path)) return false;
    using FNode = TSharedPtr<FJsonObject>;
    FNode Root;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root) return false;
    FString Value;
    Error = TEXT("version (expected 0.1.0)");
    if (!Root->TryGetStringField(TEXT("version"), Value) || Value != TEXT("0.1.0")) return false;
    Error = TEXT("scale_unit (expected meters)");
    if (!Root->TryGetStringField(TEXT("scale_unit"), Value) || Value != TEXT("meters")) return false;
    auto Child = [](const FNode& Node, const TCHAR* Key) -> FNode {
        const FNode* Found = nullptr;
        return Node && Node->TryGetObjectField(Key, Found) ? *Found : nullptr;
    };
    auto ReadPositive = [&](FNode Node, const TCHAR* Key, float& Out, float Scale=1.f) {
        double Number;
        Error = FString(TEXT("Invalid or missing: ")) + Key;
        if (!Node || !Node->TryGetNumberField(Key, Number) || !(Number > 0 && Number < 100000)) return false;
        Out = float(Number) * Scale;
        return true;
    };
    FNode P = Child(Root,TEXT("player")), D = Child(P,TEXT("dodge"));
    if (!ReadPositive(P,TEXT("height_m"),HalfHeight,50) || !ReadPositive(P,TEXT("radius_m"),Radius,100)
        || !ReadPositive(P,TEXT("move_speed"),Speed,100) || !ReadPositive(P,TEXT("base_atk"),Attack)
        || !ReadPositive(P,TEXT("combo_chain_recovery_ratio"),ChainRatio)
        || !ReadPositive(D,TEXT("distance_m"),DodgeDistance,100) || !ReadPositive(D,TEXT("duration_sec"),DodgeDuration)
        || !ReadPositive(D,TEXT("cooldown_sec"),Cooldown) || !ReadPositive(D,TEXT("iframe_sec"),Invulnerability)
        || !ReadPositive(D,TEXT("perfect_window_sec"),Perfect)) return false;
    Error = TEXT("player dimensions, combo ratio or dodge windows");
    if (HalfHeight < Radius || ChainRatio > 1 || Perfect > Invulnerability || Invulnerability > DodgeDuration) return false;
    const FNode Jump = Child(P,TEXT("jump"));
    if (!ReadPositive(Jump,TEXT("height_m"),JumpHeight,100) || !ReadPositive(Jump,TEXT("air_time_sec"),JumpTime)) return false;
    FNode Skills = Child(Root,TEXT("skills"));
    const TArray<TSharedPtr<FJsonValue>>* Sequence = nullptr;
    Error = TEXT("skills.basic_combo must have three strikes");
    if (!Skills || !Skills->TryGetArrayField(TEXT("basic_combo"),Sequence) || Sequence->Num()!=3) return false;
    constexpr float Lunges[] = {32,26,42};
    for (int32 I=0; I<3; ++I)
    {
        const FNode* Node = nullptr;
        double Index;
        Error = FString::Printf(TEXT("skills.basic_combo[%d].step"), I);
        if (!(*Sequence)[I]->TryGetObject(Node) || !(*Node)->TryGetNumberField(TEXT("step"),Index) || Index!=I+1) return false;
        FStrike& S = Combo[I];
        S.Lunge = Lunges[I];
        if (!ReadPositive(*Node,TEXT("windup_sec"),S.Windup) || !ReadPositive(*Node,TEXT("active_sec"),S.Active)
            || !ReadPositive(*Node,TEXT("recovery_sec"),S.Recovery) || !ReadPositive(*Node,TEXT("range_m"),S.Range,100)
            || !ReadPositive(*Node,TEXT("arc_deg"),S.Arc) || S.Arc>360 || !ReadPositive(*Node,TEXT("atk_mult"),S.Damage,Attack)
            || !ReadPositive(*Node,TEXT("hitstop_sec"),S.Stop)) return false;
    }
    if (!ReadPositive(P,TEXT("douqi_max"),QiMax) || !ReadPositive(P,TEXT("douqi_init_after_altar"),QiInitial)
        || !ReadPositive(P,TEXT("douqi_regen_per_sec"),Regen)) return false;
    for (int32 I=0; I<3; ++I)
        if (!ReadPositive((*Sequence)[I]->AsObject(),TEXT("douqi_gain"),Gain[I])) return false;

    auto Skill = [&](FNode Node, FStrike& S, float& Cost, float& CD) {
        FNode Normal = Child(Node,TEXT("normal"));
        return ReadPositive(Node,TEXT("douqi_cost"),Cost) && ReadPositive(Node,TEXT("cooldown_sec"),CD)
            && ReadPositive(Node,TEXT("windup_sec"),S.Windup) && ReadPositive(Node,TEXT("active_sec"),S.Active)
            && ReadPositive(Node,TEXT("recovery_sec"),S.Recovery) && ReadPositive(Node,TEXT("range_m"),S.Range,100)
            && ReadPositive(Normal,TEXT("atk_mult"),S.Damage,Attack) && ReadPositive(Normal,TEXT("hitstop_sec"),S.Stop);
    };
    FNode X = Child(Skills,TEXT("skill_1_xizhang")), B = Child(Skills,TEXT("skill_2_bajibeng"));
    Pull.Lunge = 0;
    if (!Skill(X,Pull,PullCost,PullCooldown) || !Skill(B,Burst,BurstCost,BurstCooldown)
        || !ReadPositive(X,TEXT("stop_distance_m"),PullStop,100) || !ReadPositive(X,TEXT("dash_speed_mps"),PullSpeed,100)
        || !ReadPositive(X,TEXT("aim_half_angle_deg"),Pull.Arc,2) || !ReadPositive(B,TEXT("arc_deg"),Burst.Arc)
        || !ReadPositive(B,TEXT("lunge_m"),Burst.Lunge,100)) return false;
    Error = TEXT("invalid skill or resource bounds");
    if (QiInitial>QiMax || PullStop<=Radius+26 || PullStop>=Pull.Range || Pull.Arc>360 || Burst.Arc>360) return false;
    Error.Empty();
    return true;
}

bool FAction::Dodge(const FRules& R, FVector Direction, bool Grounded)
{
    if (!Grounded) LastReason = TEXT("Airborne");
    else if (Cooldown > 0) LastReason = TEXT("Dodge cooldown");
    else if (Phase != EPhase::Ready && Phase != EPhase::Recovery) LastReason = TEXT("Dodge needs ready/recovery");
    else
    {
        Phase = EPhase::Dodge;
        Step = -1;
        BufferUntil = -1;
        Elapsed = Chain = 0;
        Cooldown = R.Cooldown;
        Facing = Direction.GetSafeNormal2D();
        LastReason.Empty();
        return true;
    }
    return false;
}

void FAction::Advance(const FRules& R, float Dt, double Now, FVector Aim,
    TFunctionRef<void(FVector)> Move, TFunctionRef<void(const FStrike&)> Strike)
{
    if (BufferUntil >= 0 && BufferUntil < Now)
    {
        LastReason = TEXT("Buffer expired");
        BufferUntil = -1;
    }
    Cooldown = FMath::Max(0.f,Cooldown-Dt);
    // Spend overshoot in the next phase, including across a buffered chain boundary.
    for (int Guard=0; Guard<12; ++Guard)
    {
        const bool bQueued = BufferUntil >= Now;
        const bool bChain = Phase==EPhase::Recovery && Elapsed+1.e-6f >= R.Combo[Step].Recovery*R.ChainRatio;
        if (bQueued && (Phase==EPhase::Ready || bChain))
        {
            Step = (Step+1)%3;
            Phase = EPhase::Windup;
            Elapsed = Chain = 0;
            BufferUntil = -1;
            LastReason.Empty();
        }
        if (Phase==EPhase::Ready)
        {
            Chain = FMath::Max(0.f,Chain-Dt);
            if (Chain<=0) Step = -1;
            break;
        }
        const FStrike& S = R.Combo[FMath::Max(0,Step)];
        float End = R.DodgeDuration;
        if (Phase==EPhase::Windup) { Facing=Aim; End=S.Windup; }
        if (Phase==EPhase::Active) End=S.Active;
        if (Phase==EPhase::Recovery) End=S.Recovery*(bQueued ? R.ChainRatio : 1.f);
        const float Slice = FMath::Clamp(End-Elapsed,0.f,Dt);
        if (Phase==EPhase::Dodge) Move(Facing*(R.DodgeDistance*Slice/R.DodgeDuration));
        Elapsed += Slice;
        Dt -= Slice;
        if (Elapsed+1.e-6f<End) break;
        if (Phase==EPhase::Recovery && bQueued) continue;
        Elapsed = 0;
        switch (Phase)
        {
        case EPhase::Windup:
            Phase=EPhase::Active;
            Move(Facing*S.Lunge);
            Strike(S);
            break;
        case EPhase::Active: Phase=EPhase::Recovery; break;
        case EPhase::Recovery: Phase=EPhase::Ready; Chain=.55f; break;
        default: Phase=EPhase::Ready; break;
        }
    }
}

bool FAction::Intersects(const FStrike& Spec, FVector Facing, FVector Delta, float TargetRadius)
{
    Delta.Z = 0;
    if (Delta.Size2D()>Spec.Range+TargetRadius) return false;
    const double Angle = FMath::DegreesToRadians(Spec.Arc*.5);
    if (FVector::DotProduct(Facing,Delta.GetSafeNormal2D())>=FMath::Cos(Angle)) return true;
    const double Side = FVector::CrossProduct(Facing,Delta).Z>=0 ? 1. : -1.;
    const FVector Edge = Facing.RotateAngleAxis(Side*Spec.Arc*.5,FVector::UpVector);
    return (Delta-Edge*FMath::Clamp(FVector::DotProduct(Delta,Edge),0.,double(Spec.Range))).Size2D()<=TargetRadius;
}
}
