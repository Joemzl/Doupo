#include "BurstPalm.h"
#include <initializer_list>
using namespace Doupo::VFX03;
#define CHECK(expr) do { if (!(expr)) return __LINE__; } while(0)
int main()
{
    for (unsigned fps : {30u,60u})
    {
        Router router;
        BurstPalm effect;
        double p;
        router.Reset(1);
        CHECK(!effect.Start(router.Event(1,1,.32,Cue::HitPunch1),.32,60,80));
        CHECK(!effect.Start(router.Event(1,2,.384,Cue::HitPull),.384,60,80));
        auto empty=router.Event(1,3,.68,Cue::Miss);
        CHECK(!effect.Start(empty,.68,60,80) && !effect.Sample(.68,p));
        CHECK(!(router.Active() & (Bit(Impact)|Bit(Wave))));
        auto hit=router.Event(1,4,.9325,Cue::HitBurst);
        CHECK(hit.Start==(Bit(Impact)|Bit(Wave)));
        CHECK(effect.Start(hit,1.,60.765,77.));
        CHECK(!effect.Start(router.Event(1,4,.9325,Cue::HitBurst),1.01,60,80));
        CHECK(effect.Born==1. && effect.Gain==1. && effect.Span<47.);
        int frames=0;
        for (unsigned i=0;i<fps;++i)
            if (effect.Sample(1.+i/double(fps),p)) {CHECK(p>=0. && p<1.); ++frames;}
        CHECK(frames==(fps==30 ? 3 : 6));
        CHECK(effect.Start(router.Event(1,5,2.,Cue::HitBurst),2.,60.765,26.5));
        CHECK(effect.Gain<.51 && effect.Span<38.);
        effect.Stop(router.Event(1,6,2.01,Cue::Interrupt).Stop);
        CHECK(!effect.Sample(2.02,p));
        CHECK(effect.Start(router.Event(1,7,3.,Cue::HitBurst),3.,240.,200.));
        CHECK(effect.Span==52.);
        effect.Stop(router.Reset(2).Stop);
        CHECK(!effect.Sample(.01,p));
        CHECK(!effect.Start(router.Event(1,7,3.,Cue::HitBurst),3.,60.,70.));
        CHECK(!effect.Start(hit,1.,24.,100.) && !effect.Start(hit,1.,60.,12.));
        CHECK(effect.Start(hit,1.,60.,42.));
        CHECK(!effect.Sample(1.+BurstPalm::Life,p) && !effect.Sample(1.,p));
        CHECK(effect.Start(hit,2.,60.,42.));
        CHECK(!effect.Sample(0.,p));
        effect.Clear();
    }
}
