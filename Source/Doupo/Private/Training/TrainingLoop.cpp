#include "Training/TrainingLoop.h"
#include "TrainingContact.h"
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

// ANIM-03 CLIENT.md. Integrate the authored velocity in combat seconds.
static double DodgeProgress(double U)
{
    constexpr double H = .28/17, V = 1./(.185-H*.5);
    const double T = .28*FMath::Clamp(U,0.,1.);
    auto Integral = [](double X) { return X*X*X*(1.-.5*X); };
    if (T<=H) return 0;
    if (T<.09) return V*(.09-H)*Integral((T-H)/(.09-H));
    if (T<.18) return V*(T-.045-H*.5);
    return 1.-V*.10*Integral((.28-T)/.10);
}

void FLoop::AdvanceFlight(double Slice)
{
    if (!Airborne) return;
    const double Previous = AirTime;
    AirTime += Slice;
    const double Duration = Rules.JumpTime;
    if (AirTime+1.e-8>=Duration)
    {
        Airborne = false;
        Height = VerticalSpeed = AirTime = 0;
        LandedAt = Clock;
        Emit(TEXT("Land"));
        return;
    }
    const double U = AirTime/Duration;
    Height = 4.*Rules.JumpHeight*U*(1.-U);
    VerticalSpeed = 4.*Rules.JumpHeight*(1.-2.*U)/Duration;
    if (Previous+1.e-8<Duration*.5 && AirTime+1.e-8>=Duration*.5) Emit(TEXT("Apex"));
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
    const double Lesson=Guide.LessonDistance;
    const int32 NextRound = Round+1;
    const FRules Saved = Rules;
    const FFraming Framing = Camera.Framing;
    const double Bias = FitBias, LimitDeg = OrbitLimit;
    const double Offset = Shoulder, Reach = FistReach, Standoff = StopDistance;
    const FVector2D Bands[] = {FistBand[0],FistBand[1],FistBand[2]};
    const bool UseC3=MotionC3;
    auto Retained=FistGeometry;
    *this = FLoop();
    FistGeometry=MoveTemp(Retained);
    MotionC3=UseC3;
    for (int I=0; I<3; ++I) FistBand[I] = Bands[I];
    Rules = Saved;
    FitBias = Bias;
    OrbitLimit = LimitDeg;
    Shoulder = Offset;
    FistReach = Reach;
    StopDistance = Standoff;
    Round = NextRound;
    Qi = Rules.QiInitial;
    Guide.LessonDistance=Lesson;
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

void FLoop::Emit(FName Kind, EChainBreak Cause)
{
    const FCue Cue{Kind,Move,Round,Id,Clock,Real,Qi,Regen,Distance(),Feet(),T,Facing,Hits,Damage,Cause};
    Events.Add(Cue);
    Guide.OnCue(Cue);
}

void FLoop::CancelChain(EChainBreak Cause)
{
    if (ChainUntil>=0 || Following) Emit(TEXT("Interrupted"),Cause);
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
        Guide.RejectedMove=Next;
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
    SettleAt = -1;
    AirAttack = Airborne;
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
        // Displacement and chest facing are independent on all four axes.
        if (Camera.Locked) Facing = Aim();
        const double Front = Facing | DodgeAxis, Side = (Facing ^ DodgeAxis).Z;
        DodgeDir = FMath::Abs(Front)>=FMath::Abs(Side) ?
            (Front<0 ? EDodgeDir::Back : EDodgeDir::Forward) :
            (Side<0 ? EDodgeDir::Left : EDodgeDir::Right);
        DodgeStarted=Clock;
        DodgeRoom=Rules.DodgeDistance;
        AnticipateStop=-1;
        if (MotionC3)
        {
            // No moving obstacle can enter a dodge in this solo training loop:
            // the target moves only in Travel. This read-only pass never
            // changes action clocks, displacement or the actual block event.
            FLoop Prediction=*this;
            Prediction.Slide(DodgeAxis*Rules.DodgeDistance,false);
            DodgeRoom=FVector::Dist2D(P,Prediction.P);
            // Static obstacles only. Never feed the study lens back into
            // steering, a collision sweep, body facing or the action clock.
            Camera.LeadDodge=(Camera.Framing.ConfiguredLens || Camera.Framing.DodgeView) && Camera.Locked &&
                ((Front>.40 && Front<.90 && DodgeRoom<Rules.DodgeDistance-.001 &&
                  FMath::PointDistToSegment(T,P,Prediction.P)>170.) ||
                 (FMath::Abs(Front)<.1 && Distance()<=130. && DodgeRoom>Distance() &&
                  FMath::Abs(FMath::FindDeltaAngleDegrees(Camera.Angles.Yaw,
                      (T-Prediction.P).Rotation().Yaw-Camera.Framing.FarAngle))>75.));
            Camera.LeadDuration=0;
            Camera.LeadYaw=(T-Prediction.P).Rotation().Yaw;
            if (DodgeRoom<Rules.DodgeDistance-1.e-5)
            {
                double Lo=0,Hi=1;
                for (int J=0; J<32; ++J)
                {
                    const double Mid=(Lo+Hi)*.5;
                    if (DodgeProgress(Mid)*Rules.DodgeDistance<DodgeRoom) Lo=Mid;
                    else Hi=Mid;
                }
                AnticipateStop=Hi*Rules.DodgeDuration;
            }
        }
        DodgeOrigin = P;
        DodgeBlockedAt = -1;
        DodgePushed = DodgePlanted = false;
    }
    else
    {
        Stage = EStage::Windup;
        Facing = Aim();
    }
    EndParts = SweptParts = 0;
    SectorPass = false;
    PunchFit = PredictPunch();
    FootTravel=0.;
    if (!AirAttack && PunchIndex()) FootTravel=(PunchFit.End-P).Size2D();
    if (!AirAttack && Move==EMove::Burst)
    {
        FLoop Preview=*this;
        Preview.Slide(Facing*Spec().Lunge,false);
        FootTravel=(Preview.P-P).Size2D();
    }
    Emit(TEXT("Start"));
}

