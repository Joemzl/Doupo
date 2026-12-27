#include "TrainingReplay.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingPractice,"Doupo.M1.Practice",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingPractice::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    // B7. Inspect the input edge before the first frame's passive regeneration.
    FLoop Limits;
    FString InitError;
    if (!Limits.Initialize(InitError)) { AddError(InitError); return false; }
    for (const EMove Skill : {EMove::Pull, EMove::Burst})
    {
        const double Cost = Skill==EMove::Pull ? 20. : 30.;
        const double Cooldown = Skill==EMove::Pull ? 5. : 7.;
        FInput Use;
        Use.Attack = Skill;
        Limits.Reset();
        Limits.Qi = Cost-1;
        Limits.Advance(Use,0.);
        TestTrue(TEXT("Under threshold: no cost or timer, no buffered cast"),
            Limits.Qi==Cost-1 && Limits.Id==0 && Limits.PullCD==0 && Limits.BurstCD==0 &&
            Limits.Buffer==EMove::Idle && Limits.Events.Num()==1 && Limits.Events[0].Kind==TEXT("Exhausted"));
        Limits.Advance({},.5);
        TestTrue(TEXT("Recovery does not cast without a new input"),
            Limits.Move==EMove::Idle && FMath::IsNearlyEqual(Limits.Qi,Cost+.5));
        Limits.Reset();
        Limits.Qi = Cost;
        Limits.Advance(Use,0.);
        TestTrue(TEXT("Exact threshold: one cast consumes all qi and only its own timer starts"),
            Limits.Move==Skill && Limits.Id==1 && Limits.Qi==0 &&
            Limits.PullCD==(Skill==EMove::Pull ? Cooldown : 0.) &&
            Limits.BurstCD==(Skill==EMove::Burst ? Cooldown : 0.));
    }
    Limits.Reset();
    Limits.Qi = 99;
    Limits.Advance({},1.);
    TestTrue(TEXT("Passive gain stops at the cap"),Limits.Qi==100 && Limits.Regen==1);
    Limits.Reset();
    Limits.Qi = 99;
    Limits.P = Limits.T+FVector(0,108,0);
    FInput Fist;
    Fist.Attack = EMove::Punch1;
    Limits.Advance(Fist,.3);
    TestTrue(TEXT("A hit at the cap cannot bank extra qi"),
        Limits.Qi==100 && Limits.Hits==1 && Limits.Regen>0 && Limits.Regen<1);

    // A backward whiff carries the player away. Walk back into reach while
    // the old series is still open. Only a new 1-2-3 can pass the lesson.
    Limits.Reset();
    Limits.Guide.Step = ELesson::Punch;
    Limits.P = Limits.T+FVector(0,108,0);
    Limits.Camera.Yaw = 90;
    Limits.Advance(Fist,.65);
    TestTrue(TEXT("Miss at close range: no credit, only passive qi, ask to reorient"),
        !Limits.Hits && Limits.Guide.Punches==0 && Limits.Guide.Hint.Contains(TEXT("面向木桩")) &&
        FMath::IsNearlyEqual(Limits.Qi,50.+Limits.Regen));
    const double AfterMiss = Limits.Distance();
    FInput Return;
    Return.Lock = true;
    Return.Forward = 1.;
    Limits.Advance(Return,.15);
    TestTrue(TEXT("Lock and step back into contact before following up"),
        AfterMiss>Limits.StopDistance && Limits.Distance()<=Limits.StopDistance+.001 &&
        Limits.Camera.Locked && Limits.LastPunch==1);
    Limits.Advance(Fist,.31);
    TestTrue(TEXT("Hit on second punch cannot start a fresh three-punch lesson"),
        Limits.Hits==1 && !Limits.Guide.Punches && Limits.Guide.Hint.Contains(TEXT("停一拍")));
    Limits.Advance({},1.5);
    for (int Index=1; Index<=3; ++Index)
    {
        Limits.Advance(Fist,.62);
        TestEqual(TEXT("Count only a fresh complete series"),Limits.Guide.Punches,Index);
    }
    TestTrue(TEXT("Whiff and recovery keep every credited hit"),
        Limits.Hits==4 && Limits.Damage==130 && Limits.Guide.Step==ELesson::Retreat);
    AddInfo(FString::Printf(TEXT("M1Limits pull=19/20 burst=29/30 cap=100 afterMiss=%.2f missRecovery=%d/%d"),
        AfterMiss,Limits.Hits,Limits.Damage));

    for (int Hz : {30,60,120})
    {
        FLoop S;
        FString Error;
        if (!S.Initialize(Error)) { AddError(Error); return false; }
        bool Interrupted = false, Broken = false, Recovered = false, SideL = false, SideR = false;
        int Pulls = 0, Resets = 0, Clears = 0;
        for (int Frame=0; Frame<22*Hz; ++Frame)
        {
            const double T = double(Frame)/Hz;
            FInput In = PracticeInput(T,1./Hz);
            if (In.Reset)
            {
                ++Resets;
                TestTrue(TEXT("Reset only after recovering and switching to free play"),
                    Recovered && S.Guide.Step==ELesson::Free && S.Round==1);
            }
            S.Advance(In,1./Hz);
            if (T<4.)
            {
                SideL |= S.P.X<-230;
                SideR |= S.P.X>230;
            }
            if (Frame==Hz*4)
                TestTrue(TEXT("Return to centre after two locked arcs"),
                    SideL && SideR && FMath::Abs(S.P.X)<.01 && FMath::Abs(S.Distance()-250)<.01);
            for (const FCue& C : S.Events)
            {
                if (C.Kind==TEXT("Break"))
                    Broken |= S.Guide.Step==ELesson::Punch && !S.Guide.Punches && S.Hits==1 &&
                        S.Guide.Hint.Contains(TEXT("重新打出三拳"));
                if (C.Kind==TEXT("Arrive") && S.Round==1) ++Pulls;
                if (C.Kind==TEXT("Interrupted"))
                    Interrupted |= S.Guide.Step==ELesson::Pull && S.Hits==5 && S.Damage==155 &&
                        S.Guide.Hint.Contains(TEXT("退开再用吸掌"));
                if (C.Kind==TEXT("Chain"))
                {
                    ++Clears;
                    if (S.Round==1)
                        Recovered = Broken && Interrupted && S.Guide.Step==ELesson::Complete &&
                            S.Hits==7 && S.Damage==240 && S.Chains==1 && Pulls==2;
                }
            }
        }
        TestTrue(TEXT("Recover both windows in the same lesson"),Recovered && Resets==1 && Clears==2);
        TestTrue(TEXT("Free practice after one reset"),S.Guide.Step==ELesson::Free &&
            S.Round==2 && S.Hits==2 && S.Damage==85 && S.Chains==1);
        AddInfo(FString::Printf(TEXT("M1Practice hz=%d arcs=%d break=%d expired=%d recovered=%d resets=%d chains=%d"),
            Hz,SideL && SideR,Broken,Interrupted,Recovered,Resets,Clears));
    }
    return true;
}
#endif
