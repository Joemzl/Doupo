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

// Straight tangents drift away from the target by a frame-rate-dependent
// amount. Use a true arc for unobstructed locked strafes, falling back to the
// regular sweep wherever the chord or its sagitta might touch a solid.
bool FLoop::OrbitTarget(double Arc)
{
    const double Radius = Distance();
    if (Radius<StopDistance-.001 || FMath::Abs(Arc)>Radius*.5 || FMath::IsNearlyZero(Arc)) return false;
    const double Angle = -Arc/Radius;
    const FVector End = T+(P-T).RotateAngleAxis(FMath::RadiansToDegrees(Angle),FVector::UpVector);
    const double Sagitta = Radius*(1.-FMath::Cos(Angle*.5));
    if (FMath::Max(P.Size2D(),End.Size2D())+Sagitta>600.-Rules.Radius ||
        SweepRocks(P,End-P,Rules.Radius+Sagitta)<1) return false;
    P = End;
    return true;
}

bool FLoop::Slide(FVector Delta, bool AllowSlide, bool Brake)
{
    const FVector Before = P;
    for (int Iter=0; Iter<3 && Delta.SizeSquared()>1.e-16; ++Iter)
    {
        FVector N;
        bool AtTarget = false;
        double Fraction = SweepRocks(P,Delta,Rules.Radius,&N);
        const FVector Relative = P-T;
        const double D = Relative | Delta;
        const double Square = Delta.SizeSquared();
        // A walking stop is not a depenetration. Existing short gaps can only
        // hold, open or be exited sideways. The original body remains the floor.
        const double Body = FMath::Max(double(Rules.Radius)+26,StopDistance);
        const double Disc = D*D-Square*(Relative.SizeSquared()-Body*Body);
        if (D<0 && Disc>0)
        {
            const double Contact = FMath::Max(0.,(-D-FMath::Sqrt(Disc))/Square);
            if (Contact<Fraction)
            {
                Fraction = Contact;
                AtTarget = true;
                N = (Relative+Delta*Contact).GetSafeNormal();
            }
        }
        const double Radius = 600-Rules.Radius;
        if ((P+Delta*Fraction).SizeSquared()>Radius*Radius)
        {
            const double B = P | Delta;
            Fraction = FMath::Max(0.,(FMath::Sqrt(FMath::Max(0.,B*B+Square*(Radius*Radius-P.SizeSquared())))-B)/Square);
            AtTarget = false;
            N = -(P+Delta*Fraction).GetSafeNormal();
        }
        P += Delta*Fraction;
        if (!AllowSlide || Fraction>=1) break;
        // A small mouse correction while holding W must not slowly orbit past
        // the post. Keep A/D, glancing approaches and all retreat directions.
        if (AtTarget && Brake && (N | Delta.GetSafeNormal())<-.80) break;
        Delta = FVector::VectorPlaneProject(Delta*(1-Fraction),N);
        // At the tangent between two circles, every straight chord can begin
        // inside one obstacle. Follow the rim only if the arc moves away from
        // the target, and expand rock probes by the arc-to-chord sagitta.
        if (P.Size()>=Radius-.001 && FMath::Abs(P.GetSafeNormal() | Delta.GetSafeNormal())<.001 &&
            (T | Delta)<=1.e-6 && !Delta.IsNearlyZero())
        {
            const double Angle = FMath::Min(.5,Delta.Size()/Radius);
            const double Sign = FMath::Sign((P ^ Delta).Z);
            const FVector Goal = P.RotateAngleAxis(Sign*FMath::RadiansToDegrees(Angle),FVector::UpVector);
            const double Sagitta = Radius*(1-FMath::Cos(Angle*.5));
            if ((Goal-T).Size()>=Body && SweepRocks(P,Goal-P,Rules.Radius+Sagitta)>=1)
            {
                P = Goal;
                break;
            }
        }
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

void FView::Update(FVector Player, FVector Target, double Dt, double Trauma, double Time, double Shoulder, bool Dodging)
{
    Follow = FMath::Lerp(Follow,Player,Smooth(14,Dt));
    if (Dodging) Follow = Player+(Follow-Player).GetClampedToMaxSize(30.);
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
    const FVector Anchor = Player+FVector(0,0,(Framing.Legacy ? 170. : Framing.Height)+Lift);
    const FVector Offset = Follow-Player+Right*Shoulder;
    const FVector Pivot = Anchor+Offset*SweepRocks(Anchor,Offset,25,nullptr,true);
    const double Desired = Framing.Legacy ? FMath::Lerp(480.,580.,LockBlend) : FMath::Lerp(Framing.FreeArm,Framing.LockArm,LockBlend);
    const double Probe = SweepRocks(Pivot,-R.Vector()*Desired,25,nullptr,true);
    const double Safe = Probe<1 ? FMath::Max(0.,Desired*Probe-15) : Desired;
    // The pivot can itself be obstructed when strafing alongside a rear rock.
    // Shorten and lift the boom above the cover if staying at the
    // pivot would obscure the pawn. Lower and extend on independent real clocks.
    const double Limit = Framing.Legacy ? Safe : FMath::Max(Safe,FMath::Min(265.,Desired));
    Arm = Framing.Legacy ? FMath::Min(Limit,FMath::Lerp(Arm,Desired,Smooth(6,Dt))) :
        FMath::Lerp(Arm,Limit,Smooth(Limit<Arm ? 12 : 6,Dt));
    const FVector OpticPivot = Framing.Legacy ? Pivot : Anchor+Offset;
    Eye = OpticPivot-R.Vector()*Arm;
    Angles = R;
    if (!Framing.Legacy)
    {
        double Required = 0;
        const FVector Boom = Eye-Anchor;
        if (SweepRocks(Anchor,Boom,25,nullptr,true)<1 || (Probe<1 && Safe<Arm))
        {
            // 167 is the highest of the three blocking rocks. Keep an extra
            // 25 cm probe radius and 15 cm clearance along the raised section.
            Required = FMath::Max(0.,207.-FMath::Min(Eye.Z,Anchor.Z));
            Required += 85.*(1.-FMath::Clamp(Safe/Arm,0.,1.));
        }
        // Ease into cover as well as out. Never interpolate the camera centre
        // into a solid, even on a sudden orbit or a backwards dodge.
        double Floor = 0;
        for (const FRock& Rock : Rocks())
        {
            const FVector D = (Eye-Rock.Center).GetAbs()-Rock.Extent;
            const double WeightNear = 1.-FMath::SmoothStep(20.,110.,FMath::Max(D.X,D.Y));
            Floor = FMath::Max(Floor,(Rock.Center.Z+Rock.Extent.Z+25.-Eye.Z)*WeightNear);
        }
        Rise = FMath::Max(Floor,FMath::Lerp(Rise,Required,Smooth(Required>Rise ? 10 : 6,Dt)));
        Eye.Z += Rise;
        if (Rise>0)
        {
            const double Headroom = 4.*FMath::SmoothStep(60.,160.,Rise)*Weight;
            Angles.Pitch = (OpticPivot-Eye).Rotation().Pitch+Headroom;
        }
    }
    const FRotator LookAt = (Target+FVector(0,0,100)-Eye).Rotation();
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
