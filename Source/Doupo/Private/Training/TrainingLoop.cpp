#include "Training/TrainingLoop.h"
#include "TrainingCourt.h"

namespace Doupo::Training
{
constexpr double Eps = 1.e-6;
const TCHAR* Name(EMove Move)
{
    static const TCHAR* Names[] = {TEXT("Idle"),TEXT("Run"),TEXT("Dodge"),TEXT("Punch1"),
        TEXT("Punch2"),TEXT("Punch3"),TEXT("Pull"),TEXT("Burst")};
    return Names[int(Move)];
}

// M1 / ANIM-02 V03. Integrate a smooth velocity ramp, a short cruise and
// a longer landing brake. Start at the original speed and finish at rest.
// The area under each smoothstep is 1/2, so the whole curve travels one unit.
static double DodgeProgress(double U)
{
    constexpr double Ramp = .15, Brake = .40;
    constexpr double Peak = (2.-Ramp)/(1.+Brake-Ramp); // 1.48
    auto Integral = [](double X) { return X*X*X*X*(2.5-X*(3.-X)); };
    U = FMath::Clamp(U,0.,1.);
    if (U<Ramp) return U+(Peak-1.)*Ramp*Integral(U/Ramp);
    if (U<Brake) return .5*Ramp+Peak*(U-.5*Ramp);
    return 1.-Peak*(1.-Brake)*Integral((1.-U)/(1.-Brake));
}

bool FLoop::Initialize(FString& Error)
{
    if (!Rules.Read(Error)) return false;
    for (FStrike& Fist : Rules.Combo) Fist.Range = float(FistReach);
    Reset();
    return true;
}

void FLoop::Reset()
{
    const bool Free = Guide.Step==ELesson::Free;
    const int32 NextRound = Round+1;
    const FRules Saved = Rules;
    const FFraming Framing = Camera.Framing;
    const double Offset = Shoulder, Reach = FistReach, Standoff = StopDistance;
    *this = FLoop();
    Rules = Saved;
    Shoulder = Offset;
    FistReach = Reach;
    StopDistance = Standoff;
    Round = NextRound;
    Qi = Rules.QiInitial;
    if (Free) Guide.Step = ELesson::Free;
    Camera.Framing = Framing;
    if (!Framing.Legacy)
    {
        Camera.Arm = Framing.FreeArm;
        Camera.Pitch = Framing.BasePitch;
        Camera.SideAngle = Framing.FarAngle;
    }
    Camera.Update(P,T,0,0,0,Shoulder);
    Emit(TEXT("Reset"));
}

int32 FLoop::PunchIndex() const
{
    return Move>=EMove::Punch1 && Move<=EMove::Punch3 ? int(Move)-int(EMove::Punch1)+1 : 0;
}

const FStrike& FLoop::Spec() const
{
    if (Move==EMove::Pull) return Rules.Pull;
    if (Move==EMove::Burst) return Rules.Burst;
    return Rules.Combo[FMath::Max(0,PunchIndex()-1)];
}

FVector FLoop::Aim() const
{
    return Camera.Locked ? (T-P).GetSafeNormal2D() : FRotator(0,Camera.Yaw,0).Vector();
}

void FLoop::Emit(FName Kind)
{
    const FCue Cue{Kind,Move,Round,Id,Clock,Real,Qi,Regen,Distance(),P,T,Facing,Hits,Damage};
    Events.Add(Cue);
    Guide.OnCue(Cue);
}

void FLoop::CancelChain()
{
    if (ChainUntil>=0 || Following) Emit(TEXT("Interrupted"));
    ChainUntil = -1;
    Following = false;
}

void FLoop::Start(EMove Next, FVector Direction)
{
    Buffer = EMove::Idle;
    const bool Pull = Next==EMove::Pull;
    const double Cost = Pull ? Rules.PullCost : Next==EMove::Burst ? Rules.BurstCost : 0;
    const double CD = Pull ? PullCD : Next==EMove::Burst ? BurstCD : 0;
    if (CD>Eps || Qi+Eps<Cost)
    {
        Emit(CD>Eps ? TEXT("Cooldown") : TEXT("Exhausted"));
        return;
    }
    if (Next==EMove::Burst && ChainUntil>=0 && Clock<=ChainUntil+Eps)
    {
        Following = true;
        ChainUntil = -1;
    }
    else CancelChain();
    if (Next==EMove::Punch1)
    {
        LastPunch = LastPunch%3+1;
        Next = EMove(int(EMove::Punch1)+LastPunch-1);
    }
    else LastPunch = 0;
    PunchUntil = -1;
    Qi = FMath::Max(0.,Qi-Cost);
    if (Pull) PullCD = Rules.PullCooldown;
    if (Next==EMove::Burst) BurstCD = Rules.BurstCooldown;
    Move = Next;
    ++Id;
    Connected = false;
    Started = Clock;
    Elapsed = 0;
    if (Move==EMove::Dodge)
    {
        Stage = EStage::Dodge;
        DodgeCD = Rules.Cooldown;
        DodgeAxis = Direction.IsNearlyZero() ? (Camera.Locked ? Aim() : Facing) : Direction;
        // Keep a combat stance on retreat. A player already running away in
        // free view continues that heading instead of pivoting on Space.
        if (Camera.Locked) Facing = Aim();
        else if ((DodgeAxis | Facing)>-.5) Facing = DodgeAxis;
    }
    else
    {
        Stage = EStage::Windup;
        Facing = Aim();
    }
    Emit(TEXT("Start"));
}

void FLoop::Hit()
{
    const int32 Punch = PunchIndex();
    if (Punch) Qi = FMath::Min(double(Rules.QiMax),Qi+Rules.Gain[Punch-1]);
    const double Bumps[] = {0,.10,.14,.24};
    Trauma = FMath::Min(1.,Trauma+(Punch ? Bumps[Punch] : Move==EMove::Pull ? .15 : .32));
    Stop = Spec().Stop;
    Damage += FMath::RoundToInt(Spec().Damage);
    ++Hits;
    Connected = true;
    Emit(TEXT("Hit"));
    if (Following)
    {
        ++Chains;
        Following = false;
        Emit(TEXT("Chain"));
    }
}

void FLoop::Miss(FName Reason)
{
    Emit(Reason);
    if (Reason!=TEXT("Miss")) Emit(TEXT("Miss"));
    CancelChain();
}

void FLoop::Resolve()
{
    Stage = EStage::Active;
    const FStrike& S = Spec();
    if (Move!=EMove::Pull)
    {
        Slide(Facing*S.Lunge,false);
        if (SweepRocks(P,T-P,0)<1 || !Combat::FAction::Intersects(S,Facing,T-P,26.00001f)) Miss(TEXT("Miss"));
        else Hit();
        return;
    }
    if (Distance()>S.Range+Eps) Miss(TEXT("Far"));
    else if ((Facing | (T-P).GetSafeNormal())+Eps<FMath::Cos(FMath::DegreesToRadians(.5*S.Arc))
        || SweepRocks(P,T-P,0)<1) Miss(TEXT("Obstructed"));
    else if (Distance()<=Rules.PullStop+Eps)
    {
        Emit(TEXT("Near"));
        Hit();
    }
    else
    {
        Stage = EStage::Travel;
        Emit(TEXT("PullStart"));
    }
}

double FLoop::Gate() const
{
    if (Stage==EStage::Ready) return 0;
    const bool Skill = Buffer==EMove::Pull || Buffer==EMove::Burst;
    if (PunchIndex() && Connected && Skill) return 0;
    if (Stage!=EStage::Recovery) return BIG_NUMBER;
    if (PunchIndex()) return Spec().Recovery*Rules.ChainRatio;
    if (Move==EMove::Pull && Buffer==EMove::Burst && ChainUntil>=0) return 0;
    return Spec().Recovery;
}

double FLoop::PhaseEnd() const
{
    switch (Stage)
    {
    case EStage::Windup: return Spec().Windup;
    case EStage::Travel: return Elapsed+(Distance()-Rules.PullStop)/Rules.PullSpeed;
    case EStage::Active: return Spec().Active;
    case EStage::Recovery: return Spec().Recovery;
    case EStage::Dodge: return Rules.DodgeDuration;
    default: return BIG_NUMBER;
    }
}

void FLoop::Transition()
{
    Elapsed = 0;
    switch (Stage)
    {
    case EStage::Windup: Resolve(); break;
    case EStage::Travel:
        Stage = EStage::Active;
        ChainUntil = Clock+Rules.Pull.Active+Rules.Pull.Recovery+.55;
        Emit(TEXT("Arrive"));
        Hit();
        break;
    case EStage::Active: Stage = EStage::Recovery; break;
    case EStage::Recovery:
        if (PunchIndex()) PunchUntil = Clock+.55;
        Stage = EStage::Ready;
        Move = EMove::Idle;
        break;
    case EStage::Dodge:
        Emit(TEXT("DodgeEnd"));
        Stage = EStage::Ready;
        Move = EMove::Idle;
        break;
    default: break;
    }
}

void FLoop::Advance(const FInput& In, double Dt)
{
    const double ViewDt = Dt;
    Events.Reset();
    if (In.Reset) { Reset(); return; }
    if (In.Mode)
    {
        const bool WasFree = Guide.Step==ELesson::Free;
        Guide = FGuide();
        if (!WasFree) Guide.Step = ELesson::Free;
        Emit(TEXT("Mode"));
    }
    Camera.Look(In,T-P,Dt);
    // A fresh lock may be facing 180 degrees away. Movement and retreat
    // use the target immediately, independently of optical recentering.
    const FVector Forward = Aim();
    const FVector Direction = (Forward*In.Forward+FVector(-Forward.Y,Forward.X,0)*In.Right).GetSafeNormal();
    Walking = false;
    if (In.Dodge && DodgeCD<=Eps && (Stage==EStage::Ready || Stage==EStage::Recovery))
        Start(EMove::Dodge,Direction);
    else
    {
        if (In.Dodge) Emit(TEXT("DodgeDenied"));
        if (In.Attack!=EMove::Idle)
        {
            Buffer = In.Attack;
            BufferedUntil = Real+.40;
        }
    }
    const bool Dodging = Stage==EStage::Dodge;
    // Switching to target tracking is another explicit camera action.
    Guide.Observe(Distance(),false,In.Yaw!=0 || In.Pitch!=0 || In.Lock,Real);
    // Advance to the nearest phase, cancel gate, sweep contact or end of hit-stop.
    // Consume the real remainder with the new rate, including buffered starts at frame end.
    for (int Guard=0; Guard<48; ++Guard)
    {
        if (ChainUntil>=0 && Clock>ChainUntil+Eps) CancelChain();
        if (PunchUntil>=0 && Clock>PunchUntil+Eps)
        {
            LastPunch = 0;
            PunchUntil = -1;
            Emit(TEXT("Break"));
        }
        if (Buffer!=EMove::Idle && Real>BufferedUntil+Eps)
        {
            Buffer = EMove::Idle;
            Emit(TEXT("Expired"));
        }
        if (Buffer!=EMove::Idle && Elapsed+Eps>=Gate())
        {
            Start(Buffer,Direction);
            continue;
        }
        if (Stage==EStage::Windup || (Stage==EStage::Ready && Camera.Locked)) Facing = Aim();
        if (Dt<=1.e-9) break;
        const double Rate = Stop>1.e-9 ? .05 : 1;
        const double End = PhaseEnd();
        const double Limit = Buffer==EMove::Idle ? End : FMath::Min(End,Gate());
        double Slice = FMath::Min(FMath::Max(0.,Limit-Elapsed),Rate*(Rate<1 ? FMath::Min(Stop,Dt) : Dt));
        bool Blocked = false;
        if (Stage==EStage::Travel)
        {
            const FVector Delta = (P-T).GetSafeNormal()*FMath::Min(Distance()-Rules.PullStop,Rules.PullSpeed*Slice);
            const double Fraction = SweepRocks(T,Delta,26);
            T += Delta*Fraction;
            Slice *= Fraction;
            Blocked = Fraction<1;
        }
        else if (Stage==EStage::Dodge)
        {
            const double From = DodgeProgress(Elapsed/Rules.DodgeDuration);
            const double To = DodgeProgress((Elapsed+Slice)/Rules.DodgeDuration);
            // Consume this interval even if blocked. No displacement debt on release.
            Slide(DodgeAxis*(Rules.DodgeDistance*(To-From)),false);
            if (Camera.Locked) Facing = Aim();
        }
        else if ((Stage==EStage::Ready || Stage==EStage::Recovery) && !Direction.IsNearlyZero())
        {
            if (Stage==EStage::Ready && !Camera.Locked) Facing = Direction;
            const double Step = Rules.Speed*Slice*(Stage==EStage::Recovery ? .35 : 1.);
            const bool Orbited = Camera.Locked && In.Forward==0 && OrbitTarget(FMath::Sign(In.Right)*Step);
            Walking |= Orbited || Slide(Direction*Step,true,In.Right==0 && In.Forward>0);
        }
        const double Seconds = Slice/Rate;
        Elapsed += Slice;
        Real += Seconds;
        Clock += Slice;
        Dt -= Seconds;
        Stop = FMath::Max(0.,Stop-Seconds);
        Trauma = FMath::Max(0.,Trauma-Seconds*1.7);
        DodgeCD = FMath::Max(0.,DodgeCD-Slice);
        PullCD = FMath::Max(0.,PullCD-Slice);
        BurstCD = FMath::Max(0.,BurstCD-Slice);
        const double Gain = FMath::Min(Rules.QiMax-Qi,Rules.Regen*Slice);
        Qi += Gain;
        Regen += Gain;
        Guide.Observe(Distance(),Walking,false,Real);
        if (Blocked)
        {
            Elapsed = 0;
            Stage = EStage::Active;
            Miss(TEXT("Blocked"));
        }
        else if (Elapsed+1.e-8>=End) Transition();
    }
    Camera.Update(P,T,ViewDt,Trauma,Real,Shoulder,Dodging);
}
}
