#include "Training/TrainingLoop.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"

namespace Doupo::Training
{
static bool ApplyHillCourt(const FJsonObject& Root,FLoop& Loop)
{
    constexpr auto Key=TEXT("training_hill_court");
    const TSharedPtr<FJsonObject>* Config=nullptr;
    const bool Specified=Root.HasField(Key);
    if (Specified && !Root.TryGetObjectField(Key,Config)) return false;
    auto Read=[&](const TCHAR* Field,double& Dest,double Default,double Low,double High,double Scale=1.)
    {
        double Value=Default;
        if (Specified && (!(*Config)->HasTypedField<EJson::Number>(Field) ||
            !(*Config)->TryGetNumberField(Field,Value))) return false;
        if (!FMath::IsFinite(Value) || Value<Low || Value>High) return false;
        Dest=Value*Scale;
        return true;
    };
    auto& Rig=Loop.Camera.Framing;
    Rig.Legacy=false;
    Rig.FarAngle=0;
    if (!Read(TEXT("lock_orbit_deg_per_sec"),Loop.OrbitLimit,180,1,720) ||
        !Read(TEXT("free_arm_m"),Rig.FreeArm,4.30,2.65,10,100) ||
        !Read(TEXT("lock_arm_m"),Rig.LockArm,4.85,2.65,10,100) ||
        !Read(TEXT("pivot_height_m"),Rig.Height,1.40,.5,3,100) ||
        !Read(TEXT("shoulder_right_m"),Loop.Shoulder,.85,-1.4,1.4,100) ||
        !Read(TEXT("close_yaw_deg"),Rig.CloseAngle,25,-90,90) ||
        !Read(TEXT("pitch_deg"),Rig.BasePitch,-14,-62,14) ||
        !Read(TEXT("fov_4_3_deg"),Rig.Fov,68,30,120) ||
        !Read(TEXT("punch_reach_m"),Loop.FistReach,1.10,.1,2,100) ||
        !Read(TEXT("post_stop_m"),Loop.StopDistance,.66,.66,1.08,100) ||
        !Read(TEXT("lesson_distance_m"),Loop.Guide.LessonDistance,1.40,.66,3,100)) return false;
    return Loop.Guide.LessonDistance>=Loop.StopDistance;
}

bool FLoop::ReadHillCourt()
{
    FString Json;
    TSharedPtr<FJsonObject> Root;
    if (!FFileHelper::LoadFileToString(Json,*(FPaths::ProjectDir()/TEXT("data/combat_params.json"))) ||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root) || !Root.IsValid() ||
        !ApplyHillCourt(*Root,*this)) return false;
    UE_LOG(LogTemp,Display,TEXT("M1HillCourt source=%s lesson=%.2f"),
        Root->HasField(TEXT("training_hill_court")) ? TEXT("json") : TEXT("PM28-defaults"),Guide.LessonDistance);
    return true;
}
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHillCourtConfig,"Doupo.M1.HillCourtConfig",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FHillCourtConfig::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    FLoop Loop;
    FJsonObject Root;
    TestTrue(TEXT("Legacy JSON fallback"),ApplyHillCourt(Root,Loop) && Loop.OrbitLimit==180);
    auto Section=MakeShared<FJsonObject>();
    Root.SetObjectField(TEXT("training_hill_court"),Section);
    TestFalse(TEXT("Incomplete overrides rejected"),ApplyHillCourt(Root,Loop));
    Section->SetNumberField(TEXT("lock_orbit_deg_per_sec"),210);
    Section->SetNumberField(TEXT("free_arm_m"),4.20);
    Section->SetNumberField(TEXT("lock_arm_m"),4.65);
    Section->SetNumberField(TEXT("pivot_height_m"),1.35);
    Section->SetNumberField(TEXT("shoulder_right_m"),.82);
    Section->SetNumberField(TEXT("close_yaw_deg"),23.);
    Section->SetNumberField(TEXT("pitch_deg"),-13.);
    Section->SetNumberField(TEXT("fov_4_3_deg"),69.);
    Section->SetNumberField(TEXT("punch_reach_m"),1.);
    Section->SetNumberField(TEXT("post_stop_m"),.70);
    Section->SetNumberField(TEXT("lesson_distance_m"),1.35);
    FString Error;
    if (!ApplyHillCourt(Root,Loop) || !Loop.Initialize(Error)) return false;
    FInput H;
    H.Mode=true;
    Loop.Advance(H,0.);
    Loop.Advance(H,0.);
    Loop.Reset();
    const auto& Rig=Loop.Camera.Framing;
    TestTrue(TEXT("Units survive initialization, mode and reset"),Loop.OrbitLimit==210 &&
        Loop.Camera.Arm==420 && FMath::IsNearlyEqual(Rig.LockArm,465.) && Rig.Height==135 && Loop.Shoulder==82 &&
        Rig.CloseAngle==23 && Loop.Camera.Pitch==-13 && Rig.Fov==69 &&
        Loop.Rules.Combo[0].Range==100 && Loop.StopDistance==70 && Loop.Guide.LessonDistance==135);
    Loop.Guide.Observe(136,true,true,0);
    TestTrue(TEXT("Custom lesson gate"),Loop.Guide.Step==ELesson::Approach);
    Loop.Guide.Observe(135,true,true,0);
    TestTrue(TEXT("Enter on boundary"),Loop.Guide.Step==ELesson::Punch);
    Section->SetNumberField(TEXT("post_stop_m"),.01);
    TestFalse(TEXT("Cannot shrink capsule"),ApplyHillCourt(Root,Loop));
    return true;
}
#endif