bool FLoop::InReach(const FStrike& Action) const
{
    FLoop Preview = *this;
    const FVector Axis = Aim();
    Preview.Slide(Axis*Action.Lunge,false);
    if (SweepRocks(Preview.P,T-Preview.P,0)<1 ||
        !Combat::FAction::Intersects(Action,Axis,T-Preview.P,26.00001f)) return false;
    if (FistGeometry && !Airborne)
    {
        for (int I=0; I<3; ++I)
            if (&Action==&Rules.Combo[I])
                return FistGeometry->Strike(I+1,Preview.Distance(),-1.,
                    FTransform(Axis.Rotation(),Preview.P-T),FVector::ZeroVector).PalmOrPair();
    }
    return true;
}

FPunchFit FLoop::PredictPunch() const
{
    FPunchFit Fit;
    if (!PunchIndex()) return Fit;
    // Run the same no-slide sweep on a snapshot. Only Resolve moves this pawn.
    const FStrike& Strike = Spec();
    FLoop Preview = *this;
    Preview.Slide(Facing*Strike.Lunge,false);
    Fit.End = Preview.P;
    Fit.Distance = Preview.Distance();
    if (FistGeometry)
    {
        Fit.ArcLow=FContactGeometry::ArcBand(Fit.Distance,Fit.Weight);
        return Fit;
    }
    if (Airborne || AirAttack || (Facing | (T-P).GetSafeNormal2D())<.999999 ||
        SweepRocks(P,T-P,0)<1 || SweepRocks(P,Fit.End-P,Rules.Radius)<1 ||
        !Combat::FAction::Intersects(Strike,Facing,T-Fit.End,26.00001f)) return Fit;
    const auto& D = FPunchFit::Distances;
    if (Fit.Distance<D[0]-Eps || Fit.Distance>D[4]+Eps) return Fit;
    const double Dressed = FMath::Min(112.,Fit.Distance+FitBias);
    for (int I=0; I<4; ++I)
    {
        if (Dressed>D[I+1]+Eps) continue;
        Fit.Low = I;
        Fit.Weight = FMath::Clamp((Dressed-D[I])/(D[I+1]-D[I]),0.,1.);
        break;
    }
    return Fit;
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
    CancelChain(EChainBreak::Miss);
}

