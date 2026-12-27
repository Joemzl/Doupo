#include "Training/TrainingLoop.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingBoundaryTests, "Doupo.M1.Boundaries",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingBoundaryTests::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    FLoop Initial;
    Initial.Camera.Framing.Legacy = false;
    Initial.Shoulder = 45;
    FString Error;
    if (!Initial.Initialize(Error)) { AddError(Error); return false; }
    TestTrue(TEXT("GD-06 live standoff and fist reach"),Initial.StopDistance==66 &&
        Initial.FistReach==110 && Initial.Rules.Combo[0].Range==110);

    for (int32 Hz : {30,60,120})
    {
        FLoop S = Initial;
        TArray<FName> Seen;
        // End the last tick exactly on each input boundary. Only movement
        // axes are held across ticks, matching the controller's edge inputs.
        auto Play = [&](double Seconds, FInput Input = {})
        {
            Seen.Reset();
            while (Seconds>1.e-9)
            {
                const double Dt = FMath::Min(Seconds,1./Hz);
                S.Advance(Input,Dt);
                for (const FCue& Cue : S.Events) Seen.Add(Cue.Kind);
                Input = FInput{Input.Forward,Input.Right};
                Seconds -= Dt;
            }
        };
        auto Press = [&](EMove Action, double Seconds)
        {
            FInput Input;
            Input.Attack = Action;
            Play(Seconds,Input);
        };
        auto Near = [](double Actual, double Expected) { return FMath::Abs(Actual-Expected)<.0001; };

        // A2 / A4. Derive six interruptible states by playing, including
        // walking onto the previous target centre after a successful pull.
        int32 Resets = 0;
        bool Crossed = false;
        FInput ForwardDodge;
        ForwardDodge.Forward = 1;
        ForwardDodge.Dodge = true;
        for (bool Free : {false,true})
        {
            FInput Toggle;
            Toggle.Mode = true;
            for (int32 Phase=0; Phase<6; ++Phase)
            {
                S = Initial;
                if (Free) Play(1./Hz,Toggle);
                const ELesson Expected = Free ? ELesson::Free : ELesson::Approach;
                switch (Phase)
                {
                case 5:
                {
                    FInput Jump;
                    Jump.Jump = true;
                    Play(.275,Jump);
                    TestTrue(TEXT("A4 in flight"),S.Airborne && Near(S.Height,90));
                    break;
                }
                case 0:
                    Press(EMove::Pull,.21);
                    TestTrue(TEXT("A4 moving target"),S.Stage==EStage::Travel && S.T.Y>-200 && S.T.Y<130);
                    break;
                case 1:
                    Press(EMove::Pull,.30);
                    TestTrue(TEXT("A4 arrival hit stop"),S.Stop>0 && S.Hits==1 && S.ChainUntil>S.Clock);
                    break;
                case 2:
                    Press(EMove::Pull,.20);
                    Press(EMove::Burst,.32);
                    TestTrue(TEXT("A4 burst queued and started"),S.Move==EMove::Burst && S.Stage==EStage::Windup && S.Following);
                    break;
                case 3:
                    Play(.125,ForwardDodge);
                    TestTrue(TEXT("A4 dodge active"),S.Stage==EStage::Dodge && S.Invulnerable());
                    break;
                case 4:
                    Press(EMove::Pull,1.);
                    Play(.30,{0,1});
                    Play(550./600.,{1});
                    Play(.30,{0,-1});
                    TestTrue(TEXT("A4 former target position"),S.P.Equals(Initial.T,.001) && Near(S.T.Y,130));
                    break;
                }
                const FLoop Before = S;
                if (Phase==4)
                {
                    Play(.1,{0,-1});
                    Crossed = Near(S.P.X,-60) && Near(S.P.Y,-200);
                    TestTrue(TEXT("A2 walk through former target position"),Crossed);
                    Play(30.);
                    TestTrue(TEXT("A3 pulled target remains after 30s"),Near(S.T.Y,130));
                }
                for (int32 Extra=0; Extra<5; ++Extra)
                {
                    S = Before;
                    FInput Reset;
                    Reset.Reset = true;
                    Reset.Mode = Extra==1;
                    Reset.Dodge = Extra==2;
                    if (Extra==3) Reset.Attack = EMove::Burst;
                    if (Extra==4) Reset.Attack = EMove::Punch1;
                    S.Advance(Reset,1./Hz);
                    const bool Restored = S.Round==Before.Round+1 && S.Guide.Step==Expected &&
                        S.P==Initial.P && S.T==Initial.T && S.Camera.Eye==Initial.Camera.Eye && !S.Camera.Locked &&
                        S.Events.Num()==1 && S.Events[0].Kind==TEXT("Reset") &&
                        S.Stage==EStage::Ready && S.Move==EMove::Idle && S.Buffer==EMove::Idle && S.ChainUntil<0 &&
                        S.Stop==0 && S.Trauma==0 && S.Qi==50 && !S.Following && S.Clock==0 && S.Real==0 &&
                        S.Hits==0 && S.Damage==0 && S.Chains==0 && S.PullCD==0 && S.BurstCD==0 && S.DodgeCD==0;
                    FLoop Retry = S;
                    FInput Cast;
                    Cast.Attack = EMove::Pull;
                    Retry.Advance(Cast,1./Hz);
                    const bool Fresh = Retry.Move==EMove::Pull && Retry.Id==1 && Retry.Started==0 &&
                        Retry.Events.Num()==1 && Retry.Events[0].Kind=="Start" && Retry.Events[0].Round==S.Round;
                    Retry.Advance({},.36);
                    TestTrue(TEXT("A4 next frame recast"),Fresh && Retry.Hits==1 && Retry.T.Y==130 &&
                        Retry.Chains==0 && !Retry.Airborne && Retry.DodgeCD==0);
                    if (!Extra) AddInfo(FString::Printf(TEXT("M1Retry hz=%d free=%d phase=%d fresh=%d hits=%d y=%.3f"),
                        Hz,Free,Phase,Fresh,Retry.Hits,Retry.T.Y));
                    // Holding a button does not produce another press edge.
                    Play(2.);
                    if (!Restored || !Seen.IsEmpty() || S.Id!=0 || S.P!=Initial.P || S.T!=Initial.T ||
                        S.Guide.Step!=Expected || S.Hits || S.Camera.Locked || !Near(S.Qi,56))
                        AddError(FString::Printf(TEXT("A4 hz=%d free=%d phase=%d extra=%d"),Hz,int(Free),Phase,Extra));
                    else ++Resets;
                }
            }
        }

        S = Initial;
        Play(.19,ForwardDodge);
        TestTrue(TEXT("B2 early dodge"),S.Perfect() && S.Invulnerable());
        Play(.04);
        TestTrue(TEXT("B2 normal dodge"),!S.Perfect() && S.Invulnerable());
        Play(.03);
        TestTrue(TEXT("B2 unprotected landing"),S.Stage==EStage::Dodge && !S.Invulnerable());
        Play(.02);
        const double Moved = Initial.P.Y-S.P.Y;
        TestTrue(TEXT("B2 front dodge reaches 100"),Near(Moved,450) && Near(S.Distance(),100));

        S = Initial;
        S.P.Y = S.T.Y+140;
        FInput Escape;
        Escape.Dodge = true;
        Escape.Forward = -1;
        Press(EMove::Punch1,.10);
        Play(.15,Escape);
        TestTrue(TEXT("B2 windup rejects dodge"),Seen.Contains(TEXT("DodgeDenied")) &&
            S.Stage==EStage::Active && S.Hits==1 && Near(S.Distance(),108));
        Escape.Attack = EMove::Punch1;
        Play(.15,Escape);
        TestTrue(TEXT("B2 active rejects dodge, retains next punch"),Seen.Contains(TEXT("DodgeDenied")) &&
            S.Stage==EStage::Recovery && S.Buffer==EMove::Punch1);
        Escape.Attack = EMove::Idle;
        Play(.10,Escape);
        TestTrue(TEXT("B2 recovery cancel clears attack"),S.Stage==EStage::Dodge && S.Buffer==EMove::Idle);
        Play(1.);
        TestTrue(TEXT("B2 no delayed punch"),S.Id==2 && S.Hits==1 && S.Damage==25);

        // C5. Preserve the round and held orientation across three distinct actions.
        for (bool Rim : {false,true})
        {
            S = Initial;
            if (!Rim)
            {
                S.P = {115,-380,0};
                S.T = {115,-500,0};
            }
            else S.P.Y = 110;
            S.Camera.Follow = S.P;
            S.Camera.Locked = true;
            const int Round = S.Round;
            for (int N=1; N<=(Rim ? 3 : 2); ++N)
            {
                FInput Back;
                Back.Forward = -1;
                Back.Dodge = true;
                const double From = S.P.Y;
                Play(.28,Back);
                int Push = 0, Plant = 0;
                for (const FName Event : Seen)
                {
                    Push += Event=="DodgePush";
                    Plant += Event=="DodgePlant";
                }
                const int Expect = Rim && N==2 ? 0 : 1;
                AddInfo(FString::Printf(TEXT("M1Repeat hz=%d rim=%d round=%d id=%d travel=%.3f push=%d plant=%d"),
                    Hz,Rim,S.Round,S.Id,S.P.Y-From,Push,Plant));
                TestTrue(TEXT("C5 independent steps"),S.Round==Round && S.Id==N && Push==Expect && Plant==Expect &&
                    S.Facing.Y<-.999 && Near(S.P.Y-From,N==3 ? 240. : 450.*Expect));
                if (Rim && N==2) Play(.40,{1});
                Play(.55);
            }
        }

        // B3. Keep the sight-line and the moving target's wider sweep separate.
        int32 Pulls = 0;
        auto CheckPull = [&](FName Event, double Distance, int32 Hits)
        {
            const FVector Origin = S.P;
            Press(EMove::Pull,.55);
            if (Seen.Contains(Event) && S.P==Origin && S.Hits==Hits && S.Damage==30*Hits &&
                Near(S.Distance(),Distance) && Near(S.Qi-S.Regen,30) && Near(S.PullCD+S.Clock,5) &&
                (S.ChainUntil>=0)==(Event==TEXT("Arrive"))) ++Pulls;
            else AddError(FString::Printf(TEXT("B3 hz=%d case=%d expected=%s d=%.4f hits=%d"),Hz,Pulls,
                *Event.ToString(),S.Distance(),S.Hits));
        };
        for (int32 D : {220,221,800,801})
        {
            S = Initial;
            S.P.Y = 500;
            S.T.Y = S.P.Y-D;
            CheckPull(D==220 ? TEXT("Near") : D<=800 ? TEXT("Arrive") : TEXT("Far"),D<=800 ? 220 : D,D<=800);
        }
        for (int32 Angle : {25,26})
        {
            S = Initial;
            S.Camera.Yaw += Angle;
            CheckPull(Angle==25 ? TEXT("Arrive") : TEXT("Obstructed"),Angle==25 ? 220 : 550,Angle==25);
        }
        for (int32 X : {0,75})
        {
            S = Initial;
            S.P = FVector(X,20,0);
            S.T = FVector(X,-530,0);
            CheckPull(X ? TEXT("Blocked") : TEXT("Obstructed"),X ? 415.-RockShift()+(26.*FMath::Sqrt(93.*93.+50.*50.)-15.*93.)/50. : 550.,0);
        }

        // B5. Gap is measured in combat seconds. The input buffer instead
        // ages in real seconds, including the 50 ms of hit stop.
        int32 Chains[2]{};
        for (int32 I=0; I<2; ++I)
        {
            S = Initial;
            const double Gap = 1.+.01*I;
            Press(EMove::Pull,.283125+.0475+Gap);
            Press(EMove::Burst,.4);
            Chains[I] = S.Chains;
            TestTrue(TEXT("B5 inclusive end of follow-up"),Near(S.Started,.283125+Gap) && S.Hits==2 &&
                S.Damage==85 && S.Chains==1-I && Near(S.Qi,S.Regen));
        }
        int32 Buffered = 0;
        for (int32 I=0; I<3; ++I)
        {
            S = Initial;
            Press(EMove::Pull,I==0 ? .01 : .30);
            if (I==2)
            {
                Press(EMove::Punch1,.02);
                TestTrue(TEXT("B5 first buffered input"),S.Buffer==EMove::Punch1 && S.Stop>0);
            }
            Press(EMove::Burst,.9);
            const bool Valid = I==0 ? Seen.Contains(TEXT("Expired")) && S.Damage==30 &&
                S.BurstCD==0 && S.Chains==0 && Near(S.Qi-S.Regen,30) :
                Near(S.Started,.383125) && S.Hits==2 && S.Damage==85 && S.Chains==1 && Near(S.Qi,S.Regen);
            if (Valid && S.Buffer==EMove::Idle) ++Buffered;
        }
        TestTrue(TEXT("B5 expiry, hit-stop buffer and replacement"),Buffered==3);
        UE_LOG(LogTemp,Display,TEXT("M1Boundary hz=%d reset=%d through=%d dodge=%.0f pull=%d chain=%d/%d buffer=%d"),
            Hz,Resets,int(Crossed),Moved,Pulls,Chains[0],Chains[1],Buffered);
    }
    return true;
}
#endif
