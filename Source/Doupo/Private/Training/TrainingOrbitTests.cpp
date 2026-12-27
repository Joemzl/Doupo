#include "Training/TrainingLoop.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingOrbitControl,"Doupo.M1.CloseOrbit",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingOrbitControl::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    FLoop S;
    FString Error;
    S.Camera.Framing.Legacy=false;
    if (!S.Initialize(Error)) { AddError(Error); return false; }
    for (int Hz : {30,60,120})
    for (int Limit : {180,210})
    {
        const double Dt=1./Hz;
        S.OrbitLimit=Limit;
        auto Place=[&](double Distance)
        {
            S.Reset();
            S.Camera.Locked=true;
            S.P=S.T+FVector(0,Distance,0);
            S.Camera.Follow=S.P;
        };
        int ApproachFrame=0,ApproachSide=0;
        auto Play=[&](double Duration,FInput In)
        {
            while (Duration>1.e-9)
            {
                const double Step=FMath::Min(Dt,Duration);
                const bool WasBlocked=S.Guide.ApproachBlocked;
                S.Advance(In,Step);
                if (WasBlocked!=S.Guide.ApproachBlocked && ApproachSide)
                    UE_LOG(LogTemp,Display,TEXT("M1Advice hz=%d side=%d frame=%d visible=%d d=%.3f bypass=%d"),
                        Hz,ApproachSide,ApproachFrame,S.Guide.ApproachBlocked,S.Distance(),S.Guide.Bypass);
                ++ApproachFrame;
                Duration-=Step;
                In={In.Forward,In.Right};
            }
        };
        if (Limit==180)
        {
            for (int Sign : {1,-1})
            {
                S.Reset();
                ApproachSide=Sign;
                ApproachFrame=0;
                FInput Toggle,Strafe,Go,Lock;
                Toggle.Mode=true;
                Lock.Lock=true;
                Strafe.Right=Sign;
                Go.Forward=1;
                Play(Dt,Toggle);
                Play(2./3,Strafe);
                Play(7./6,Go);
                Play(Dt,Lock);
                Play(Dt,Toggle);
                Play(1.5,Go);
                const auto Stuck=S;
                Play(1.,Go);
                UE_LOG(LogTemp,Display,TEXT("M1Approach hz=%d side=%d p=(%.3f,%.3f) d=%.3f blocked=%d drift=%.4f"),
                    Hz,Sign,S.P.X,S.P.Y,S.Distance(),S.Guide.ApproachBlocked,(S.P-Stuck.P).Size2D());
                TestTrue(TEXT("blocked advance suggests side step"),S.Guide.ApproachBlocked && S.Camera.Locked);
                if (Sign==1) TestTrue(TEXT("right rock reproduction"),FMath::Abs(S.Distance()-396.58)<1.);
                TestTrue(TEXT("A is clear on both approaches"),S.Guide.Bypass==-1);
                if (Sign<0)
                {
                    Strafe.Right=1;
                    Play(.5,Strafe);
                    Play(.6,Go);
                    TestTrue(TEXT("blocked D cannot clear advice"),S.Guide.ApproachBlocked);
                }
                Strafe.Right=-1;
                Play(.5,Strafe);
                Play(1.5,Go);
                UE_LOG(LogTemp,Display,TEXT("M1ApproachExit hz=%d side=%d d=%.3f blocked=%d step=%d"),
                    Hz,Sign,S.Distance(),S.Guide.ApproachBlocked,int(S.Guide.Step));
                TestTrue(TEXT("detour clears bad approach"),!S.Guide.ApproachBlocked && S.Guide.Step==ELesson::Punch);
                ApproachSide=0;
                S=Stuck;
                Play(Dt,Toggle);
                TestFalse(TEXT("H clears blocked advice"),S.Guide.ApproachBlocked);
                S=Stuck;
                S.Reset();
                Play(.4,Go);
                TestFalse(TEXT("clear walk after F5"),S.Guide.ApproachBlocked);
            }
        }
        const double Edge=S.Rules.Speed/FMath::DegreesToRadians(double(Limit));
        for (double D : {66.,108.,Edge-.01,Edge+.01,220.})
        for (int Side : {-1,1})
        {
            Place(D);
            S.T={0,100,0};
            S.P=S.T+FVector(0,D,0);
            S.Camera.Follow=S.P;
            FInput Key;
            Key.Right=Side;
            double Sum=0;
            for (int I=0; I<Hz; ++I)
            {
                const FVector A=S.P-S.T;
                S.Advance(Key,Dt);
                Sum+=FMath::FindDeltaAngleDegrees(A.Rotation().Yaw,(S.P-S.T).Rotation().Yaw);
            }
            const double Expected=FMath::Min(double(Limit),FMath::RadiansToDegrees(S.Rules.Speed/D));
            TestTrue(TEXT("Both sides preserve arc length, radius and cap"),
                FMath::Abs(S.Distance()-D)<.001 && FMath::Abs(Sum+Side*Expected)<.001);
            if (Side>0)
                UE_LOG(LogTemp,Display,TEXT("M1OrbitCase hz=%d cap=%d d=%.3f arc=%.3f expected=%.3f"),Hz,Limit,D,Sum,Expected);
        }
        Place(66);
        FInput Side;
        Side.Right=1;
        Side.Jump=true;
        Play(S.Rules.JumpTime*.5,Side);
        TestTrue(TEXT("Jump apex time, height, locked control"),S.Airborne &&
            FMath::Abs(S.Height-S.Rules.JumpHeight)<.001 && FMath::Abs(S.Distance()-66.)<.001);
        Side.Jump=false;
        Play(S.Rules.JumpTime*.5,Side);
        UE_LOG(LogTemp,Display,TEXT("M1OrbitJump hz=%d cap=%d land=%.9f angle=%.4f"),Hz,Limit,S.LandedAt,(S.P-S.T).Rotation().Yaw);
        TestTrue(TEXT("Air time and angle"),!S.Airborne &&
            FMath::Abs((S.P-S.T).Rotation().Yaw-(90.-Limit*S.Rules.JumpTime))<.001);
        Side.Lock=true;
        FVector Start=S.P;
        S.Advance(Side,Dt);
        TestTrue(TEXT("Unlock restores camera relative travel"),!S.Camera.Locked &&
            (S.P-Start).Equals(FVector(-S.Aim().Y,S.Aim().X,0)*S.Rules.Speed*Dt,.001));
        Place(108);
        FInput Diagonal;
        Diagonal.Right=1;
        Diagonal.Forward=-1;
        Start=S.P;
        S.Advance(Diagonal,Dt);
        TestTrue(TEXT("Lateral clamp cannot change diagonal radial component"),
            FMath::Abs(S.P.Y-Start.Y-S.Rules.Speed*Dt/FMath::Sqrt(2.))<.001 &&
            FMath::Abs(S.P.X-Start.X-FMath::DegreesToRadians(double(Limit))*108*Dt)<.001);
        // Same B8 space as the 400 ms baseline. Restore it by arc length,
        // never by assuming identical input duration across speed settings.
        Place(66);
        Side.Lock=false;
        Play(.4*600./66./FMath::DegreesToRadians(double(Limit)),Side);
        FInput Back;
        Back.Forward=-1;
        Back.Dodge=true;
        S.Guide.Step=ELesson::Retreat;
        Play(2.,Back);
        UE_LOG(LogTemp,Display,TEXT("M1OrbitTrap hz=%d cap=%d p=(%.3f,%.3f) d=%.3f blocked=%d"),
            Hz,Limit,S.P.X,S.P.Y,S.Distance(),S.Guide.RetreatBlocked);
        TestTrue(TEXT("B8 same physical trap still advises side step"),S.Guide.RetreatBlocked && S.Distance()<220.);
        Play(.55,Side);
        Back.Dodge=false;
        Play(.65,Back);
        TestTrue(TEXT("B8 recover after turning"),S.Guide.Step==ELesson::Pull);
    }
    return true;
}
#endif
