#include "Training/TrainingLoop.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingFlightTests,"Doupo.M1.Flight",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingFlightTests::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    FLoop S;
    FString Error;
    if (!S.Initialize(Error)) { AddError(Error); return false; }
    FInput Jump, Dodge, Fist, Pull, Burst;
    Jump.Jump = true;
    Dodge.Dodge = true;
    Fist.Attack = EMove::Punch1;
    Pull.Attack = EMove::Pull;
    Burst.Attack = EMove::Burst;
    auto Near = [](double A, double B) { return FMath::Abs(A-B)<.001; };
    auto Event = [&](FName Kind) { return S.Events.ContainsByPredicate([&](const FCue& C){return C.Kind==Kind;}); };

    for (int Hz : {30,60,120})
    {
        auto Hold = [&](FInput Input, double Time)
        {
            while (Time>1.e-9)
            {
                const double Dt = FMath::Min(Time,1./Hz);
                S.Advance(Input,Dt);
                Time -= Dt;
                Input = FInput{Input.Forward,Input.Right};
            }
        };
        for (bool Lock : {false,true})
        {
            S.Reset();
            S.Camera.Locked = Lock;
            Hold(Jump,.275);
            TestTrue(TEXT("B9 apex"),S.Airborne && Near(S.Feet().Z,90) && Near(S.VerticalSpeed,0));
            FInput Both = Jump;
            Both.Dodge = true;
            S.Advance(Both,.01);
            TestTrue(TEXT("B9 reject second jump and air dodge"),Event(TEXT("JumpDenied")) &&
                Event(TEXT("AirDodgeDenied")) && S.DodgeCD==0 && !S.Invulnerable() && S.Id==0);
            Hold({},.264);
            S.Advance(Dodge,.01);
            TestTrue(TEXT("B9 split at landing, no deferred dodge"),Event(TEXT("Land")) && Near(S.LandedAt,.55) &&
                !S.Airborne && S.Height==0 && S.VerticalSpeed==0 && S.Stage==EStage::Ready && S.DodgeCD==0);
            S.Advance(Dodge,0);
            TestTrue(TEXT("B9 fresh dodge allowed"),S.Invulnerable());
            S.Reset();
            S.Camera.Locked = Lock;
            FInput Walk = Jump;
            Walk.Forward = 1;
            Hold(Walk,.60);
            TestTrue(TEXT("C6 continue after landing"),Near(S.Distance(),190) && S.Walking && !S.Airborne);
            S.Reset();
            S.Camera.Locked = Lock;
            S.P.Y = S.T.Y+140;
            Hold(Walk,.33);
            TestTrue(TEXT("B9 post sweep"),S.Airborne && Near(S.Distance(),66));
            S.Reset();
            S.Camera.Locked = Lock;
            Walk.Forward = -1;
            Hold(Walk,.5);
            TestTrue(TEXT("B9 rim sweep"),S.Airborne && Near(S.P.Y,560));
            FInput Reset = Both;
            Reset.Reset = Reset.Mode = true;
            Reset.Attack = EMove::Pull;
            S.Advance(Reset,.04);
            TestTrue(TEXT("A4 reset priority in flight"),S.Events.Num()==1 && Event(TEXT("Reset")) &&
                !S.Camera.Locked && S.Camera.Lift==0 && !S.Airborne && S.Height==0 && S.VerticalSpeed==0 &&
                S.LandedAt<0 && S.Buffer==EMove::Idle && S.Guide.Step==ELesson::Approach && S.Qi==50);

            S.Reset();
            S.Camera.Locked = Lock;
            S.P.Y = S.T.Y+140;
            FInput Back;
            Back.Forward = -1;
            Hold(Back,.05);
            TestTrue(TEXT("C5 held S keeps chest toward post"),S.Facing.Y<-.999);
            Back.Dodge = true;
            Hold(Back,.28);
            TestTrue(TEXT("C5 held retreat"),Near(S.Distance(),620) && S.Facing.Y<-.999);
            Hold(Pull,.45);
            TestTrue(TEXT("C5 retreat into pull"),S.Hits==1 && Near(S.Distance(),220));
            for (int Sign : {-1,1})
            {
                S.Reset();
                S.Camera.Locked = Lock;
                FInput Side = Dodge;
                Side.Right = Sign;
                S.P.Y = 0;
                S.Camera.Follow = S.P;
                Hold(Side,.28);
                TestTrue(TEXT("lateral push"),S.DodgeDir==(Sign<0 ? EDodgeDir::Left : EDodgeDir::Right));
                TestTrue(TEXT("C5 side dodge keeps facing"),Near(S.P.X,Sign*450) &&
                    (Lock ? (S.Facing | (S.T-S.P).GetSafeNormal2D())>.999 : S.Facing.Y<-.999));
            }
        }
        S.Reset();
        Hold(Jump,.10);
        Hold(Pull,.31);
        TestTrue(TEXT("B9 airborne arrival"),S.Hits==1 && S.Airborne && Near(S.T.Y,130) && Near(S.P.Y,350));
        S.Advance(Burst,0);
        const double Deadline = S.BufferedUntil;
        S.Advance(Dodge,.01);
        TestTrue(TEXT("air dodge preserves queued burst"),S.Buffer==EMove::Burst && S.BufferedUntil==Deadline && S.DodgeCD==0);
        Hold({},.85);
        TestTrue(TEXT("B9 single burst across landing"),!S.Airborne && Near(S.LandedAt,.55) &&
            Near(S.Started,.483125) && S.Hits==2 && S.Chains==1 && S.Id==2 && S.Damage==85 && Near(S.Qi-S.Regen,0));
        S.Reset();
        S.T.Y=130;
        Hold(Jump,.10);
        Hold(Burst,.29);
        TestTrue(TEXT("B9 air burst"),S.Hits==1 && Near(S.Distance(),170) && S.Airborne);
        Hold({},.8);
        TestTrue(TEXT("B9 burst is not replayed"),S.Hits==1 && S.Damage==55 && S.Id==1 && Near(S.Qi-S.Regen,20));
        S.Reset();
        S.P.Y = S.T.Y+140;
        TArray<FCue> Trace;
        auto Record = [&](FInput Input, double Time)
        {
            while (Time>1.e-9)
            {
                const double Dt = FMath::Min(Time,1./Hz);
                S.Advance(Input,Dt);
                Trace.Append(S.Events.GetData(),S.Events.Num());
                Time -= Dt;
                Input = {};
            }
        };
        Record(Jump,.35);
        Record(Fist,1.);
        const FName Order[] = {"Jump","Apex","Start","Land","Hit"};
        const double At[] = {0,.275,.35,.55,.57};
        TestEqual(TEXT("B9 complete event trace"),Trace.Num(),5);
        for (int I=0; I<Trace.Num() && I<5; ++I)
        {
            const FCue& C = Trace[I];
            TestTrue(TEXT("B9 exact ordering and attack identity"),C.Kind==Order[I] && Near(C.Clock,At[I]) &&
                (I<2 ? C.Id==0 : C.Id==1 && C.Move==EMove::Punch1));
            AddInfo(FString::Printf(TEXT("M1Cross hz=%d seq=%d kind=%s id=%d t=%.6f z=%.4f hits=%d"),
                Hz,I,*C.Kind.ToString(),C.Id,C.Clock,C.Player.Z,C.Hits));
        }
        TestTrue(TEXT("B9 single landed impact"),S.Hits==1 && S.Id==1 && !S.Airborne);
        for (double Start : {.055,.28,.35})
        {
            S.Reset();
            S.P.Y=S.T.Y+140;
            Hold(Jump,Start);
            Hold(Fist,1.);
            TestTrue(TEXT("B9 sample height only once"),S.Id==1 && S.Hits==int(Start>.1) && !S.Airborne);
        }
        S.Reset();
        S.P.Y=S.T.Y+140;
        S.FistBand[0] = FVector2D(70,80);
        Hold(Jump,.055);
        Hold(Fist,.24);
        TestTrue(TEXT("C3 top edge inclusive"),S.Hits==1);
        S.FistBand[0] = FVector2D(100,120);
        for (int Reach : {70,82,108,110})
        for (int Distance : {127,140,168,169})
        {
            S.Reset();
            S.P.Y = S.T.Y+Distance;
            S.Rules.Combo[0].Range = Reach;
            Hold(Fist,.23);
            TestTrue(TEXT("C3 first contact after sweep"),Near(S.Distance(),Distance-32) && S.Hits==int(Distance-32<=Reach+26));
            AddInfo(FString::Printf(TEXT("M1Case case=C3 hz=%d reach=%d d=%d surface=%.3f hits=%d mesh=unverified"),
                Hz,Reach,Distance,S.Distance()-26,S.Hits));
        }
        S.Reset();
        S.P.Y = S.T.Y+140;
        for (int I=0; I<3; ++I)
        {
            Hold(Fist,.63);
            TestTrue(TEXT("B1 three separate lunges"),Near(S.Distance(),I==0 ? 108 : I==1 ? 82 : 66));
        }
        FInput Back = Dodge;
        Back.Forward = -1;
        Hold(Back,.28);
        TestTrue(TEXT("C5 third into retreat"),Near(S.Distance(),516) && S.Damage==100);
        Hold(Pull,.36);
        TestTrue(TEXT("C5 interlock"),Near(S.T.Y,96) && S.Hits==4);
        AddInfo(FString::Printf(TEXT("M1Case case=B9,C5,C6 hz=%d window=0.55 peak=90 post=66 rim=560 after3=516 targetY=%.3f"),Hz,S.T.Y));
    }
    return true;
}
#endif
