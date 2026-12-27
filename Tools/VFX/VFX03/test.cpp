#include <initializer_list>
#include "TrainingFX.h"
using namespace Doupo::VFX03;
#define CHECK(x) do { if (!(x)) return __LINE__; } while(0)
int main()
{
    Router R;
    constexpr unsigned All = (1u<<Count)-1;
    CHECK(!R.Event(1,1,0,Cue::HitPunch1).Start);
    for (unsigned Fps : {30u,60u})
    {
        for (unsigned N=1; N<=3; ++N)
        {
            unsigned Token=Fps+N;
            CHECK(R.Reset(Token).Stop==All && !R.Active());
            CHECK(!R.Event(Token-1,99,0,Cue::HitBurst).Start);
            CHECK(R.Event(Token,1,0,Cue::PullWindup).Start==Bit(Qi));
            CHECK(!R.Event(Token,1,.03,Cue::PullWindup).Start);
            R.Event(Token,2,.18,Cue::PullStart);
            CHECK(R.Active()==(Bit(Pull)|Bit(Thread)));
            R.Tick(.28301,true);
            CHECK(R.Active()==Bit(Thread));
            R.Event(Token,3,.283125,Cue::Arrive);
            CHECK(!R.Active());
            R.Event(Token,4,.283125,Cue::HitPull);
            CHECK(R.Active()==Bit(Palm));
            R.Tick(.383125,false);
            CHECK(!R.Active());
            R.Event(Token,5,.663125,Cue::HitBurst);
            CHECK(R.Active()==(Bit(Impact)|Bit(Wave)));
            for (unsigned F=1; F<=Fps; ++F) R.Tick(.663125+double(F)/Fps,false);
            CHECK(!R.Active());
        }
    }
    R.Reset(70);
    unsigned Id=0;
    for (Cue C : {Cue::HitPunch1,Cue::HitPunch2,Cue::HitPunch3})
    {
        CHECK(R.Event(70,++Id,0,C).Start==Bit(Punch));
        CHECK(R.Tick(.126,false).Stop==Bit(Punch));
    }
    for (Cue C : {Cue::Miss,Cue::Blocked,Cue::Interrupt})
    {
        R.Event(70,++Id,0,Cue::PullStart);
        CHECK(!R.Event(70,++Id,.001,C).Start && !R.Active());
    }
    R.Event(70,++Id,0,Cue::PullWindup);
    R.Event(70,++Id,.18,Cue::HitPull);
    CHECK(R.Active()==Bit(Palm));
    R.Event(70,++Id,.20,Cue::HitBurst);
    R.Reset(71);
    CHECK(!R.Active() && !R.Event(70,++Id,.21,Cue::HitBurst).Start);
    R.Event(71,1,0,Cue::PullStart);
    R.Event(71,2,.04,Cue::Land);
    CHECK(R.Active()==(Bit(Step)|Bit(Pull)|Bit(Thread)));
    R.Tick(.05,false);
    CHECK(R.Active()==Bit(Step));
    for (Cue C : {Cue::JumpTakeoff,Cue::BackstepPush,Cue::BackstepPlant})
        CHECK(R.Event(71,++Id,.1,C).Start==Bit(Step));
    CHECK(R.Reset(72).Stop==All && !R.Active());
    // A single CL-12 action can carry Windup, Travel, Arrive and Hit.
    R.Event(72,1,0,Cue::JumpTakeoff);
    R.Event(72,2,.01,Cue::PullWindup);
    R.Event(72,2,.19,Cue::PullStart);
    CHECK(R.Active() & Bit(Thread));
    CHECK(!R.Event(72,2,.2,Cue::PullWindup).Start);
    CHECK(!R.Event(72,2,.2,Cue::PullStart).Start);
    CHECK(!R.Tick(.205,true).Stop || (R.Active() & Bit(Thread)));
    CHECK(R.Event(72,1,.21,Cue::Land).Start==Bit(Step));
    CHECK(R.Event(72,2,.22,Cue::Blocked).Stop & Bit(Thread));
    CHECK(!R.Event(72,2,.23,Cue::PullStart).Start);
    CHECK(!R.Event(72,1,.24,Cue::HitBurst).Start);
    for (unsigned J=0; J<8; ++J)
    {
        const Cue Samples[] = {Cue::PullWindup,Cue::PullStart,Cue::HitBurst,Cue::HitPunch3,
                               Cue::HitPull,Cue::JumpTakeoff,Cue::BackstepPush,Cue::Land};
        R.Event(72+J,10,0,Samples[J]);
        CHECK(R.Active());
        CHECK(R.Reset(73+J).Stop==All && !R.Active());
        CHECK(!R.Event(72+J,10,0,Samples[J]).Start);
    }
    return 0;
}
