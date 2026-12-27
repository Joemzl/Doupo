#include "TrainingReplay.h"
#include "TrainingCourt.h"
#include "TrainingPose.h"
#include "Misc/AutomationTest.h"

#if WITH_EDITOR
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Editor.h"
#include "Misc/PackageName.h"
#endif
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingTests,"Doupo.M1.Training",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingTests::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    FLoop S;
    FString Error;
    if (!S.Initialize(Error)) { AddError(Error); return false; }
    auto Press = [&](EMove Move, double Seconds)
    {
        FInput In;
        In.Attack = Move;
        S.Advance(In,Seconds);
    };
    auto Has = [&](FName Kind) { return S.Events.ContainsByPredicate([&](const FCue& C){return C.Kind==Kind;}); };
    auto Near = [&](const TCHAR* Label, double Actual, double Expected) {
        if (!FMath::IsNearlyEqual(Actual,Expected,.0001)) AddError(FString::Printf(TEXT("%s: %f vs %f"),Label,Actual,Expected));
    };
    for (double Side : {-15.,0.,15.})
    for (double Up : {-10.,0.,10.})
    {
        const FLookWeights Look(Side,Up), Clamped(Side*2,Up*2);
        for (int I=0; I<8; ++I) Near(TEXT("Gaze saturation"),Look.Value[I],Clamped.Value[I]);
        Near(TEXT("Look matrix yaw"),Look.Value[3]*.26,FMath::Sin(FMath::DegreesToRadians(Side)));
        Near(TEXT("Look matrix up"),Look.Value[6]*.18,-FMath::Sin(FMath::DegreesToRadians(Up)));
        if (!Side && !Up) for (float V : Look.Value) Near(TEXT("Recenter"),V,0);
    }
    Near(TEXT("C2 open guard"),HandWeights(EMove::Dodge,.12,true).X,.12);
    Near(TEXT("C2 close guard"),HandWeights(EMove::Dodge,.255,true).X,HandWeights(EMove::Dodge,.255).X);
    for (const FVector2D Tune : {FVector2D(110,66),FVector2D(70,66),FVector2D(82,108),FVector2D(82,95)})
    for (const int Start : {66,108,127,132,140,168,169})
    for (const int Angle : {0,-5,5,-10,10,-15,15})
    {
        FLoop Probe = S;
        Probe.StopDistance = Tune.Y;
        for (auto& Strike : Probe.Rules.Combo) Strike.Range = Tune.X;
        Probe.P.Y = Probe.T.Y+Start;
        const FVector P = Probe.P;
        FInput Keys;
        Keys.Yaw = Angle;
        Keys.Attack = EMove::Punch1;
        Probe.Advance(Keys,.01);
        const FPunchFit Fit = Probe.PunchFit;
        TestTrue(TEXT("Prediction cannot displace"),P==Probe.P);
        Probe.Advance({},.23);
        TestTrue(TEXT("Predicted and actual sweep agree"),Fit.End.Equals(Probe.P,.001) && Probe.Distance()<=Start+.001);
        if (Angle) TestFalse(TEXT("No short pose on glancing contact"),Fit.Eligible());
        if (Fit.Eligible()) TestTrue(TEXT("Short stays inside authored bands"),Probe.Hits==1 && Fit.Weight>=0 && Fit.Weight<=1);
        if (Start==132 && Tune.X==110 && Angle==0)
            Near(TEXT("100 cm interpolation"),Fit.Weight,5./13.);
        UE_LOG(LogTemp,Display,TEXT("M1Angle reach=%.0f stop=%.0f start=%d yaw=%d actual=%.3f hit=%d eligible=%d"),
            Tune.X,Tune.Y,Start,Angle,Probe.Distance(),Probe.Hits,Fit.Eligible());
    }
    S.StopDistance = 66;
    S.FistReach = 110;
    for (auto& Punch : S.Rules.Combo) Punch.Range = 110;
    if (RockShift()==40)
    {
        for (const int Hz : {30,60,120})
        for (const int Sign : {-1,1})
        {
            FLoop Lap = S;
            Lap.P = {0,546,0};
            Lap.T = FVector::ZeroVector;
            Lap.Camera.Locked = true;
            FInput Turn;
            Turn.Right = Sign;
            const double Period = 2*UE_DOUBLE_PI*546/Lap.Rules.Speed;
            double Margin = 1.e6;
            for (int I=0; I<Period*Hz; ++I)
            {
                Lap.Advance(Turn,FMath::Min(1./Hz,Period-I/double(Hz)));
                for (const auto& R : Rocks()) Margin = FMath::Min(Margin,R.Clearance(Lap.P)-40.);
            }
            AddInfo(FString::Printf(TEXT("M1Lap hz=%d sign=%d margin=%.3f drift=%.4f"),Hz,Sign,Margin,(Lap.P-FVector(0,546,0)).Size()));
            TestTrue(TEXT("A2 full orbit"),Lap.P.Equals(FVector(0,546,0),.01) && Margin>13.);
        }
        for (int X : {75,115})
        {
            FLoop Pull = S;
            Pull.P = {double(X),20,0};
            Pull.T = {double(X),-530,0};
            FInput Cast;
            Cast.Attack = EMove::Pull;
            Pull.Advance(Cast,.45);
            const bool Blocked = Pull.Events.ContainsByPredicate([](const FCue& C){return C.Kind=="Blocked";});
            TestTrue(TEXT("B3 convex rim vs full path"),Blocked==(X==75) && Pull.Hits==(X==115 ? 1 : 0) &&
                FMath::Abs(Pull.T.Y-(X==75 ? -382.00619 : -200.))<.001 && (Pull.ChainUntil>0)==(X==115));
            AddInfo(FString::Printf(TEXT("M1Path x=%d y=%.5f blocked=%d hit=%d"),X,Pull.T.Y,Blocked,Pull.Hits));
        }
        TestTrue(TEXT("A2 right gap"),SweepRocks({115,20,0},{0,-550,0},40)==1);
        TestTrue(TEXT("A2 left gap"),SweepRocks({-175,20,0},{0,-500,0},40)<1);
    }
    Near(TEXT("A1 distance"),S.Distance(),550);
    TestTrue(TEXT("A1 eye"),S.Camera.Eye.Equals(FVector(45,816,286),1));
    FInput In;
    In.Forward = -1;
    S.Advance(In,1);
    Near(TEXT("A2 edge"),S.P.Y,560);
    In.Forward = 1;
    S.Advance(In,2);
    Near(TEXT("A2 body"),S.Distance(),66);
    S.P = FVector(-100,-100,0);
    S.Advance(In,.39+(40.-RockShift())/600.);
    TestTrue(TEXT("A2 follows left slope tangent"),S.P.X<-100);
    Near(TEXT("A2 slide along slope"),Rocks()[1].Clearance(S.P),40.);
    S.P = FVector(-33,-345+RockShift()+40,0);
    FLoop JumpAtRock = S;
    JumpAtRock.T = {300,0,0};
    FInput Leap = In;
    Leap.Jump = true;
    JumpAtRock.Advance(Leap,.275);
    TestTrue(TEXT("A2 aerial sweep"),JumpAtRock.Airborne && JumpAtRock.P.Equals(S.P,.001));
    S.Camera.Yaw = 90;
    S.Camera.Pitch = 10;
    S.Camera.Follow = S.P;
    S.Advance({},.02);
    TestTrue(TEXT("A2 camera compresses"),S.Camera.Arm<480);
    S.Camera.Yaw = -90;
    for (int I=0; I<120; ++I) S.Advance({},1./60);
    TestTrue(TEXT("A2 camera restores"),S.Camera.Arm>479);
    for (int Rate : {30,144})
    {
        FView View;
        for (int I=1; I<=2*Rate; ++I)
            View.Update(FVector(300.*I/Rate,350,0),S.T,1./Rate,0,0,45);
        const double Lag = 600-View.Follow.X;
        AddInfo(FString::Printf(TEXT("Camera %d Hz lag %.3f cm"),Rate,Lag));
        TestTrue(TEXT("follow 300 cm/s"),Lag>16 && Lag<22);
    }
    S.Reset();
    Press(EMove::Pull,.30);
    Near(TEXT("A3 P fixed"),S.P.Y,350);
    Near(TEXT("A3 T"),S.T.Y,130);
    S.Advance({},5);
    Near(TEXT("A3 remains"),S.T.Y,130);
    S.Advance({-1},.3);
    Press(EMove::Pull,.5);
    Near(TEXT("A3 second pull"),S.T.Y,310);
    for (double T : {.2,.30,.46})
    {
        S.Reset();
        Press(EMove::Pull,.2);
        Press(EMove::Burst,T-.2);
        In = {};
        In.Reset = In.Dodge = In.Lock = true;
        In.Attack = EMove::Burst;
        S.Advance(In,.1);
        TestTrue(TEXT("A4 clean"),S.Stage==EStage::Ready && S.Events.Num()==1 && S.Qi==50 &&
            S.Hits==0 && S.Buffer==EMove::Idle && S.Stop==0 && S.Trauma==0 && !S.Camera.Locked && S.Distance()==550);
        Press(EMove::Pull,.01);
        TestTrue(TEXT("A4 ready"),S.Move==EMove::Pull);
    }
    S.Reset();
    S.P.Y = -60;
    Press(EMove::Punch1,.25);
    Press(EMove::Punch1,.5);
    Near(TEXT("B1 second"),S.Started,.48);
    Press(EMove::Punch1,.70);
    Near(TEXT("B1 third"),S.Started,.95);
    TestTrue(TEXT("B1 damage"),S.Damage==100 && S.Hits==3);
    Near(TEXT("B1 qi"),S.Qi-S.Regen,82);
    S.Advance({},2);
    S.Camera.Yaw = 90;
    Press(EMove::Punch1,.25);
    TestTrue(TEXT("B1 break"),S.Move==EMove::Punch1 && Has(TEXT("Miss")) && S.Hits==3);
    S.Reset();
    In = {};
    In.Dodge = true;
    In.Forward = 1;
    S.Advance(In,.19);
    TestTrue(TEXT("B2 perfect"),S.Perfect() && S.Invulnerable());
    S.Advance({},.04);
    TestTrue(TEXT("B2 iframe"),!S.Perfect() && S.Invulnerable());
    S.Advance({},.05);
    Near(TEXT("B2 end"),S.P.Y,-100);
    S.Reset();
    Press(EMove::Punch1,.1);
    S.Advance(In,.15);
    TestTrue(TEXT("B2 windup"),Has(TEXT("DodgeDenied")));
    S.Advance(In,.14);
    TestTrue(TEXT("B2 active"),Has(TEXT("DodgeDenied")));
    In.Attack = EMove::Punch1;
    S.Advance(In,.1);
    TestTrue(TEXT("B2 recovery"),S.Stage==EStage::Dodge && S.Buffer==EMove::Idle);
    S.Reset();
    TestFalse(TEXT("A4 dodge"),S.Invulnerable());
    for (int D : {220,221,800,801})
    {
        S.Reset();
        S.P.Y = 500;
        S.T.Y = 500-D;
        Press(EMove::Pull,.4);
        TestTrue(TEXT("B3 limits"),S.Hits==(D<=800 ? 1 : 0) && Has(TEXT("Arrive"))==(D==221 || D==800));
        Near(TEXT("B3 cost"),S.Qi-S.Regen,30);
        Near(TEXT("B3 cd"),S.PullCD+S.Clock,5);
    }
    for (int Angle : {25,26})
    {
        S.Reset();
        S.Camera.Yaw += Angle;
        Press(EMove::Pull,.4);
        TestTrue(TEXT("B3 angle"),Has(TEXT("Arrive"))==(Angle==25));
    }
    for (int X : {0,75})
    {
        S.Reset();
        S.P = FVector(X,20,0);
        S.T = FVector(X,-530,0);
        Press(EMove::Pull,.4);
        TestTrue(TEXT("B3 blocked"),S.Hits==0 && Has(X==0 ? TEXT("Obstructed") : TEXT("Blocked")));
    }
    S.Reset();
    Press(EMove::Pull,.21);
    Press(EMove::Burst,.62);
    for (const FCue& C : S.Events)
    {
        if (C.Kind==TEXT("Arrive")) Near(TEXT("B4 arrival"),C.Clock,.283125);
        if (C.Kind==TEXT("Start")) Near(TEXT("B4 start"),C.Clock,.383125);
        if (C.Kind==TEXT("Chain")) Near(TEXT("B4 finish"),C.Clock,.663125);
    }
    TestTrue(TEXT("B4 hits"),S.Chains==1 && S.Hits==2 && S.Damage==85);
    Near(TEXT("B4 final"),S.Distance(),170);
    Near(TEXT("B4 cost"),S.Qi,S.Regen);
    S.Advance({},1);
    TestTrue(TEXT("feedback ends"),S.Stop==0 && S.Trauma==0);
    for (double Gap : {1.,1.01})
    {
        S.Reset();
        Press(EMove::Pull,.283125+.0475+Gap);
        Press(EMove::Burst,.4);
        TestTrue(TEXT("B5 inclusive"),S.Hits==2 && S.Chains==(Gap==1. ? 1 : 0));
    }
    S.Reset();
    Press(EMove::Pull,.01);
    Press(EMove::Burst,.9);
    TestTrue(TEXT("B5 expired"),S.Hits==1 && Has(TEXT("Expired")));
    S.Reset();
    Press(EMove::Burst,1);
    TestTrue(TEXT("B6 empty"),S.Hits==0 && S.Stop==0 && S.Trauma==0);
    Press(EMove::Burst,.1);
    TestTrue(TEXT("B7 cooldown"),Has(TEXT("Cooldown")));
    Near(TEXT("B7 no charge"),S.Qi-S.Regen,20);
    Near(TEXT("B7 cd"),S.BurstCD,5.9);
    S.Qi = 10;
    Press(EMove::Pull,.1);
    TestTrue(TEXT("B7 denied"),Has(TEXT("Exhausted")) && S.PullCD==0);
    for (int Case=0; Case<3; ++Case)
    {
        S.Reset();
        if (Case==0) S.T.Y = 140;
        Press(EMove::Pull,.8);
        if (Case==1) S.Camera.Yaw = 90;
        if (Case==2) { In = {}; In.Dodge = true; In.Forward = 1; S.Advance(In,.29); }
        Press(EMove::Burst,.5);
        TestTrue(TEXT("B6 no chain"),S.Chains==0 && S.Hits==(Case==1 ? 1 : 2));
    }
    for (int D : {127,168,169})
    {
        S.Reset();
        S.P.Y = S.T.Y+D;
        Press(EMove::Punch1,.23);
        Near(TEXT("C3 lunge"),S.Distance(),D-32);
        TestTrue(TEXT("C3 fist"),S.Hits==(D==169 ? 0 : 1));
    }
    Near(TEXT("idle blink"),HandWeights(EMove::Idle,2.44).Z,1);
    Near(TEXT("punch L"),HandWeights(EMove::Punch1,.22).X,1);
    Near(TEXT("punch R"),HandWeights(EMove::Punch2,.20).Y,1);
    Near(TEXT("third L"),HandWeights(EMove::Punch3,.32).X,1);
    Near(TEXT("pull open"),HandWeights(EMove::Pull,.18).Y,0);
    Near(TEXT("pull close"),HandWeights(EMove::Pull,.283125).Y,.64);
    Near(TEXT("burst R"),HandWeights(EMove::Burst,.28).Y,1);
    for (int D : {221,550,800})
    {
        S.Reset();
        S.P.Y = 500;
        S.T.Y = S.P.Y-D;
        const double Travel = (D-220)/3200.;
        Press(EMove::Pull,.18+Travel*.5);
        Near(TEXT("Pull halfway"),SourceTime(EMove::Pull,S,0),.2315625);
        S.Advance({},Travel*.5+.0475+.06);
        Near(TEXT("Pull active"),SourceTime(EMove::Pull,S,0),.343125);
        S.Advance({},.15);
        Near(TEXT("Pull recovery"),SourceTime(EMove::Pull,S,0),.493125);
    }
    S.StopDistance = 108;
    S.FistReach = 82;
    for (auto& Punch : S.Rules.Combo) Punch.Range = 82;
    for (int D : {127,130,140,141,168,169})
    {
        S.Reset();
        S.P.Y = S.T.Y+D;
        Press(EMove::Punch1,.29);
        Near(TEXT("R1 clipped lunge"),S.Distance(),FMath::Max(108,D-32));
        TestTrue(TEXT("R1 entry"),S.Hits==(D<=140 ? 1 : 0));
    }
    // Check the no-lock novice path, holding W past arrival with a small
    // mouse correction. A deliberate lateral input must still circle the post.
    for (int Angle : {-5,0,5})
    {
        S.Reset();
        In = {};
        In.Yaw = Angle;
        In.Pitch = .2;
        In.Forward = 1;
        S.Advance(In,1./60);
        In.Yaw = In.Pitch = 0;
        for (int I=0; I<120; ++I) S.Advance(In,1./60);
        Near(TEXT("held W stops"),S.Distance(),108);
        TestTrue(TEXT("unlocked turn and walk"),S.Guide.Step==ELesson::Punch && !S.Camera.Locked);
        Press(EMove::Punch1,.26);
        TestEqual(TEXT("unlocked fist"),S.Hits,1);
    }
    S.Reset();
    S.Advance({1},1.);
    TestTrue(TEXT("turn still required"),S.Guide.Step==ELesson::Approach);
    In = {};
    In.Lock = true;
    S.Advance(In,.02);
    TestTrue(TEXT("lock as camera input"),S.Guide.Step==ELesson::Punch);
    const FVector ContactPosition = S.P;
    for (int I=0; I<30; ++I)
    {
        S.Advance({0,1},1./60);
        TestTrue(TEXT("tangent cannot cut across"),S.Distance()>=107.9999);
    }
    TestTrue(TEXT("can strafe away"),(S.P-ContactPosition).Size()>100);
    S.Reset();
    S.P.Y = S.T.Y+86;
    S.Advance({1},.1);
    Near(TEXT("no push if already inside"),S.Distance(),86);
    S.Advance({-1},.1);
    Near(TEXT("leave inner gap"),S.Distance(),146);
    S.Reset();
    S.P = FVector(0,560,0);
    S.T = FVector(0,452,0);
    S.Advance({0,1},.2);
    TestTrue(TEXT("edge escape"),S.P.X>50 && S.P.Size()<=560.0001 && S.Distance()>=108-.001);
    S.Reset();
    S.P = FVector(0,560,0);
    S.T = FVector(0,452,0);
    S.Advance({0,-1},.2);
    TestTrue(TEXT("edge escape left"),S.P.X<-50 && S.P.Size()<=560.0001 && S.Distance()>=108-.001);
    S.Reset();
    In = {};
    In.Forward = 1;
    In.Dodge = true;
    S.Advance(In,.28);
    Near(TEXT("forward dodge clips"),S.P.Y,-92);
    S.Reset();
    S.P.Y = S.T.Y+108;
    In.Forward = -1;
    S.Advance(In,.28);
    Near(TEXT("retreat 450"),S.Distance(),558);
    // ANIM-03: check the actual clock and sweep, not a second copy of the curve.
    auto Dash = [&](double Forward, double Right, double Duration)
    {
        FInput Edge;
        Edge.Forward = Forward;
        Edge.Right = Right;
        Edge.Dodge = true;
        S.Advance(Edge,Duration);
    };
    S.Reset();
    S.P.Y = S.T.Y+108;
    Dash(-1,0,.001);
    TestTrue(TEXT("load before push"),S.Stage==EStage::Dodge && S.Invulnerable() && S.Distance()==108);
    S.Advance({},.28*14/17-.001);
    const double Remaining = 558.-S.Distance();
    TestTrue(TEXT("ANIM-03 landing budget"),FMath::Abs(Remaining-23.12)<.05);
    TestTrue(TEXT("landing invulnerable but past perfect"),S.Invulnerable() && !S.Perfect());
    S.Advance({},.251-.28*14/17);
    TestTrue(TEXT("recovery still moving without iframe"),S.Stage==EStage::Dodge && !S.Invulnerable() && S.Distance()<558);
    S.Advance({},.029);
    Near(TEXT("partitioned retreat"),S.Distance(),558);
    Near(TEXT("cooldown consumed once"),S.DodgeCD,S.Rules.Cooldown-.28);
    Dash(-1,0,.01);
    TestTrue(TEXT("repeat rejected"),Has(TEXT("DodgeDenied")) && S.Stage==EStage::Ready);
    AddInfo(FString::Printf(TEXT("ANIM-03 at 230.59ms remaining=%.4f cm"),Remaining));

    for (const double Dt : {.28,1./30,1./60,1./120})
    {
        for (const FVector2D Axes : {FVector2D(1,0),FVector2D(-1,0),FVector2D(0,1),FVector2D(0,-1)})
        {
            S.Reset();
            const FVector Begin(0,Axes.X*200.,0);
            S.P = Begin;
            S.T = Axes.X!=0 ? FVector(400,0,0) : FVector(0,400,0);
            Dash(Axes.X,Axes.Y,Dt);
            for (int N=1; N*Dt<.28-1.e-7; ++N) S.Advance({},Dt);
            const FVector Expected = Begin+FVector(Axes.Y,-Axes.X,0)*450;
            TestTrue(TEXT("cardinal dodge endpoint"),S.P.Equals(Expected,.001) && S.Stage==EStage::Ready);
        }
        S.Reset();
        S.P = FVector(-100,-100,0);
        S.T = FVector(400,0,0);
        Dash(1,0,Dt);
        for (int N=1; N*Dt<.28-1.e-7; ++N) S.Advance({},Dt);
        Near(TEXT("rock sweep no tunnelling"),S.P.Y,-345.-67.*19/102.+40.*FMath::Sqrt(1.+FMath::Square(19./102.))+RockShift());
    }
    S.Reset();
    S.P.Y = S.T.Y+108;
    Dash(1,0,.28);
    Near(TEXT("contact cannot charge through"),S.Distance(),108);
    S.Reset();
    S.P.Y = 550;
    Dash(-1,0,.28);
    Near(TEXT("rim truncates travel"),S.P.Y,560);
    S.Reset();
    Dash(-1,0,.12);
    In = {};
    In.Reset = In.Dodge = true;
    S.Advance(In,.04);
    TestTrue(TEXT("reset cancels flight"),S.DodgeAxis.IsZero() && S.Stage==EStage::Ready &&
        !S.Invulnerable() && S.DodgeCD==0 && S.P.Equals(FVector(0,350,0)));
    Dash(1,0,.28);
    Near(TEXT("clean retry"),S.P.Y,-92);

    S.Camera.Framing.Legacy = false;
    S.Shoulder = 100;
    for (int FPS : {30,60,120})
    {
        S.Reset();
        const double FrameSeconds = 1./FPS;
        int Closed = 0;
        for (int Frame=2*FPS; Frame<3*FPS; ++Frame)
            if (HandWeights(EMove::Idle,Frame*FrameSeconds).Z==1) ++Closed;
        TestTrue(TEXT("closed eyes plateau"),Closed>=FPS/30);
        S.P.Y = S.T.Y+108;
        S.Camera.Yaw = 90;
        In = {};
        In.Lock = In.Dodge = true;
        In.Forward = -1;
        S.Advance(In,FrameSeconds);
        TestTrue(TEXT("lock and retreat while camera is behind"),S.Camera.Locked && S.Stage==EStage::Dodge && S.Distance()>=108 &&
            S.Camera.Yaw>0 && S.Facing.Y<-.999 && S.DodgeAxis.Y>.999);
        S.Advance({},.28-FrameSeconds);
        Near(TEXT("fresh lock retreat distance"),S.Distance(),558);
        for (bool Lock : {false,true})
        {
            S.Reset();
            S.P.Y = S.T.Y+108;
            S.Camera.Follow = S.P;
            S.Camera.SideAngle = S.Camera.Framing.CloseAngle;
            S.Camera.Update(S.P,S.T,0,0,0,S.Shoulder);
            double PeakSpeed = 0, PeakYaw = 0, PeakLag = 0;
            for (int I=0; I<FPS/2; ++I)
            {
                In = {};
                if (!I) { In.Lock = Lock; In.Dodge = true; In.Forward = -1; }
                const double Previous = S.Distance(), Yaw = S.Camera.Angles.Yaw;
                S.Advance(In,FrameSeconds);
                const double Step = S.Distance()-Previous;
                PeakSpeed = FMath::Max(PeakSpeed,Step*FPS);
                PeakYaw = FMath::Max(PeakYaw,FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw,S.Camera.Angles.Yaw)));
                PeakLag = FMath::Max(PeakLag,(S.Camera.Follow-S.P).Size());
                TestTrue(TEXT("smooth one-way motion"),Step>=-1.e-6 && S.Distance()<=558.001 && (I || FPS>=60 || Step>0));
                TestTrue(TEXT("no back turn or lag spike"),S.Facing.Y<-.999 && (S.Camera.Follow-S.P).Size()<=30.001);
            }
            Near(TEXT("retreat endpoint"),S.Distance(),558);
            TestTrue(TEXT("exit settles"),(S.Camera.Follow-S.P).Size()<3);
            TestTrue(TEXT("bounded peak speed and camera turn"),PeakSpeed<2546 && PeakYaw*FPS<210);
            AddInfo(FString::Printf(TEXT("ANIM-03 %d Hz lock=%d d=%.3f peak=%.2f yawStep=%.3f lag=%.3f"),
                FPS,Lock,S.Distance(),PeakSpeed,PeakYaw,PeakLag));

            S.Reset();
            S.P.Y = S.T.Y+108;
            S.Camera.Follow = S.P;
            for (int I=0; I<FPS/3; ++I)
            {
                In = {};
                if (!I) { In.Lock = Lock; In.Dodge = true; In.Forward = -1; }
                else In.Yaw = 90.*FrameSeconds;
                S.Advance(In,FrameSeconds);
            }
            TestTrue(TEXT("turn never steers an active dodge"),S.P.Equals(FVector(0,358,0),.001));
        }
        for (int Sign : {-1,1})
        {
            S.Reset();
            S.P.Y = S.T.Y+108;
            S.Camera.Yaw = 90;
            for (int Frame=0; Frame<FPS/5; ++Frame)
            {
                In = {};
                In.Lock = Frame==0;
                In.Right = Sign;
                const FVector Before = S.P;
                const FVector Axis = (S.T-Before).GetSafeNormal();
                S.Advance(In,FrameSeconds);
                Near(TEXT("locked orbit radius"),S.Distance(),108.);
                Near(TEXT("locked arc length"),FMath::Acos(Axis | (S.T-S.P).GetSafeNormal())*108.,S.Rules.Speed*FrameSeconds);
                TestTrue(TEXT("locked orbit follows side"),Sign*(Axis ^ (S.P-Before)).Z>0 && S.Distance()>=107.9999);
            }
            TestTrue(TEXT("orbit leaves centreline"),Sign*S.P.X>65);
        }
        // Drive the presentation from actual post-sweep displacement. Exercise
        // reversals on the same run clock, including a one-frame key gap.
        S.Reset();
        S.P.Y = S.T.Y+108;
        for (int Radius : {66,108})
        {
            FLoop Orbit=S;
            Orbit.Reset();
            Orbit.OrbitLimit=180;
            Orbit.StopDistance=66;
            Orbit.T=FVector::ZeroVector;
            Orbit.P=FVector(0,Radius,0);
            FCircleStep Steps;
            FInput Turn;
            Turn.Right=1;
            Turn.Lock=true;
            for (int N=0; N<FPS/2; ++N)
            {
                const auto PreviousPoint=Orbit.P;
                Orbit.Advance(Turn,FrameSeconds);
                Steps.Advance(Orbit,Orbit.P-PreviousPoint,FrameSeconds,true,false);
                Turn.Lock=false;
            }
            const double Phase=FMath::Fmod(2./3+.5/(Radius==66 ? .50 : .40),1.);
            Near(TEXT("circle actual angle to phase"),Steps.Phase,Phase);
            Near(TEXT("circle independent radius"),Orbit.Distance(),Radius);
            Near(TEXT("circle pure side"),Steps.Blend,1.);
            Steps.Advance(Orbit,FVector::ZeroVector,FrameSeconds,true,false);
            Near(TEXT("blocked step freezes"),Steps.Phase,Phase);
            Orbit.Camera.Locked=false;
            Steps.Advance(Orbit,FVector::ZeroVector,FrameSeconds,true,false);
            Near(TEXT("unlock releases"),Steps.Blend,0.);
        }
        {
            FLoop Walker=S;
            Walker.Reset();
            Walker.Walking=true;
            const FVector Right(-Walker.Facing.Y,Walker.Facing.X,0);
            const double Cm=Walker.Rules.Speed*FrameSeconds;
            FTravelBlend Gait;
            Gait.Update(Walker,Right*Cm,FrameSeconds,false,true);
            Near(TEXT("PassSide forward phase"),Gait.PassPhase,Cm/240.);
            Gait.Update(Walker,-Right*Cm,FrameSeconds,false,true);
            Near(TEXT("PassSide opposite direction keeps phase"),Gait.PassPhase,2.*Cm/240.);
            Gait.Update(Walker,(Right+Walker.Facing).GetSafeNormal()*Cm,FrameSeconds,false,true);
            const double Length=360.-120.*(Gait.Weight[1]+Gait.Weight[2]);
            Near(TEXT("diagonal uses resolved distance once"),Gait.PassPhase,2.*Cm/240.+Cm/Length);
            Walker.Airborne=true;
            Gait.Update(Walker,Right*Cm,FrameSeconds,false,true);
            TestFalse(TEXT("air releases side phase"),Gait.Passing);
            Walker.Airborne=false;
            Gait.Update(Walker,Right*Cm,FrameSeconds,false,true);
            Walker.Stage=EStage::Dodge;
            Gait.Update(Walker,Right*Cm,FrameSeconds,false,true);
            TestFalse(TEXT("dodge releases side phase"),Gait.Passing);
            Walker.Reset();
            Gait.Update(Walker,{},FrameSeconds,true,true);
            TestFalse(TEXT("reset releases side phase"),Gait.Passing);
        }
        FTravelBlend Travel;
        auto Walk = [&](double Forward, double Right, bool Toggle = false)
        {
            const FVector Before = S.P;
            FInput Axes;
            Axes.Lock = Toggle;
            Axes.Forward = Forward;
            Axes.Right = Right;
            S.Advance(Axes,FrameSeconds);
            return Travel.Update(S,S.P-Before,FrameSeconds,false);
        };
        const FVector BeforeLeft=S.P;
        TestTrue(TEXT("travel left at rim"),Walk(0,-1,true)==EMove::Run && Travel.Weight[1]>.999);
        Near(TEXT("orbit first phase uses swept chord"),Travel.FirstStep,(S.P-BeforeLeft).Size2D()/S.Rules.Speed);
        TestTrue(TEXT("travel neutral gap"),Walk(0,0)==EMove::Run && Travel.Weight[1]>.999);
        double LastRight = 0;
        for (int Frame=0; Frame<FPS/5; ++Frame)
        {
            TestTrue(TEXT("travel reversal stays running"),Walk(0,1)==EMove::Run);
            TestTrue(TEXT("travel smooth reversal"),Travel.Weight[2]>LastRight && Travel.Weight[2]-LastRight<.53);
            Near(TEXT("travel reversal has no forward component"),Travel.Weight[1]+Travel.Weight[2],1.);
            LastRight = Travel.Weight[2];
        }
        TestTrue(TEXT("travel settled right"),LastRight>.98);
        AddInfo(FString::Printf(TEXT("Travel %d Hz reverse after 200ms right=%.4f"),FPS,LastRight));
        for (int Frame=0; Frame<FPS/5; ++Frame) Walk(1,0);
        TestTrue(TEXT("travel stopped at post"),!Travel.Running && !S.Walking);
        TestTrue(TEXT("travel back"),Walk(-1,0)==EMove::Run && Travel.Weight[3]>.999);
        for (int Frame=0; Frame<FPS/5; ++Frame) Walk(-1,1);
        AddInfo(FString::Printf(TEXT("Travel %d Hz diagonal right=%.4f back=%.4f"),FPS,Travel.Weight[2],Travel.Weight[3]));
        TestTrue(TEXT("travel back diagonal"),FMath::Abs(Travel.Weight[2]-.5)<.01 && FMath::Abs(Travel.Weight[3]-.5)<.01);
        for (int Frame=0; Frame<FPS/5; ++Frame) Walk(0,-1,Frame==0);
        TestTrue(TEXT("free strafe faces camera heading"),!S.Camera.Locked && Travel.Weight[1]>.98);
        In = {};
        In.Dodge = true;
        S.Advance(In,FrameSeconds);
        TestTrue(TEXT("dodge interrupts immediately"),Travel.Update(S,{},FrameSeconds,false)==EMove::Dodge && !Travel.Running);
        S.Reset();
        TestTrue(TEXT("travel F5"),Travel.Update(S,S.P,FrameSeconds,true)==EMove::Idle && Travel.Weight[0]==1.);
        S.Walking = true;
        TestTrue(TEXT("ignore contact creep"),Travel.Update(S,S.Facing*FrameSeconds*8.,FrameSeconds,false)==EMove::Idle);
        TestTrue(TEXT("resume from stall"),Travel.Update(S,S.Facing*FrameSeconds*80.,FrameSeconds,false)==EMove::Run);
        for (int Frame=0; Frame<FPS/10; ++Frame) Travel.Update(S,S.Facing*FrameSeconds*8.,FrameSeconds,false);
        TestTrue(TEXT("stop below speed threshold"),!Travel.Running);

        S.Reset();
        S.Guide = {};
        int Passes = 0;
        bool Complete = false;
        for (int I=0; I<16*FPS; ++I)
        {
            S.Advance(Replay(double(I)/FPS,1./FPS),1./FPS);
            Complete |= S.Guide.Step==ELesson::Complete;
            if (Has(TEXT("Chain")) && S.Guide.Step==ELesson::Free && S.Hits==2 && S.Damage==85) ++Passes;
        }
        TestTrue(TEXT("B8 complete"),Complete);
        TestEqual(TEXT("C2 rounds"),Passes,3);
        AddInfo(FString::Printf(TEXT("Replay %d Hz complete=%d free=%d"),FPS,Complete,Passes));
        S.Reset();
        S.Guide = {};
        for (int I=0; I<7*FPS; ++I)
        {
            FInput Live = Replay(double(I)/FPS,1./FPS);
            Live.Lock = false;
            S.Advance(Live,1./FPS);
        }
        TestTrue(TEXT("unlocked lesson"),S.Guide.Step==ELesson::Complete && S.Damage==185 && !S.Camera.Locked);
        AddInfo(FString::Printf(TEXT("Free camera %d Hz hits=%d damage=%d"),FPS,S.Hits,S.Damage));
    }
    // Presentation must not introduce an extra recovery gate.
    {
        FLoop Backstep;
        FString Why;
        if (!Backstep.Initialize(Why)) { AddError(Why); return false; }
        Backstep.P.Y = Backstep.T.Y+66;
        FInput Edge;
        Edge.Forward = -1;
        Edge.Dodge = true;
        Backstep.Advance(Edge,.28);
        Near(TEXT("C5 settle begins on release"),Backstep.SettleAt,.28);
        Edge = {};
        Edge.Attack = EMove::Pull;
        Backstep.Advance(Edge,.001);
        TestTrue(TEXT("C5 immediate pull interrupts settle"),Backstep.SettleAt<0 &&
            Backstep.Move==EMove::Pull && FMath::Abs(Backstep.Started-.28)<1.e-6);
        Backstep.Reset();
        Backstep.P.Y = 560;
        Edge = {};
        Edge.Forward = -1;
        Edge.Dodge = true;
        Backstep.Advance(Edge,.04);
        TestTrue(TEXT("C5 no push on rim"),!Backstep.DodgePushed && Backstep.DodgeBlockedAt>0 &&
            Backstep.P.Y==560 && Backstep.Invulnerable());
        Backstep.Advance({},.08);
        TestTrue(TEXT("C5 brake only on presentation clock"),SourceTime(EMove::Dodge,Backstep,0)>.25 &&
            Backstep.Perfect() && Backstep.Clock<.13 && Backstep.P.Y==560);
        Backstep.Reset();
        TestTrue(TEXT("C5 reset brake"),Backstep.SettleAt<0 && Backstep.DodgeBlockedAt<0 && !Backstep.DodgePushed);
    }

    // Production standoff plus S already held before Space. Record every frame,
    // splitting the first load and final remainder at the authored boundaries.
    for (int Hz : {30,60,120})
    for (bool Lock : {false,true})
    {
        FLoop Trial;
        FString InitError;
        if (!Trial.Initialize(InitError)) { AddError(InitError); return false; }
        Trial.P.Y = Trial.T.Y+66;
        Trial.Camera.Locked = Lock;
        Trial.Camera.Follow = Trial.P;
        FInput Back;
        Back.Forward = -1;
        Trial.Advance(Back,1./Hz);
        const FVector Origin = Trial.P;
        TestTrue(TEXT("C5 preheld S"),Trial.Distance()>66 && Trial.Facing.Y<-.999 &&
            Trial.StopDistance==66 && Trial.Rules.Combo[0].Range==110);
        Back.Dodge = true;
        const double Load = .28/17;
        int Plants = 0;
        double Age = 0;
        for (int I=0; Age<.28-1.e-8; ++I)
        {
            const double Next = FMath::Min(.28,Age<Load-1.e-8 ? FMath::Min(Load,(FMath::FloorToDouble(Age*Hz+1.e-6)+1)/Hz) :
                (FMath::FloorToDouble(Age*Hz+1.e-6)+1)/Hz);
            Trial.Advance(Back,Next-Age);
            Back.Dodge = false;
            Age = Next;
            const double Travelled = Trial.P.Y-Origin.Y;
            TestTrue(TEXT("C5 continuous chest"),Trial.Facing.Y<-.999 && Trial.DodgeDir==EDodgeDir::Back &&
                Trial.DodgeAxis.Y>.999 && (Age>Load || FMath::Abs(Travelled)<.001));
            for (const FCue& C : Trial.Events)
                if (C.Kind=="DodgePlant")
                {
                    ++Plants;
                    Near(TEXT("C5 plant clock"),C.Clock-Trial.Started,14*Load);
                    TestTrue(TEXT("C5 remaining brake"),FMath::Abs(450-(C.Player.Y-Origin.Y)-23.124)<.001);
                }
            AddInfo(FString::Printf(TEXT("M1Retreat hz=%d lock=%d frame=%d t=%.6f travel=%.4f faceY=%.4f plants=%d"),
                Hz,Lock,I,Age,Travelled,Trial.Facing.Y,Plants));
        }
        TestTrue(TEXT("C5 complete back"),Plants==1 && FMath::Abs(Trial.P.Y-Origin.Y-450)<.001 && Trial.Stage==EStage::Ready);
    }
