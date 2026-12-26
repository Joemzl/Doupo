#include "Combat/CombatRules.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

namespace Doupo::Combat
{
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDoupoCombatRulesTest,"Doupo.Core.CombatRules",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FDoupoCombatRulesTest::RunTest(const FString& Params)
{
    FRules R{};
    FString Error;
    if (!R.Read(Error)) { AddError(Error); return false; }
    TestEqual(TEXT("half-height cm"),R.HalfHeight,90.f);
    TestEqual(TEXT("speed cm/s"),R.Speed,600.f);
    TestTrue(TEXT("edge"),FAction::Intersects(R.Combo[0],FVector::ForwardVector,FVector(335,0,0),55));
    TestFalse(TEXT("out of reach"),FAction::Intersects(R.Combo[0],FVector::ForwardVector,FVector(336,0,0),55));
    TestFalse(TEXT("behind"),FAction::Intersects(R.Combo[0],FVector::ForwardVector,FVector(-100,0,0),55));
    FAction A;
    int Hits=0;
    auto Step=[&](float Dt, double T, FVector Aim=FVector::ForwardVector) {
        A.Advance(R,Dt,T,Aim,[](FVector){},[&](const FStrike&){ ++Hits; });
    };
    A.BufferUntil=.4;
    Step(.12f,.12);
    Step(.11f,.23,FVector::RightVector);
    Step(.02f,.25);
    TestTrue(TEXT("windup tracks and active locks"),A.Facing.Equals(FVector::RightVector));
    TestFalse(TEXT("cannot cancel active"),A.Dodge(R,FVector::RightVector,true));
    A.BufferUntil=.65;
    Step(.12f,.7);
    TestTrue(TEXT("real time expiry"),A.BufferUntil<0);
    A.BufferUntil=1.1;
    Step(.10f,.8);
    TestEqual(TEXT("before recovery midpoint"),A.Step,0);
    Step(.02f,.82);
    TestEqual(TEXT("after recovery midpoint"),A.Step,1);
    Step(.7f,1.52);
    TestTrue(TEXT("post recovery chain"),A.Chain>0 && Hits==2);
    Step(.56f,2.08);
    TestEqual(TEXT("chain timeout"),A.Step,-1);
    TestFalse(TEXT("air dodge"),A.Dodge(R,FVector::RightVector,false));
    TestTrue(TEXT("ground dodge"),A.Dodge(R,FVector::RightVector,true));
    Step(.22f,2.3);
    TestTrue(TEXT("regular invulnerable only"),A.Elapsed>R.Perfect && A.Invincible(R));
    Step(.04f,2.34);
    TestFalse(TEXT("iframe ends before dash"),A.Invincible(R));
    Step(.04f,2.38);
    TestFalse(TEXT("dash cooldown"),A.Dodge(R,FVector::RightVector,true));
    return true;
}
}
#endif
