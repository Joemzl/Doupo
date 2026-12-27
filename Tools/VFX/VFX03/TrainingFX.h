#pragma once

// Pure event adapter for CL-12. No UE types, timers, hit tests or camera side effects.
namespace Doupo::VFX03
{
enum class Cue { PullWindup, PullStart, Arrive, Blocked, Miss, Interrupt, HitPunch1,
    HitPunch2, HitPunch3, HitPull, HitBurst, JumpTakeoff, Land, BackstepPush, BackstepPlant };
enum Slot : unsigned { Qi, Pull, Impact, Punch, Palm, Step, Thread, Wave, Count };
inline constexpr const char* Names[Count] = {
    "NS_Qi","NS_Pull","NS_Impact","NS_Punch","NS_Palm","NS_Step","M_PullThread","M_GroundWave"
};
inline constexpr double Seconds[Count] = {.180,.103,.210,.125,.090,.145,0,.240};
constexpr unsigned Bit(Slot S) { return 1u << S; }
struct Change
{
    unsigned Stop = 0, Start = 0; // Stop first. Start always resets that slot.
    float Strength = 1.f; // applied only to the Niagara spawn, never to collision
};
class Router
{
    unsigned long long Round = 0, Last[2]{};
    unsigned Seen[2]{};
    unsigned Live = 0;
    double Until[Count]{};
public:
    // Caller assigns a new, strictly increasing round token on reset. Disconnect on EndPlay.
    Change Reset(unsigned long long NewRound)
    {
        if (NewRound <= Round) return {};
        Round = NewRound;
        Last[0] = Last[1] = Seen[0] = Seen[1] = Live = 0;
        return {(1u << Count)-1, 0};
    }
    Change Event(unsigned long long Token, unsigned long long Id, double Clock, Cue C)
    {
        // CL-12 issues several cues with one action id. Jump and landing can span an attack.
        const unsigned Stream = (C==Cue::JumpTakeoff || C==Cue::Land) ? 1 : 0;
        const unsigned Mask = 1u << static_cast<unsigned>(C);
        if (!Round || Round != Token || !Id || Id < Last[Stream]) return {};
        if (Id > Last[Stream]) { Last[Stream] = Id; Seen[Stream] = 0; }
        if (Seen[Stream] & Mask) return {};
        Seen[Stream] |= Mask;
        constexpr unsigned Cast = Bit(Qi)|Bit(Pull)|Bit(Thread);
        Change D;
        switch (C)
        {
            case Cue::PullWindup: D = {Cast,Bit(Qi)}; break;
            case Cue::PullStart: D = {Bit(Qi),Bit(Pull)|Bit(Thread)}; break;
            case Cue::Arrive: case Cue::Blocked: case Cue::Miss: D.Stop = Cast; break;
            case Cue::Interrupt: D.Stop = (1u << Count)-1; break;
            case Cue::HitPunch1: D = {0,Bit(Punch),.84f}; break;
            case Cue::HitPunch2: D = {0,Bit(Punch),.94f}; break;
            case Cue::HitPunch3: D = {0,Bit(Punch)}; break;
            case Cue::HitPull: D = {Cast,Bit(Palm)}; break;
            case Cue::HitBurst: D = {Cast,Bit(Impact)|Bit(Wave)}; break;
            case Cue::JumpTakeoff: D = {0,Bit(Step),.55f}; break;
            case Cue::Land: D = {0,Bit(Step)}; break;
            case Cue::BackstepPush: D = {0,Bit(Step),.76f}; break;
            case Cue::BackstepPlant: D = {0,Bit(Step),.63f}; break;
        }
        Live = (Live & ~D.Stop) | D.Start;
        for (unsigned I=0; I<Count; ++I)
            if (D.Start & (1u<<I)) Until[I] = Clock + Seconds[I];
        return D;
    }
    // After events for this frame. Travel ends on actual arrival, not particle death.
    Change Tick(double Clock, bool Travelling)
    {
        unsigned Stop = Travelling ? 0 : Bit(Thread)|Bit(Pull);
        for (unsigned I=0; I<Count; ++I)
            if (I != Thread && Clock >= Until[I]) Stop |= 1u<<I;
        Stop &= Live;
        Live &= ~Stop;
        return {Stop,0};
    }
    unsigned Active() const { return Live; }
};
}