#if WITH_EDITOR
    // Sample the real animation proxy on a transient component. Straight runs
    // isolate pose error. Nonzero radii also include turning and court slides.
    const FString Folder = TEXT("/Game/Doupo/Characters/XiaoYan/Teen/QingYi/");
    const FString SkinName = TEXT("SK_XiaoYan_Teen_QingYi");
    auto LoadClip = [&](const FString& Name)
    {
        const FString Package = Folder+Name;
        return FPackageName::DoesPackageExist(Package) ? LoadObject<UAnimSequence>(nullptr,*(Package+TEXT(".")+Name)) : nullptr;
    };
    UAnimSequence* Run = LoadClip(TEXT("A_QY_Run"));
    TObjectPtr<UAnimSequence> Clips[] = {LoadClip(TEXT("A_QY_RunLeft")),LoadClip(TEXT("A_QY_RunRight")),LoadClip(TEXT("A_QY_RunBack"))};
    if (!Run || !Clips[0] || !Clips[1] || !Clips[2] || !GEditor || !FPackageName::DoesPackageExist(Folder+SkinName))
    {
        AddInfo(TEXT("TravelStep skipped without full optional set"));
        return true;
    }
    auto* Skin = LoadObject<USkeletalMesh>(nullptr,*(Folder+SkinName+TEXT(".")+SkinName));
    if (!TestNotNull(TEXT("travel mesh"),Skin)) return false;
    for (auto& Clip : Clips)
        if (!TestTrue(TEXT("travel compatible"),Clip->GetSkeleton()==Skin->GetSkeleton() &&
            FMath::Abs(Clip->GetPlayLength()-.6)<.01)) return false;
    auto* Probe = NewObject<USkeletalMeshComponent>(GetTransientPackage());
    Probe->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Probe->SetSkeletalMesh(Skin);
    Probe->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Probe->RegisterComponentWithWorld(GEditor->GetEditorWorldContext().World());
    Probe->SetAnimInstanceClass(UTrainingPose::StaticClass());
    auto* Pose = Cast<UTrainingPose>(Probe->GetAnimInstance());
    if (!TestNotNull(TEXT("travel probe instance"),Pose)) { Probe->DestroyComponent(); return false; }

    struct FPath { const TCHAR* Label; int Forward, Right, Radius; bool Reverse = false; };
    const FPath Paths[] = {
        {TEXT("FL"),1,-1,0}, {TEXT("FR"),1,1,0}, {TEXT("BL"),-1,-1,0}, {TEXT("BR"),-1,1,0},
        {TEXT("ArcL"),0,-1,108}, {TEXT("ArcR"),0,1,108},
        {TEXT("NearBL"),-1,-1,108}, {TEXT("NearBR"),-1,1,108},
        {TEXT("FarFL"),1,-1,550}, {TEXT("FarFR"),1,1,550},
        {TEXT("NearFL"),1,-1,108}, {TEXT("NearFR"),1,1,108},
        {TEXT("Turn"),1,-1,108,true}, {TEXT("Reverse"),0,1,108,true},
        {TEXT("Back"),-1,0,0}, {TEXT("Left"),0,-1,0}, {TEXT("Right"),0,1,0}
    };
    for (const bool Fix : {false,true})
    {
        Pose->Compensate = Fix;
        for (const auto& Path : Paths)
        {
            S.Reset();
            S.Camera.Locked = true;
            S.P.Y = S.T.Y+Path.Radius;
            Pose->Travel = FTravelBlend{};
            constexpr double Dt = 1./60.;
            double Slip = 0, HipStep = 0, Root = 0;
            FVector Anchor = FVector::ZeroVector, Hip = FVector::ZeroVector;
            int Contact = -1, Count = 0;
            for (int I=0; I<36; ++I)
            {
                FInput Axes;
                const int Sign = Path.Reverse && (I/9)%2 ? -1 : 1;
                Axes.Forward = Path.Forward*Sign;
                Axes.Right = Path.Right*Sign;
                const FVector Before = S.P;
                if (Path.Radius) S.Advance(Axes,Dt);
                else
                {
                    S.Walking = true;
                    S.T = Before+FVector(0,-550,0);
                    S.P += FVector(Axes.Right,-Axes.Forward,0).GetSafeNormal()*S.Rules.Speed*Dt;
                    S.Clock += Dt;
                }
                if (Pose->Travel.Update(S,S.P-Before,Dt,false)!=EMove::Run) break;
                Pose->Sample(Run,EMove::Run,S,I==0,Clips);
                Probe->TickAnimation(0,false);
                Probe->RefreshBoneTransforms();
                const FVector Now = Probe->GetSocketLocation(TEXT("pelvis"));
                if (I) HipStep = FMath::Max(HipStep,(Now-Hip).Size());
                Hip = Now;
                Root = FMath::Max(Root,Probe->GetSocketLocation(TEXT("root")).Size());
                const double Phase = Pose->Travel.RunTime*60.;
                const int Half = FMath::FloorToInt((Phase+.0001)/18.);
                if (Phase-Half*18.<=6.0001)
                {
                    const auto Ankle = Probe->GetSocketLocation(Half%2 ? TEXT("foot_l") : TEXT("foot_r"));
                    const FVector Foot = S.P+S.Facing.Rotation().RotateVector(Ankle);
                    if (Contact!=Half) { Anchor=Foot; Contact=Half; }
                    Slip = FMath::Max(Slip,(Foot-Anchor).Size2D());
                    ++Count;
                }
            }
            AddInfo(FString::Printf(TEXT("TravelStep %s fix=%d stance=%d slip=%.3f hip=%.3f root=%.4f"),
                Path.Label,Fix,Count,Slip,HipStep,Root));
            TestTrue(TEXT("travel has support and zero root"),Count>=7 && Root<.1);
            if (Fix && !Path.Reverse)
                TestTrue(TEXT("travel stance error"),Slip<(Path.Radius ? 7. : .1));
        }
    }
    // Keep the original stance windows, independent of the runtime anchor.
    // Time the edges, not a rounded frame count (150 ms = 4.5 frames at 30 Hz).
    Pose->Compensate = true;
    for (int Hz : {30,60})
    for (bool Repeat : {false,true})
    {
        S.Reset();
        S.Camera.Locked = true;
        S.P.Y = S.T.Y+108;
        Pose->Travel = FTravelBlend{};
        const double Dt = 1./Hz;
        const FName Feet[] = {TEXT("foot_r"),TEXT("foot_l")};
        FVector PreviousFeet[2] = {}, Anchor = FVector::ZeroVector;
        double HipZ = 0, MaxHipZ = 0, Peak = 0, Low = 100, Slip = 0;
        int Contact = -1, Samples = 0;
        for (int I=0; I*Dt<(Repeat ? 1.8 : .45)-.000001; ++I)
        {
            FInput Axes;
            const int Segment = FMath::FloorToInt((I*Dt+.000001)/.15);
            Axes.Right = Segment && (!Repeat || Segment%2) ? -1 : 1;
            const FVector Before = S.P;
            S.Advance(Axes,Dt);
            TestTrue(TEXT("reverse stays running"),Pose->Travel.Update(S,S.P-Before,Dt,false)==EMove::Run);
            Near(TEXT("reverse radius"),S.Distance(),108);
            Pose->Sample(Run,EMove::Run,S,I==0,Clips);
            Probe->TickAnimation(0,false);
            Probe->RefreshBoneTransforms();
            const double Age = Pose->Travel.RunTime*60.;
            const int Half = FMath::FloorToInt((Age+.0001)/18.);
            const double NowZ = Probe->GetSocketLocation(TEXT("pelvis")).Z;
            if (Segment) MaxHipZ = FMath::Max(MaxHipZ,FMath::Abs(NowZ-HipZ));
            HipZ = NowZ;
            for (int J=0; J<2; ++J)
            {
                const FVector Foot = S.P+S.Facing.Rotation().RotateVector(Probe->GetSocketLocation(Feet[J]));
                if (Segment)
                {
                    Low = FMath::Min(Low,Foot.Z);
                    Peak = FMath::Max(Peak,(Foot-PreviousFeet[J]).Size());
                    if (J==Half%2 && Age-Half*18.<=6.0001)
                    {
                        if (Contact!=Half) { Anchor=Foot; Contact=Half; }
                        Slip = FMath::Max(Slip,(Foot-Anchor).Size2D());
                        ++Samples;
                    }
                }
                PreviousFeet[J] = Foot;
            }
        }
        AddInfo(FString::Printf(TEXT("TravelReverse hz=%d repeat=%d samples=%d slip=%.3f ankleStep=%.3f ankleLow=%.3f hipZStep=%.3f"),
            Hz,Repeat,Samples,Slip,Peak,Low,MaxHipZ));
        TestTrue(TEXT("reverse keeps support and stable heel"),Samples>=3 && Peak*Hz<1600 && Low>8. && MaxHipZ*Hz<100);
        TestTrue(TEXT("bounded reversal drift"),Slip<(Repeat ? (Hz==30 ? 10. : 25.) : 3.));
    }
    // Keep the whole first right-foot support window, including the idle
    // crossfade. TravelStep and TravelReverse deliberately start in Run.
    if (auto* Idle = LoadClip(TEXT("A_QY_Idle")))
    {
        struct FStartPath { const TCHAR* Label; int Forward, Right, Radius; double MaxSlip, MaxKneeSpeed; bool Lock; };
        const FStartPath Starts[] = {
            {TEXT("FreeW"),1,0,550,38,1150,false}, {TEXT("W"),1,0,550,38,1150,true},
            {TEXT("A"),0,-1,108,24,700,true}, {TEXT("D"),0,1,108,40,990,true}, {TEXT("S"),-1,0,108,19,640,true}
        };
        for (int Hz : {30,60})
        for (const FStartPath& Path : Starts)
        {
            S.Reset();
            S.Camera.Locked = Path.Lock;
            S.P.Y = S.T.Y+Path.Radius;
            Pose->Travel = FTravelBlend{};
            Pose->Sample(Idle,EMove::Idle,S,true,Clips);
            Probe->TickAnimation(0,false);
            Probe->RefreshBoneTransforms();
            const double Dt = 1./Hz;
            FInput Axes;
            Axes.Forward = Path.Forward;
            Axes.Right = Path.Right;
            FVector Anchor = FVector::ZeroVector, LastKnee = FVector::ZeroVector;
            double Slip = 0, Low = 100, Peak = 0;
            int Samples = 0;
            for (int I=0; I<=Hz*3/10; ++I)
            {
                const FVector Before = S.P;
                S.Advance(Axes,Dt);
                TestTrue(TEXT("start stays running"),Pose->Travel.Update(S,S.P-Before,Dt,false)==EMove::Run);
                Pose->Sample(Run,EMove::Run,S,false,Clips);
                Probe->TickAnimation(0,false);
                Probe->RefreshBoneTransforms();
                const FTransform Body(S.Facing.Rotation(),S.P);
                const FVector Ankle = Body.TransformPosition(Probe->GetSocketLocation(TEXT("foot_r")));
                const FVector Knee = Body.TransformPosition(Probe->GetSocketLocation(TEXT("calf_r")));
                if (I==0) Anchor = Ankle;
                else Peak = FMath::Max(Peak,(Knee-LastKnee).Size());
                LastKnee = Knee;
                if (Pose->Travel.RunTime<=.100001)
                {
                    Low = FMath::Min(Low,Ankle.Z);
                    Slip = FMath::Max(Slip,(Ankle-Anchor).Size2D());
                    ++Samples;
                }
            }
            AddInfo(FString::Printf(TEXT("TravelStart %s hz=%d samples=%d slip=%.3f ankleLow=%.3f kneeStep=%.3f"),
                Path.Label,Hz,Samples,Slip,Low,Peak));
            TestTrue(TEXT("start support kept"),Samples==1+Hz/10 && Low>8.6 && Slip<Path.MaxSlip);
            TestTrue(TEXT("no start knee snap"),Peak*Hz<Path.MaxKneeSpeed);
        }
    }
    Probe->DestroyComponent();
#endif
    return true;
}
#endif
