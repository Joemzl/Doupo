#include "Training/TrainingLoop.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Math/RandomStream.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingRecovery, "Doupo.M1.Recovery",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingRecovery::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    FLoop Initial;
    Initial.Camera.Framing.Legacy = false;
    Initial.Shoulder = 100;
    FString Error;
    if (!Initial.Initialize(Error)) { AddError(Error); return false; }

    for (const int Hz : {30,60,120})
    {
        for (const bool Dodge : {true,false})
        {
            FLoop Retry = Initial;
            Retry.Guide.Step = ELesson::Pull;
            FInput Pull;
            Pull.Attack = EMove::Pull;
            Retry.Advance(Pull,Dodge ? .65 : .95);
            TestTrue(TEXT("Interrupt inside arrival window"),Retry.Guide.Step==ELesson::Finish && Retry.ChainUntil>Retry.Clock);
            FInput Cancel;
            Cancel.Dodge = Dodge;
            Cancel.Forward = Dodge ? -1 : 0;
            if (!Dodge) Cancel.Attack = EMove::Punch1;
            Retry.Advance(Cancel,1./Hz);
            TestTrue(TEXT("Interrupted precedes Start and survives it"),
                Retry.Events.Num()>=2 && Retry.Events[0].Kind==TEXT("Interrupted") && Retry.Events[1].Kind==TEXT("Start") &&
                Retry.Guide.Step==ELesson::Pull && Retry.Guide.Hint.Contains(TEXT("连招中断")));
            for (int Frame=0; Frame<Hz; ++Frame) Retry.Advance({},1./Hz);
            TestTrue(TEXT("Interruption visible after first punch miss or landing"),Retry.Guide.Hint.Contains(TEXT("连招中断")));
            FInput Fresh;
            Fresh.Attack = EMove::Punch1;
            Retry.Advance(Fresh,1./Hz);
            TestTrue(TEXT("New valid action clears previous correction"),Retry.Guide.Hint.IsEmpty());
        }
        FLoop S = Initial;
        FString Trace;
        auto Play = [&](double Duration,FInput Keys = {})
        {
            while (Duration>1.e-8)
            {
                const double Dt = FMath::Min(1./Hz,Duration);
                S.Advance(Keys,Dt);
                for (const FCue& Event : S.Events)
                    Trace += FString::Printf(TEXT(" %s.%s@%.2f[%d]"),*Event.Kind.ToString(),
                        Doupo::Training::Name(Event.Move),Event.Clock,int32(S.Guide.Step));
                Duration -= Dt;
                // Hold movement axes, release every button and mouse delta.
                const double Fwd = Keys.Forward;
                const double Right = Keys.Right;
                Keys = {};
                Keys.Forward = Fwd;
                Keys.Right = Right;
            }
        };
        auto Press = [&](EMove Action,double Duration)
        {
            FInput Keys;
            Keys.Attack = Action;
            Play(Duration,Keys);
        };
        FInput W, Back, Lock, Into, Away, Mode, Side;
        Side.Right = 1;
        W.Forward = Into.Forward = 1;
        Back.Forward = Away.Forward = -1;
        Into.Dodge = Away.Dodge = Lock.Lock = Mode.Mode = true;

        Play(1,W);
        TestTrue(TEXT("Walk first, still needs a camera action"),S.Guide.Step==ELesson::Approach && S.Guide.Walked);
        Play(.1,Lock);
        TestTrue(TEXT("Lock after walking enters punching"),S.Guide.Step==ELesson::Punch);
        Press(EMove::Punch1,1.6);
        TestTrue(TEXT("Late second punch resets only the streak"),S.Guide.Punches==0 && S.Damage==25);
        Press(EMove::Punch1,.62);
        Press(EMove::Punch1,.62);
        Press(EMove::Punch1,1.05);
        TestTrue(TEXT("Three fresh hits recover"),S.Guide.Step==ELesson::Retreat && S.Damage==125);
        Play(.34,Into);
        TestTrue(TEXT("Blocked dodge keeps retreat step"),S.Guide.Step==ELesson::Retreat && S.Guide.Dodged);
        Play(.60,Back);
        TestTrue(TEXT("Walking out recovers"),S.Guide.Step==ELesson::Pull);
        Press(EMove::Pull,1.7);
        TestTrue(TEXT("Missed follow-up returns to pull"),S.Guide.Step==ELesson::Pull &&
            S.ChainUntil<0 && S.PullCD>0 && S.Damage==155);
        const double BeforeCD = S.PullCD, BeforeQi = S.Qi;
        Press(EMove::Pull,.10);
        TestTrue(TEXT("Immediate retry does not re-spend"),S.PullCD<BeforeCD && S.Qi>=BeforeQi && S.Damage==155);
        // GD-08 contact is 66 cm. Reach the rim before the second pull.
        Play(.60,Back);
        Play(4.1);
        Press(EMove::Pull,.62);
        TestTrue(TEXT("Second pull qualifies"),S.Guide.Step==ELesson::Finish && S.ChainUntil>S.Clock);
        Play(.40,Away);
        TestTrue(TEXT("Dodge cancels follow-up"),S.Guide.Step==ELesson::Pull && S.ChainUntil<0 && S.Chains==0);
        TestTrue(TEXT("Pinned against rim after repeated pulls"),S.P.Size2D()>=559.99 && S.Distance()<=220.001);
        Play(.6,Side);
        Play(.34,Back);
        TestTrue(TEXT("Strafe along the rim to reopen distance"),S.Distance()>220 && S.Distance()<=800);
        Play(4.26);
        Press(EMove::Pull,.59);
        Press(EMove::Burst,1.);
        if (S.Guide.Step!=ELesson::Complete || S.Chains!=1 || S.Damage!=270)
            AddError(FString::Printf(TEXT("Retry at %d Hz step=%d chains=%d damage=%d%s"),
                Hz,int32(S.Guide.Step),S.Chains,S.Damage,*Trace));
        Play(.04,Mode);
        TestTrue(TEXT("Free mode retains scene"),S.Guide.Step==ELesson::Free && S.BurstCD>0 && S.Hits==8);
        Play(.04,Mode);
        TestTrue(TEXT("Reopening does not reuse prior successes"),S.Guide.Step==ELesson::Approach &&
            S.Guide.Punches==0 && !S.Guide.Turned && !S.Guide.Walked && S.BurstCD>0);
        FInput Restart = Into;
        Restart.Mode = Restart.Reset = Restart.Lock = true;
        Restart.Attack = EMove::Burst;
        S.Advance(Restart,1./Hz);
        TestTrue(TEXT("Reset wins and clears old state"),S.Guide.Step==ELesson::Approach &&
            S.P==Initial.P && S.T==Initial.T && S.Move==EMove::Idle && S.Buffer==EMove::Idle &&
            S.BurstCD==0 && S.PullCD==0 && S.DodgeCD==0 && S.Qi==Initial.Qi && !S.Camera.Locked &&
            S.Hits==0 && S.Chains==0 && S.Events.Num()==1 && S.Events[0].Kind==TEXT("Reset"));
    }

    // Reproducible mixtures of held movement, key edges, mouse turns and frame stalls.
    // Check the public simulation state without injecting positions or advancing timers by hand.
    constexpr int Frames = 12000;
    int32 TotalHits = 0, TotalResets = 0;
    for (int32 Seed : {113,211,317})
    {
        FLoop S = Initial;
        FRandomStream Rng(Seed);
        int32 LastHitId = 0;
        FInput Axis;
        for (int Frame=0; Frame<Frames; ++Frame)
        {
            if (Frame%17==0)
            {
                Axis.Forward = Rng.RandRange(-1,1);
                Axis.Right = Rng.RandRange(-1,1);
            }
            FInput Input = Axis;
            Input.Lock = Rng.FRand()<.018;
            Input.Mode = Rng.FRand()<.01;
            Input.Reset = Rng.FRand()<.0015;
            Input.Dodge = Rng.FRand()<.028;
            Input.Yaw = Rng.FRandRange(-6.f,6.f);
            Input.Pitch = Rng.FRandRange(-1.5f,1.5f);
            const float Press = Rng.FRand();
            if (Press<.14f) Input.Attack = Press<.08f ? EMove::Punch1 : Press<.11f ? EMove::Pull : EMove::Burst;
            const double Dt = Frame%109==0 ? .166 : 1./Rng.RandRange(25,110);
            const double Before = S.Real;
            S.Advance(Input,Dt);
            if (Seed==317 && Frame>=5513 && Frame<=5516)
                AddInfo(FString::Printf(TEXT("M1Seam seed=317 frame=%d p=(%.4f,%.4f) gap=%.5f lock=%d"),
                    Frame,S.P.X,S.P.Y,Rocks()[1].Clearance(S.P)-40.,S.Camera.Locked));
            bool Valid = !S.P.ContainsNaN() && !S.T.ContainsNaN() && !S.Camera.Eye.ContainsNaN() &&
                !S.Camera.Angles.ContainsNaN() && S.P.Size2D()<=560.001 && S.T.Size2D()<=574.001 &&
                S.Distance()>=S.StopDistance-.001 && S.Qi>=0 && S.Qi<=S.Rules.QiMax+.001 &&
                S.Clock<=S.Real+.00001 && FMath::Abs(S.Real-(Input.Reset ? 0. : Before+Dt))<.00001;
            for (const FRock& Rock : Rocks())
            {
                const auto Clear = [&](const FVector& Position,double Radius)
                {
                    return Rock.Clearance(Position)>=Radius-.001;
                };
                Valid &= Clear(S.P,S.Rules.Radius) && Clear(S.T,26.);
            }
            for (const FCue& Event : S.Events)
            {
                Valid &= Event.Round==S.Round;
                if (Event.Kind==TEXT("Reset")) { ++TotalResets; LastHitId = 0; }
                if (Event.Kind==TEXT("Hit"))
                {
                    Valid &= Event.Id>LastHitId;
                    LastHitId = Event.Id;
                    ++TotalHits;
                }
            }
            if (!Valid)
            {
                AddError(FString::Printf(TEXT("M1 seed=%d frame=%d P=(%.3f %.3f) T=(%.3f %.3f) d=%.4f dt=%.6f consumed=%.6f"),
                    Seed,Frame,S.P.X,S.P.Y,S.T.X,S.T.Y,S.Distance(),Dt,S.Real-Before));
                return false;
            }
        }
    }
    TestTrue(TEXT("Random streams include hits and restarts"),TotalHits>=20 && TotalResets>=10);
    UE_LOG(LogTemp,Display,TEXT("M1Recovery rates=30,60,120 samples=%d hits=%d resets=%d"),3*Frames,TotalHits,TotalResets);
    return true;
}
#endif
