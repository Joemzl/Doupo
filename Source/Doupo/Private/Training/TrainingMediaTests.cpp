#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Training/TrainingPawn.h"
#include "Misc/AutomationTest.h"
#include "Engine/Texture2D.h"
#include "Sound/SoundWave.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingMedia,"Doupo.M1.Media",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingMedia::RunTest(const FString& Parameters)
{
    const auto* Atlas = LoadObject<UTexture2D>(nullptr,
        TEXT("/Game/Doupo/UI/Training/T_TrainingAbilities.T_TrainingAbilities"));
    TestTrue(TEXT("original two-cell atlas"),Atlas && Atlas->Source.GetSizeX()==1774 &&
        Atlas->Source.GetSizeY()==887 && Atlas->SRGB);
    int Loaded = 0;
    for (const TCHAR* Key : {TEXT("Moonlit"),TEXT("Sleeve"),TEXT("Evade"),TEXT("Step"),
        TEXT("Tap"),TEXT("Hook"),TEXT("Strike"),TEXT("Gather"),TEXT("Slide"),TEXT("Catch"),
        TEXT("Charge"),TEXT("Burst"),TEXT("Complete")})
    {
        const auto* Wave = LoadObject<USoundWave>(nullptr,
            *FString::Printf(TEXT("/Game/Doupo/Audio/HillCourt/SW_%s.SW_%s"),Key,Key));
        const bool Bed = FCString::Strcmp(Key,TEXT("Moonlit"))==0;
        if (Wave && Wave->bLooping==Bed && Wave->NumChannels==(Bed ? 2 : 1) && Wave->Duration>0) ++Loaded;
        else AddError(FString::Printf(TEXT("Invalid clip %s"),Key));
    }
    TestEqual(TEXT("environment and actions"),Loaded,13);
    using namespace Doupo::VFX03;
    Router R;
    R.Reset(1);
    R.Event(1,1,0,Cue::PullWindup);
    R.Event(1,1,.18,Cue::PullStart);
    TestTrue(TEXT("travelling"),R.Active()==(Bit(Pull)|Bit(Thread)));
    R.Event(1,1,.21,Cue::Blocked);
    TestTrue(TEXT("blocked, no duplicate"),R.Active()==0 && !R.Event(1,1,.22,Cue::PullStart).Start);
    R.Event(1,2,.9,Cue::PullWindup);
    R.Event(1,2,1.08,Cue::HitPull);
    TestTrue(TEXT("near palm only"),R.Active()==Bit(Palm) && !R.Event(1,2,1.08,Cue::HitPull).Start);
    R.Event(1,3,1.2,Cue::Interrupt);
    TestTrue(TEXT("immediate cut"),!R.Active());
    R.Event(1,4,2.,Cue::HitBurst);
    R.Tick(2.22,false);
    TestEqual(TEXT("wave outlasts burst"),R.Active(),Bit(Wave));
    R.Reset(2);
    TestTrue(TEXT("reject stale events"),!R.Event(1,5,2.23,Cue::HitBurst).Start && !R.Active());
    return true;
}
#endif
