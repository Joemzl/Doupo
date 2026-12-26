#include "TrainingCourt.h"

namespace Doupo::Training
{
TConstArrayView<FRock> Rocks()
{
    // ENV01 bounds in centimetres. The visual sublevel never decides movement.
    static const FRock Bounds[] = {
        {{-265,-330,50.625}, {103.71,74.35,50.625}},
        {{-60,-430,83.49}, {121.26,98.13,83.49}},
        {{245,-380,38.895}, {105.29,103.13,38.895}}
    };
    return Bounds;
}

double SweepRocks(FVector Origin, FVector Delta, double Radius, FVector* Normal, bool Camera)
{
    double Result = 1;
    for (const FRock& R : Rocks())
    {
        FVector Local = Origin-R.Center, Half = R.Extent + FVector(Radius);
        double Enter = -1.e30, Exit = 1;
        FVector Face = FVector::ZeroVector;
        for (int Axis=0; Axis<(Camera ? 3 : 2); ++Axis)
        {
            if (FMath::Abs(Delta[Axis]) < 1.e-9)
            {
                if (FMath::Abs(Local[Axis]) >= Half[Axis]) { Exit = -1; break; }
                continue;
            }
            const double Sign = FMath::Sign(Delta[Axis]);
            const double Near = (-Sign*Half[Axis]-Local[Axis])/Delta[Axis];
            if (Near > Enter)
            {
                Face = FVector::ZeroVector;
                Face[Axis] = -Sign;
                Enter = Near;
            }
            Exit = FMath::Min(Exit,(Sign*Half[Axis]-Local[Axis])/Delta[Axis]);
        }
        if (Exit > 1.e-8 && Enter < Exit && Enter < Result)
        {
            Result = FMath::Max(0.,Enter);
            if (Normal) *Normal = Face;
        }
    }
    return Result;
}

bool FLoop::Slide(FVector Delta, bool AllowSlide)
{
    const FVector Before = P;
    for (int Iter=0; Iter<3 && Delta.SizeSquared()>1.e-10; ++Iter)
    {
        FVector N;
        double Fraction = SweepRocks(P,Delta,Rules.Radius,&N);
        const FVector Relative = P-T;
        const double D = Relative | Delta;
        const double Square = Delta.SizeSquared();
        const double Body = Rules.Radius+26;
        const double Disc = D*D-Square*(Relative.SizeSquared()-Body*Body);
        if (D<0 && Disc>0)
        {
            const double Contact = FMath::Max(0.,(-D-FMath::Sqrt(Disc))/Square);
            if (Contact<Fraction)
            {
                Fraction = Contact;
                N = (Relative+Delta*Contact).GetSafeNormal();
            }
        }
        const double Radius = 600-Rules.Radius;
        if ((P+Delta*Fraction).SizeSquared()>Radius*Radius)
        {
            const double B = P | Delta;
            Fraction = FMath::Max(0.,(FMath::Sqrt(FMath::Max(0.,B*B+Square*(Radius*Radius-P.SizeSquared())))-B)/Square);
            N = -(P+Delta*Fraction).GetSafeNormal();
        }
        P += Delta*Fraction;
        if (!AllowSlide || Fraction>=1) break;
        Delta = FVector::VectorPlaneProject(Delta*(1-Fraction),N);
        // Project a tangential walking step back onto the court.
        if ((P+Delta).SizeSquared()>Radius*Radius)
            Delta = (P+Delta).GetSafeNormal()*Radius-P;
    }
    return !P.Equals(Before,1.e-6);
}

static double Smooth(double Rate, double Dt)
{
    return 1-FMath::Exp(-Rate*FMath::Min(.05,Dt));
}

void FView::Look(const FInput& In, FVector ToTarget, double Dt)
{
    if (In.Lock) { Locked = !Locked; Orbit = Tilt = 0; }
    if (Locked)
    {
        Orbit = FMath::Clamp(Orbit+In.Yaw*.45,-35.,35.);
        Tilt = FMath::Clamp(Tilt+In.Pitch*.35,-18.,18.);
        Yaw += FMath::FindDeltaAngleDegrees(Yaw,ToTarget.Rotation().Yaw+Orbit)*Smooth(8,Dt);
        Pitch = FMath::Lerp(Pitch,(Framing.Legacy ? -14. : Framing.BasePitch)+Tilt,Smooth(6,Dt));
    }
    else
    {
        Yaw += In.Yaw;
        Pitch = FMath::Clamp(Pitch+In.Pitch,-62.,14.);
    }
    Yaw = FRotator::NormalizeAxis(Yaw);
    LockBlend = FMath::Lerp(LockBlend,Locked ? 1. : 0.,Smooth(8,Dt));
}

void FView::Update(FVector Player, FVector Target, double Dt, double Trauma, double Time, double Shoulder)
{
    Follow = FMath::Lerp(Follow,Player,Smooth(14,Dt));
    // The framing orbit only affects presentation. Keep input, attacks and lock-on
    // in the control yaw basis, even when the lens looks across both subjects.
    const FVector ToTarget = Target-Player;
    const double Front = FRotator(0,Yaw,0).Vector() | ToTarget.GetSafeNormal();
    const double Close = 1.-FMath::SmoothStep(115.,490.,ToTarget.Size2D());
    const double Weight = FMath::SmoothStep(.36,.88,Front);
    const double Goal = FMath::Lerp(Framing.FarAngle,Framing.CloseAngle,Close*Weight);
    SideAngle = FMath::Lerp(SideAngle,Goal,Smooth(4.,Dt));
    const double OpticalYaw = Yaw-(Framing.Legacy ? 0. : SideAngle);
    const FRotator R(Pitch,OpticalYaw,0);
    const FVector Right = FRotator(0,OpticalYaw+90,0).Vector();
    const FVector Anchor = Player+FVector(0,0,Framing.Legacy ? 170. : Framing.Height);
    const FVector Offset = Follow-Player+Right*Shoulder;
    const FVector Pivot = Anchor+Offset*SweepRocks(Anchor,Offset,25,nullptr,true);
    const double Desired = Framing.Legacy ? FMath::Lerp(480.,580.,LockBlend) : FMath::Lerp(Framing.FreeArm,Framing.LockArm,LockBlend);
    const double Probe = SweepRocks(Pivot,-R.Vector()*Desired,25,nullptr,true);
    const double Safe = Probe<1 ? FMath::Max(0.,Desired*Probe-15) : Desired;
    Arm = FMath::Min(Safe,FMath::Lerp(Arm,Desired,Smooth(6,Dt)));
    Eye = Pivot-R.Vector()*Arm;
    if (!Framing.Legacy && Safe<Desired)
    {
        // At the rear rocks, raise the line of sight before a short boom
        // would put the camera inside the actor. Test the full lifted path.
        const double Lift = FMath::Clamp(1.-Safe/Desired,0.,1.);
        const FVector Alternate = Pivot-R.Vector()*Desired+FVector(0,0,350*Lift);
        const double Clear = SweepRocks(Anchor,Alternate-Anchor,25,nullptr,true);
        if (Clear>=1 && Alternate.Z>Anchor.Z)
        {
            Eye = Alternate;
            Arm = Desired;
        }
    }
    const FRotator LookAt = (Target+FVector(0,0,100)-Eye).Rotation();
    Angles = R;
    if (!Framing.Legacy && Eye.Z>Pivot.Z-R.Vector().Z*Arm+1)
        Angles.Pitch = (Pivot-Eye).Rotation().Pitch;
    if (Framing.Legacy)
    {
        Angles.Yaw += FMath::FindDeltaAngleDegrees(Yaw,LookAt.Yaw)*LockBlend;
        Angles.Pitch += (LookAt.Pitch-Pitch)*LockBlend;
    }
    const double A = Trauma*Trauma, Phase = 32*Time;
    Eye += A*(Right*30*FMath::Sin(Phase*1.7)+FVector::UpVector*24*FMath::Sin(Phase*2.3));
    Angles.Roll = A*FMath::RadiansToDegrees(.022)*FMath::Sin(Phase*2.9);
}
}