EPullPath FLoop::PullPath(FVector Axis,bool CheckTravel) const
{
    const double D=Distance();
    if (D>Rules.Pull.Range+Eps) return EPullPath::Far;
    if ((Axis | (T-P).GetSafeNormal())+Eps<FMath::Cos(FMath::DegreesToRadians(.5*Rules.Pull.Arc)))
        return EPullPath::OffAxis;
    if (SweepRocks(P,T-P,0)<1) return EPullPath::Obstructed;
    if (D<=Rules.PullStop+Eps) return EPullPath::Near;
    // HUD looks ahead only. Resolve must still move the post to the first
    // actual contact and report Blocked at that time.
    if (CheckTravel && SweepRocks(T,(P-T).GetSafeNormal()*(D-Rules.PullStop),26)<1)
        return EPullPath::Blocked;
    return EPullPath::Open;
}

void FLoop::Resolve()
{
    Stage = EStage::Active;
    const FStrike& S = Spec();
    if (Move!=EMove::Pull)
    {
        const FVector Origin=P;
        Slide(Facing*S.Lunge,false);
        if (!AirAttack) FootTravel=(P-Origin).Size2D();
        SectorPass=SweepRocks(P,T-P,0)>=1 && Combat::FAction::Intersects(S,Facing,T-P,26.00001f);
        if (const int Index = PunchIndex(); Index && FistGeometry)
        {
            // No animation component, socket or render delta participates here.
            // Resolve once at windup end, after the only gameplay translation.
            const double Flight=AirAttack ? (Airborne ? AirTime : Rules.JumpTime+Clock-LandedAt) : -1.;
            const FTransform FeetInPost(Facing.Rotation(),Feet()-T);
            const FContactResult Result=FistGeometry->Strike(Index,PunchFit.Distance,Flight,FeetInPost,P-Origin);
            EndParts=Result.AtEnd;
            SweptParts=Result.During;
            if (!SectorPass || !Result.PalmOrPair())
            {
                Miss(TEXT("Miss"));
                return;
            }
        }
        else if (Index)
        {
            const FVector2D Band = FistBand[Index-1];
            if (Height+Band.X>160.+Eps || Height+Band.Y<-Eps)
            {
                Miss(TEXT("OverPost"));
                return;
            }
        }
        if (!SectorPass) Miss(TEXT("Miss"));
        else Hit();
        return;
    }
    const auto Path=PullPath(Facing,false);
    if (Path==EPullPath::Far) Miss(TEXT("Far"));
    else if (Path==EPullPath::OffAxis || Path==EPullPath::Obstructed) Miss(TEXT("Obstructed"));
    else if (Path==EPullPath::Near)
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
        if (DodgeDir==EDodgeDir::Back) SettleAt = Clock;
        Emit(TEXT("DodgeEnd"));
        Stage = EStage::Ready;
        Move = EMove::Idle;
        break;
    default: break;
    }
}

bool FLoop::CanDodge() const
{
    return !Airborne && DodgeCD<=Eps && (Stage==EStage::Ready || Stage==EStage::Recovery);
}

