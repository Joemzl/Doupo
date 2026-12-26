#pragma once
#include "Training/TrainingLoop.h"

namespace Doupo::Training
{
// Discrete presses occur on the first frame at or after each timestamp.
// No command alters the simulation directly.
inline FInput Replay(double Time, double Delta)
{
    const auto At = [=](double S) { return Time+1.e-5>=S && Time-Delta+1.e-5<S; };
    FInput In;
    if (At(.75)) In.Yaw = 2;
    if (At(1.1)) In.Yaw = -2;
    if (Time+1.e-5>=1.4 && Time+1.e-5<2.1) In.Forward = 1;
    In.Lock = At(2.25);
    if (At(2.65) || At(3.22) || At(3.8)) In.Attack = EMove::Punch1;
    if (At(4.6)) { In.Dodge = true; In.Forward = -1; }
    if (At(5.5)) In.Attack = EMove::Pull;
    if (At(5.86)) In.Attack = EMove::Burst;
    In.Reset = At(7.6);
    In.Mode = At(8);
    for (int I=0; I<3; ++I)
    {
        const double Base = 8.5+I*2.2;
        In.Reset |= At(Base);
        if (At(Base+.4)) In.Attack = EMove::Pull;
        if (At(Base+.74)) In.Attack = EMove::Burst;
    }
    return In;
}
}
