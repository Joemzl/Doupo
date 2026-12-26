#pragma once
#include "Training/TrainingLoop.h"

namespace Doupo::Training
{
double SweepRocks(FVector Origin, FVector Delta, double Radius, FVector* Normal = nullptr, bool Camera = false);
}
