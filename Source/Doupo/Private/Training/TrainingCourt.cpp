#include "TrainingCourt.h"

namespace Doupo::Training
{
// ART-27 03116a6, absolute centimetres. Only the archived comparison undoes the approved shift.
double RockShift()
{
    static const double Shift = FParse::Param(FCommandLine::Get(),TEXT("M1Art27Original")) ? 0. : 40.;
    return Shift;
}

TConstArrayView<FRock> Rocks()
{
    static const double Y = RockShift()-40.;
    static const FRock Bounds[] = {
        {{-280,Y-315,56},{90,55,56},{{-370,Y-325},{-322,Y-370},{-235,Y-363},{-190,Y-305},{-235,Y-260},{-345,Y-271}}},
        {{-50,Y-390,82},{110,85,82},{{-160,Y-400},{-109,Y-475},{10,Y-448},{60,Y-355},{-33,Y-305},{-135,Y-324}}},
        {{260,Y-325,44},{90,65,44},{{170,Y-337},{238,Y-390},{309,Y-378},{350,Y-305},{308,Y-260},{199,Y-269}}}
    };
    return Bounds;
}

double FRock::Clearance(FVector Point) const
{
    const FVector2D P(Point);
    bool Inside = true;
    double Best = UE_DOUBLE_BIG_NUMBER;
    for (int I=0; I<6; ++I)
    {
        const FVector2D E = Hull[(I+1)%6]-Hull[I], D = P-Hull[I];
        Inside &= (E ^ D)>=0;
        Best = FMath::Min(Best,(D-E*FMath::Clamp((D|E)/E.SizeSquared(),0.,1.)).SizeSquared());
    }
    return Inside ? -FMath::Sqrt(Best) : FMath::Sqrt(Best);
}

double SweepRocks(FVector Origin, FVector Delta, double Radius, FVector* Normal, bool Camera)
{
    double Result = 1;
    const FVector2D D(Delta);
    for (const FRock& R : Rocks())
    {
        // Clip the interval against the prism caps first. At the cap the
        // camera may already be over the hull. Player/target stay planar.
        double Begin = 0, End = Result;
        if (Camera)
        {
            const double Low = -Radius, High = R.Center.Z*2+Radius;
            if (FMath::Abs(Delta.Z)<1.e-9)
            {
                if (Origin.Z<Low || Origin.Z>High) continue;
            }
            else
            {
                const double A = (Low-Origin.Z)/Delta.Z, B = (High-Origin.Z)/Delta.Z;
                Begin = FMath::Max(0.,FMath::Min(A,B));
                End = FMath::Min(End,FMath::Max(A,B));
                if (Begin>=End) continue;
            }
        }
        const FVector Start = Origin+Begin*Delta;
        const FVector2D P(Start);
        const double Speed2 = D.SizeSquared();
        if ((Camera || Radius>40.) && R.Clearance(Start)<Radius)
        {
            Result = Begin;
            continue;
        }
        if (Speed2<1.e-16) continue;
        // Minkowski sum of each segment with a disc. Use finite strips and
        // circular corner caps, so the narrow C/R route has no square ears.
        auto Accept = [&](double Time, FVector2D N)
        {
            if (Time>=-1.e-8 && Begin+Time<End && Begin+Time<Result)
            {
                Result = Begin+FMath::Max(0.,Time);
                if (Normal) *Normal = FVector(N,0);
            }
        };
        for (int I=0; I<6; ++I)
        {
            const FVector2D A = R.Hull[I], Edge = R.Hull[(I+1)%6]-A;
            const FVector2D N = FVector2D(Edge.Y,-Edge.X).GetSafeNormal();
            const FVector2D V = P-A;
            const double Speed = -(D|N), Gap = (V|N)-Radius;
            if (Speed>1.e-9 && Gap>=-1.e-7)
            {
                const double Time = FMath::Max(0.,Gap)/Speed;
                const double U = (V+D*Time)|Edge;
                if (U>=-1.e-7 && U<=Edge.SizeSquared()+1.e-7) Accept(Time,N);
            }
            const double B = V|D;
            const double Disc = B*B-Speed2*(V.SizeSquared()-Radius*Radius);
            if (Radius>0 && B<0 && Disc>1.e-8)
            {
                const double Time = (-B-FMath::Sqrt(Disc))/Speed2;
                Accept(Time,(V+D*Time).GetSafeNormal());
            }
        }
    }
    return Result;
}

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
        const double Error=FMath::FindDeltaAngleDegrees(Yaw,ToTarget.Rotation().Yaw+Orbit);
        // At 66 cm the old chase delay almost cancelled the entire shoulder
        // angle on a right orbit. Preserve the old turn for large corrections.
        const double Close=Framing.Legacy ? 0. : (1.-FMath::SmoothStep(75.,145.,ToTarget.Size2D()))*
            (1.-FMath::SmoothStep(12.,35.,FMath::Abs(Error)))*LockBlend;
        Yaw += Error*Smooth(8.+32.*Close,Dt);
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
    // Keep the approved side angle at 170 cm and beyond. Reserve room
    // for both boots before takeoff, so Ctrl itself never turns the lens.
    const double Clearance=(1.-FMath::SmoothStep(68.,130.,ToTarget.Size2D()))*LockBlend;
    const double Trial=1.-FMath::SmoothStep(Framing.Full,Framing.FadeEnd,ToTarget.Size2D());
    const double Extra=Framing.ConfiguredLens || Framing.CloseTrial ?
        Trial*(FMath::Lerp(Framing.NearFree,Framing.NearLock,LockBlend)-Framing.CloseAngle) : 24.*Clearance;
    const double Goal = FMath::Lerp(Framing.FarAngle,Framing.CloseAngle+Extra,Close*Weight);
    SideAngle = FMath::Lerp(SideAngle,Goal,Smooth(4.,Dt));
    // Fixed study cameras only. Keep the steering yaw, sweep, shoulder,
    // boom length, pitch, action and damage identical between capture sets.
    const double StaticYaw=Locked ? Framing.StaticTest : Framing.StaticTest==60 ? 45. : 50.;
    double OpticalYaw = Yaw-(Framing.Legacy ? 0. : Framing.StaticTest ? StaticYaw : SideAngle);
    if (LeadDodge && Dt>0.)
    {
        // Spread the turn over the known diagonal sweep. Once the feet stop,
        // only approach the live view. The control axis is unchanged.
        LeadDuration+=Dt;
        // Hand off gradually. The control yaw may still be behind the lens
        // at foot plant; snapping to it causes a one-frame reversal.
        const double Lead=Locked ? 1.-FMath::SmoothStep(.28,.60,LeadDuration) : 0.;
        const double Bearing=Dodging ? LeadYaw : ToTarget.Rotation().Yaw;
        const double GoalYaw=OpticalYaw+Lead*FMath::FindDeltaAngleDegrees(OpticalYaw,Bearing+Orbit-SideAngle);
        const double DeltaYaw=FMath::FindDeltaAngleDegrees(Angles.Yaw,GoalYaw);
        const double Rate=FMath::Lerp(48.,Framing.Chase,FMath::SmoothStep(0.,.09,LeadDuration));
        const double Change=FMath::Clamp(DeltaYaw*(FMath::Lerp(1.,Smooth(11.,Dt),Lead)),-Rate*Dt,Rate*Dt);
        OpticalYaw=Angles.Yaw+Change;
        if (Lead<=0 && FMath::Abs(DeltaYaw-Change)<.001) LeadDodge=false;
    }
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
    // Probe the nominal eye rather than the corrected one to avoid toggling
    // the boom in and out while the character stands behind a low ledge.
    const FVector Hip=Player+FVector(0,0,82.);
    const bool Cover=(Framing.ConfiguredLens || Framing.ProbeHips) && SweepRocks(Hip,Anchor+Offset-R.Vector()*Desired-Hip,12.,nullptr,true)<1.;
    const double Limit = Framing.Legacy ? Safe : FMath::Clamp(Safe,FMath::Min(265.,Desired),Cover ? FMath::Min(295.,Desired) : Desired);
    Arm = Framing.Legacy ? FMath::Min(Limit,FMath::Lerp(Arm,Desired,Smooth(6,Dt))) :
        (Dt<=0 ? Limit : FMath::Lerp(Arm,Limit,Smooth(6.,Dt)));
    const FVector OpticPivot = Framing.Legacy ? Pivot : Anchor+Offset;
    Eye = OpticPivot-R.Vector()*Arm;
    Angles = R;
    if (!Framing.Legacy)
    {
        double Required = 0;
        const FVector Boom = Eye-Anchor;
        if (SweepRocks(Anchor,Boom,25,nullptr,true)<1 || (Probe<1 && Safe<Arm))
        {
            // 164 is the highest of the three blocking rocks. Keep an extra
            // 25 cm probe radius and 15 cm clearance along the raised section.
            Required = FMath::Max(0.,204.-FMath::Min(Eye.Z,Anchor.Z));
            Required += 85.*(1.-FMath::Clamp(Safe/Arm,0.,1.));
        }
        if (Cover) Required=FMath::Max(Required,130.);
        // Ease into cover as well as out. Never interpolate the camera centre
        // into a solid, even on a sudden orbit or a backwards dodge.
        double Floor = 0;
        for (const FRock& Rock : Rocks())
        {
            const FVector D = (Eye-Rock.Center).GetAbs()-Rock.Extent;
            const double WeightNear = 1.-FMath::SmoothStep(20.,110.,FMath::Max(D.X,D.Y));
            Floor = FMath::Max(Floor,(Rock.Center.Z+Rock.Extent.Z+25.-Eye.Z)*WeightNear);
        }
        Rise = FMath::Max(Floor,Dt<=0 ? Required : FMath::Lerp(Rise,Required,Smooth(Required>Rise ? 10 : 6,Dt)));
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
