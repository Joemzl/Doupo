#pragma once
#include "Training/TrainingLoop.h"

namespace Doupo::Training
{
// An optional capture pass, driven solely through the same movement and combat inputs.
// Time intervals are integrated at both ends so the orbit is identical at 30 and 60 Hz.
inline FInput TourInput(double Time, double Delta)
{
    const auto At = [=](double S) { return Time+1.e-5>=S && Time-Delta+1.e-5<S; };
    const auto Turn = [=](double From, double To)
    {
        return FMath::SmoothStep(From,To,Time+Delta)-FMath::SmoothStep(From,To,Time);
    };
    FInput In;
    const double First = Turn(.75,3.9), Second = Turn(4.85,7.75);
    In.Yaw = First*184+Second*176;
    In.Pitch = (First-Second)*6;
    if (Time+1.e-5>=8 && Time+1.e-5<8.7) In.Forward = 1;
    In.Lock = At(8.9);
    if (At(9.6) || At(10.19) || At(10.82)) In.Attack = EMove::Punch1;
    if (At(12.2)) { In.Dodge = true; In.Forward = -1; }
    if (At(13.25) || At(18.15)) In.Attack = EMove::Pull;
    if (At(14.16) || At(18.95)) In.Attack = EMove::Burst;
    In.Mode = At(16.6);
    In.Reset = At(17);
    return In;
}

// Discrete presses occur on the first frame at or after each timestamp.
// No command alters the simulation directly.
inline FInput Replay(double Time, double Delta)
{
    static const bool Tour = FParse::Param(FCommandLine::Get(),TEXT("M1Tour")) &&
        FParse::Param(FCommandLine::Get(),TEXT("M1Replay"));
    if (Tour) return TourInput(Time,Delta);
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
