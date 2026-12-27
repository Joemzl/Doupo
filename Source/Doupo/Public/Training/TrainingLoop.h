#pragma once

#include "Combat/CombatRules.h"

namespace Doupo::Training
{
using Combat::FRules;
using Combat::FStrike;

enum class EMove : uint8 { Idle, Run, Dodge, Punch1, Punch2, Punch3, Pull, Burst, Count };
enum class EPullPath : uint8 { Open, Near, Far, OffAxis, Obstructed, Blocked };
enum class EStage : uint8 { Ready, Windup, Travel, Active, Recovery, Dodge };
enum class ELesson : uint8 { Free, Approach, Punch, Retreat, Pull, Finish, Complete };

const TCHAR* Name(EMove Move);
struct FInput
{
    double Forward = 0, Right = 0, Yaw = 0, Pitch = 0;
    EMove Attack = EMove::Idle;
    bool Jump = false, Dodge = false, Lock = false, Mode = false, Reset = false;
    // Optional axes at the Space edge. Movement continues to use the live axes.
    bool HasDodgeInput = false;
    double DodgeForward = 0, DodgeRight = 0;
};

struct FRock
{
    FVector Center, Extent;
    FVector2D Hull[6];
    double Clearance(FVector Point) const;
};
double RockShift();
TConstArrayView<FRock> Rocks();

struct FFraming
{
    bool Legacy = true;
    int StaticTest = 0;
    bool ConfiguredLens=false;
    double NearLock=66, NearFree=50, Full=108, FadeEnd=170, Chase=255;
    bool CloseTrial = false, DodgeView = false, ProbeHips = false;
    double FreeArm = 320, LockArm = 315, Height = 119, BasePitch = -11;
    double FarAngle = 14, CloseAngle = 60, Fov = 68;
};

struct FView
{
    FFraming Framing;
    double Lift = 0, SideAngle = 0, Rise = 0;
    FVector Follow = FVector(0,350,0), Eye = FVector::ZeroVector;
    FRotator Angles = FRotator::ZeroRotator;
    double Yaw = -90, Pitch = -14, Orbit = 0, Tilt = 0, Arm = 480, LockBlend = 0;
    bool Locked = false;
    bool LeadDodge = false;
    double LeadDuration = 0, LeadYaw = 0;
    void Look(const FInput& In, FVector ToTarget, double Dt);
    void Update(FVector Player, FVector Target, double Dt, double Trauma, double Time, double Shoulder, bool Dodging = false);
};

enum class EChainBreak : uint8 { None, Expired, Action, Miss };

struct FCue
{
    FName Kind;
    EMove Move;
    int32 Round, Id;
    double Clock, Real, Qi, Regen, Range;
    FVector Player, Target, Facing;
    int32 Hits, Damage;
    EChainBreak Cause = EChainBreak::None;
};

// Visual selection at the start of a single swing. Indices are not hit ranges.
struct FPunchFit
{
    static constexpr int Distances[] = {66,82,95,108,112};
    FVector End = FVector::ZeroVector;
    double Distance = 0, Weight = 0;
    int Low = INDEX_NONE, ArcLow = 0;
    bool Eligible() const { return Low!=INDEX_NONE; }
};

struct FGuide
{
    ELesson Step = ELesson::Approach;
    int32 Punches = 0;
    bool RetreatBlocked = false, ApproachBlocked = false;
    double BlockedWalkSeconds=0;
    int Bypass=0;
    double LessonDistance = 140;
    bool Walked = false, Turned = false, Dodged = false;
    FString Hint;
    FName HintEvent;
    EMove RejectedMove = EMove::Idle;
    EChainBreak Reason = EChainBreak::None;
    double Until = 0, InterruptedAt = -1;
    void OnCue(const FCue& Cue);
    void Observe(double Distance, bool Walk, bool Turn, double Now);
    void Prompt(const TCHAR* Text, double Now, FName Event=NAME_None);
};

// Single owner of combat time. Inputs are edges except the two movement axes.
// Events snapshot impact coordinates before spending any remaining frame time.
enum class EDodgeDir : uint8 { Forward, Back, Left, Right };

struct FLoop
{
    bool ReadHillCourt(const FString& Context=TEXT("test"));
    FRules Rules{};
    FView Camera;
    FGuide Guide;
    FPunchFit PunchFit;
    // Optional PM-28 geometry. Constructed once, immutable across resets.
    TSharedPtr<const class FContactGeometry> FistGeometry;
    uint8 EndParts = 0, SweptParts = 0;
    bool SectorPass = false;
    double FitBias = 0, OrbitLimit = 0;
    FVector P = FVector(0,350,0), T = FVector(0,-200,0), Facing = FVector(0,-1,0);
    EDodgeDir DodgeDir = EDodgeDir::Forward;
    double DodgeBlockedAt = -1, SettleAt = -1;
    bool MotionC3 = false;
    // Read by presentation only. Resolve remains the sole gameplay advance.
    double FootTravel = 0;
    double DodgeStarted = 0, DodgeRoom = 0, AnticipateStop = -1;
    bool DodgePlanted = false, DodgePushed = false;
    FVector DodgeOrigin = FVector::ZeroVector;
    FVector DodgeAxis = FVector::ZeroVector;
    // P and T remain planar for every sweep. The capsule and mesh follow Feet().
    double Height = 0, VerticalSpeed = 0, AirTime = 0, LandedAt = -1;
    bool Airborne = false, AirAttack = false;
    // Test intervals until TA supplies contact marks relative to the foot plane.
    FVector2D FistBand[3] = {{100,120},{100,120},{100,120}};
    FVector Feet() const { return P+FVector(0,0,Height); }
    void AdvanceFlight(double Slice);
    EMove Move = EMove::Idle, Buffer = EMove::Idle;
    EStage Stage = EStage::Ready;
    double Real = 0, Clock = 0, Elapsed = 0, Started = 0, Stop = 0, Trauma = 0;
    double Qi = 0, Regen = 0, PullCD = 0, BurstCD = 0, DodgeCD = 0;
    double BufferedUntil = -1, ChainUntil = -1, PunchUntil = -1;
    double Shoulder = 45, FistReach = 110, StopDistance = 66;
    int32 Round = 0, Id = 0, Hits = 0, Damage = 0, Chains = 0, LastPunch = 0;
    bool Connected = false, Following = false, Walking = false;
    TArray<FCue, TInlineAllocator<12>> Events;
    bool Initialize(FString& Error);
    void Reset();
    bool CanDodge() const;
    void Advance(const FInput& In, double Dt);
    double Distance() const { return (T-P).Size2D(); }
    bool Invulnerable() const { return Stage==EStage::Dodge && Elapsed<Rules.Invulnerability; }
    bool Perfect() const { return Stage==EStage::Dodge && Elapsed<Rules.Perfect; }
    const FStrike& Spec() const;
    int32 PunchIndex() const;
    FVector Aim() const;
    FPunchFit PredictPunch() const;
    EPullPath PullPath(FVector Axis,bool CheckTravel) const;
    bool InReach(const FStrike& Action) const;
private:
    void Emit(FName Kind, EChainBreak Cause = EChainBreak::None);
    void CancelChain(EChainBreak Cause = EChainBreak::Action);
    void Start(EMove Next, FVector Direction);
    void Resolve();
    void Hit();
    void Miss(FName Reason);
    double Gate() const;
    double PhaseEnd() const;
    void Transition();
    bool OrbitTarget(double Arc);
    bool Slide(FVector Delta, bool AllowSlide, bool Brake = false);
};
}
