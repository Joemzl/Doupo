#pragma once
#include "../TrainingFX.h"

// Pure follower. Call with the existing router result; never manufacture another hit.
namespace Doupo::VFX03
{
struct BurstPalm
{
    double Born = -1., Span = 0., Gain = 0.;
    static constexpr double Life = .090;
    void Clear() { Born = -1.; Span = Gain = 0.; }
    // Call after StopSlots. Width-normalized projected wrist-to-impact gap in pixels.
    bool Start(const Change& D, double Now, double Distance, double Pixels)
    {
        if (!(D.Start & Bit(Impact))) return false;
        Clear();
        if (!(Now >= 0. && Distance > 24. && Pixels > 12.)) return false;
        double W = (Pixels-12.)/44.;
        if (W>1.) W=1.;
        Span = (Distance<66. ? Distance-14. : 52.)*(.70+.30*W);
        Gain = .24+.76*W;
        Born = Now;
        return true;
    }
    // Feed StopSlots including router expiry/interrupt. Reset and EndPlay also call Clear.
    void Stop(unsigned Mask) { if (Mask & Bit(Impact)) Clear(); }
    bool Sample(double Now, double& Phase)
    {
        Phase = 0.;
        if (Born < 0. || !(Now >= Born && Now < Born+Life))
        {
            Clear();
            return false;
        }
        Phase = (Now-Born)/Life;
        return true;
    }
};
}