void FLoop::Advance(const FInput& In, double Dt)
{
    const double ViewDt = Dt;
    Events.Reset();
    if (In.Reset) { Reset(); return; }
    if (In.Forward<=0 || In.Right!=0) Guide.BlockedWalkSeconds=0.;
    if (In.Mode)
    {
        const bool WasFree = Guide.Step==ELesson::Free;
        const double Lesson=Guide.LessonDistance;
        Guide = FGuide();
        Guide.LessonDistance=Lesson;
        if (!WasFree) Guide.Step = ELesson::Free;
        Emit(TEXT("Mode"));
    }
    Camera.Look(In,T-P,Dt);
    // A fresh lock may be facing 180 degrees away. Movement and retreat
    // use the target immediately, independently of optical recentering.
    const FVector Forward = Aim();
    const FVector Direction = (Forward*In.Forward+FVector(-Forward.Y,Forward.X,0)*In.Right).GetSafeNormal();
    Walking = false;
    if (In.Dodge && CanDodge())
    {
        const FVector Right(-Forward.Y,Forward.X,0);
        const FVector Edge=Forward*In.DodgeForward+Right*In.DodgeRight;
        Start(EMove::Dodge,In.HasDodgeInput ? Edge.GetSafeNormal() : Direction);
    }
    else
    {
        if (In.Dodge) Emit(Airborne ? TEXT("AirDodgeDenied") : TEXT("DodgeDenied"));
        if (In.Jump)
        {
            if (Stage==EStage::Ready && !Airborne)
            {
                CancelChain();
                if (LastPunch) Emit(TEXT("Break"));
                LastPunch = 0;
                PunchUntil = -1;
                SettleAt = -1;
                Airborne = true;
                AirTime = Height = 0;
                VerticalSpeed = 4.*Rules.JumpHeight/Rules.JumpTime;
                Emit(TEXT("Jump"));
            }
            else Emit(TEXT("JumpDenied"));
        }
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
        if (ChainUntil>=0 && Clock>ChainUntil+Eps) CancelChain(EChainBreak::Expired);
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
        // Split at the apex and at contact, preserving the rest of the frame
        // and the existing action instance, hit flag and buffered input.
        if (Airborne)
        {
            const double Half = .5*Rules.JumpTime;
            const double Edge = AirTime+1.e-8<Half ? Half : Rules.JumpTime;
            Slice = FMath::Min(Slice,Edge-AirTime);
        }
        bool Blocked = false, Brake = false;
        const double Contact = Rules.DodgeDuration*(14./17.);
        if (Stage==EStage::Dodge && !DodgePlanted)
            Slice = FMath::Min(Slice,Contact-Elapsed);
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
            if (DodgeBlockedAt<0)
            {
                const FVector Before = P;
                const double Step = Rules.DodgeDistance*(To-From);
                Slide(DodgeAxis*Step,false);
                Brake = (P-Before).Size2D()+1.e-6<Step;
            }
            if (Camera.Locked) Facing = Aim();
        }
        else if ((Stage==EStage::Ready || Stage==EStage::Recovery) && !Direction.IsNearlyZero())
        {
            if (Stage==EStage::Ready && !Camera.Locked) Facing = Forward;
            const double Step = Rules.Speed*Slice*(Stage==EStage::Recovery ? .35 : 1.);
            const double Before = Distance();
            FVector Travel=Direction*Step;
            double Arc=FMath::Sign(In.Right)*Step;
            if (OrbitLimit>0 && Camera.Locked && In.Right!=0)
            {
                // Clip the already normalized lateral component only. No
                // renormalization, free-camera changes or extra radial motion.
                const FVector Tangent(-Forward.Y,Forward.X,0);
                const double Want=Travel|Tangent;
                const double ArcLimit=Before*FMath::DegreesToRadians(OrbitLimit)*Slice;
                Arc=FMath::Clamp(Want,-ArcLimit,ArcLimit);
                Travel+=Tangent*(Arc-Want);
            }
            const bool Orbited = Camera.Locked && In.Forward==0 && OrbitTarget(Arc);
            const bool Moved = Orbited || Slide(Travel,true,In.Right==0 && In.Forward>0);
            Walking |= Moved;
            if (Moved) Guide.RetreatBlocked = false;
            if (Guide.Step==ELesson::Approach && Distance()>Guide.LessonDistance)
            {
                const bool Pushing=In.Forward>0 && !In.Right &&
                    (Forward|(T-P).GetSafeNormal2D())>.95 && Before-Distance()<.02*Step;
                Guide.BlockedWalkSeconds=Pushing ? Guide.BlockedWalkSeconds+Slice : 0.;
                if (Guide.BlockedWalkSeconds>=.10 && !Guide.ApproachBlocked)
                {
                    Guide.ApproachBlocked=true;
                    // Probe the actual two locked sidesteps once, preferring
                    // a clear route to the lesson ring over mere tangent speed.
                    double Best=0.;
                    for (int Sign : {-1,1})
                    {
                        FLoop Check=*this;
                        for (int I=0; I<30; ++I)
                        {
                            const FVector Path=(Check.T-Check.P).GetSafeNormal2D();
                            const double ArcStep=Sign*FMath::Min(Rules.Speed,Check.Distance()*FMath::DegreesToRadians(OrbitLimit))/60.;
                            if (!Check.OrbitTarget(ArcStep) && !Check.Slide(FVector(-Path.Y,Path.X,0)*ArcStep,true)) break;
                            const FVector ToRing=(Check.T-Check.P).GetSafeNormal2D()*(Check.Distance()-Guide.LessonDistance);
                            const double Clear=SweepRocks(Check.P,ToRing,Rules.Radius);
                            const double Score=Clear>=1. ? 2.-I/60. : Clear;
                            if (Score>Best) { Best=Score; Guide.Bypass=Sign; }
                            if (Clear>=1.) break;
                        }
                    }
                    Emit(TEXT("ApproachBlocked"));
                }
            }
            if (In.Forward<0 && !In.Right && Before<=Rules.PullStop+Eps && Distance()<=Before+Eps &&
                (Forward | (T-P).GetSafeNormal2D())>.77 && Step>1.e-4)
                Guide.RetreatBlocked = true;
        }
        if (Walking) SettleAt = -1;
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
        if (Stage==EStage::Dodge && !DodgePushed && FVector::DistSquared2D(P,DodgeOrigin)>1.e-6)
        {
            DodgePushed = true;
            Emit(TEXT("DodgePush"));
        }
        if (Brake)
        {
            DodgeBlockedAt = Elapsed;
            Emit(TEXT("DodgeBlock"));
        }
        if (Stage==EStage::Dodge && !DodgePlanted && (Brake || Elapsed+1.e-8>=Contact))
        {
            DodgePlanted = true;
            if (DodgePushed) Emit(TEXT("DodgePlant"));
        }
        AdvanceFlight(Slice);
        // Re-entering the tutorial keeps an existing lock. Only a new
        // successful step can reuse that alignment.
        Guide.Observe(Distance(),Walking,Walking && Camera.Locked,Real);
        // A timed correction must not keep recommending the action that
        // has just fixed it. Preserve the reason for a broken follow-up.
        if (!Guide.Hint.IsEmpty() && !Guide.HintEvent.IsNone())
        {
            const auto Kind=Guide.HintEvent;
            if (Kind=="Cooldown" || Kind=="Exhausted")
            {
                const bool Pull=Guide.RejectedMove==EMove::Pull;
                const bool Recharged=(Pull ? PullCD : BurstCD)<=Eps;
                const bool Enough=Qi+Eps>=(Pull ? Rules.PullCost : Rules.BurstCost);
                // Preserve the failed attempt, never restart its display timer.
                if (Kind=="Cooldown" && Recharged)
                    Guide.Hint=Enough ? TEXT("上次出招仍在冷却，现已就绪") : TEXT("冷却已结束，斗气不足");
                if (Kind=="Exhausted" && Enough)
                    Guide.Hint=Recharged ? TEXT("上次斗气不足，现已就绪") : TEXT("斗气已足，等待冷却");
            }
            if ((Kind=="Near" && Distance()>Rules.PullStop+Eps) ||
                (Kind=="Far" && Distance()<=Rules.Pull.Range+Eps) ||
                (Kind=="AirDodgeDenied" && !Airborne) ||
                (Kind=="DodgeDenied" && CanDodge()) ||
                ((Kind=="Obstructed" || Kind=="Blocked") && PullPath(Aim(),true)==EPullPath::Open))
                Guide.Hint.Reset();
            if (Kind=="Interrupted" && Guide.Reason!=EChainBreak::Miss && Distance()>Rules.PullStop+Eps)
            {
                Guide.Hint=Guide.Reason==EChainBreak::Expired ? TEXT("接招时间已过") : TEXT("连招中断");
                Guide.HintEvent=NAME_None;
            }
        }
        if (Guide.ApproachBlocked && (Guide.Step!=ELesson::Approach || Distance()<=Guide.LessonDistance ||
            (Walking && SweepRocks(P,(T-P).GetSafeNormal2D()*(Distance()-Guide.LessonDistance),Rules.Radius)>=1.)))
        {
            Guide.ApproachBlocked=false;
            Guide.Bypass=0;
            Guide.BlockedWalkSeconds=0.;
            Emit(TEXT("ApproachClear"));
        }
        if (Blocked)
        {
            Elapsed = 0;
            Stage = EStage::Active;
            Miss(TEXT("Blocked"));
        }
        else if (Elapsed+1.e-8>=End) Transition();
    }
    Camera.Lift = FMath::Lerp(Camera.Lift,Height*.35,1.-FMath::Exp(-9.*ViewDt));
    Camera.Update(P,T,ViewDt,Trauma,Real,Shoulder,Dodging);
}
}
