#include "Training/TrainingLoop.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/SecureHash.h"

namespace Doupo::Training
{
static bool ApplyHillCourt(const FJsonObject& Root,FLoop& Loop)
{
    constexpr auto Key=TEXT("training_hill_court");
    const TSharedPtr<FJsonObject>* Config=nullptr;
    if (!Root.TryGetObjectField(Key,Config)) return false;
    auto Read=[&](const TCHAR* Field,double& Dest,double Low,double High,double Scale=1.)
    {
        double Value=0.;
        if (!(*Config)->HasTypedField<EJson::Number>(Field) ||
            !(*Config)->TryGetNumberField(Field,Value)) return false;
        if (!FMath::IsFinite(Value) || Value<Low || Value>High) return false;
        Dest=Value*Scale;
        return true;
    };
    auto& Rig=Loop.Camera.Framing;
    Rig.Legacy=false;
    Rig.FarAngle=0;
    if (!Read(TEXT("lock_orbit_deg_per_sec"),Loop.OrbitLimit,1,720) ||
        !Read(TEXT("free_arm_m"),Rig.FreeArm,2.65,10,100) ||
        !Read(TEXT("lock_arm_m"),Rig.LockArm,2.65,10,100) ||
        !Read(TEXT("pivot_height_m"),Rig.Height,.5,3,100) ||
        !Read(TEXT("shoulder_right_m"),Loop.Shoulder,-1.4,1.4,100) ||
        !Read(TEXT("close_yaw_deg"),Rig.CloseAngle,-90,90) ||
        !Read(TEXT("pitch_deg"),Rig.BasePitch,-62,14) ||
        !Read(TEXT("fov_4_3_deg"),Rig.Fov,30,120) ||
        !Read(TEXT("punch_reach_m"),Loop.FistReach,.1,2,100) ||
        !Read(TEXT("post_stop_m"),Loop.StopDistance,.66,1.08,100) ||
        !Read(TEXT("lesson_distance_m"),Loop.Guide.LessonDistance,.66,3,100)) return false;
    if (!Read(TEXT("near_lock_yaw_deg"),Rig.NearLock,0,90) ||
        !Read(TEXT("near_free_yaw_deg"),Rig.NearFree,0,90) ||
        !Read(TEXT("near_full_m"),Rig.Full,.66,3.,100) ||
        !Read(TEXT("near_end_m"),Rig.FadeEnd,.66,4.9,100) ||
        !Read(TEXT("dodge_follow_deg_per_sec"),Rig.Chase,48,720) ||
        Rig.Full>=Rig.FadeEnd || Rig.Full<Loop.StopDistance) return false;
    Rig.ConfiguredLens=true;
    return Loop.Guide.LessonDistance>=Loop.StopDistance;
}

bool FLoop::ReadHillCourt(const FString& Context)
{
    FString Json;
    TSharedPtr<FJsonObject> Root;
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectDir()/TEXT("data/combat_params.json"))) || Bytes.IsEmpty()) return false;
    // Compare the very buffer passed to the parser to the script's input,
    // including BOM and line endings. SHA256 is recorded by the launcher.
    FString SHA=TEXT("unmeasured"),Expected;
    const TCHAR* Cmd=FCommandLine::Get();
    FParse::Value(Cmd,TEXT("M1ConfigSHA256="),SHA);
    const bool Measured=FParse::Value(Cmd,TEXT("M1ConfigBytes="),Expected);
    const FString Actual=FMD5::HashBytes(Bytes.GetData(),Bytes.Num());
    if (Measured && !Actual.Equals(Expected,ESearchCase::IgnoreCase)) return false;
    FFileHelper::BufferToString(Json,Bytes.GetData(),Bytes.Num());
    if (
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Root) || !Root.IsValid() ||
        !ApplyHillCourt(*Root,*this)) return false;
    const auto& Rig=Camera.Framing;
    UE_LOG(LogTemp,Display,TEXT("M1HillCourt source=json sha256=%s bytesMatch=%d lesson=%.2f lock_orbit_deg_per_sec=%.2f free_arm_m=%.4f lock_arm_m=%.4f pivot_height_m=%.4f shoulder_right_m=%.4f close_yaw_deg=%.3f pitch_deg=%.3f fov_4_3_deg=%.3f punch_reach_m=%.4f post_stop_m=%.4f lesson_distance_m=%.4f near_lock_yaw_deg=%.3f near_free_yaw_deg=%.3f near_full_m=%.4f near_end_m=%.4f dodge_follow_deg_per_sec=%.3f md5=%s run=%s"),
        *SHA,Measured,Guide.LessonDistance,OrbitLimit,Rig.FreeArm/100.,Rig.LockArm/100.,Rig.Height/100.,
        Shoulder/100.,Rig.CloseAngle,Rig.BasePitch,Rig.Fov,FistReach/100.,StopDistance/100.,Guide.LessonDistance/100.,
        Rig.NearLock,Rig.NearFree,Rig.Full/100.,Rig.FadeEnd/100.,Rig.Chase,*Actual,*Context);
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
    TestFalse(TEXT("Missing section must fail"),ApplyHillCourt(Root,Loop));
    TestTrue(TEXT("Checked-in JSON accepted"),Loop.ReadHillCourt() && Loop.OrbitLimit>0);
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
    TestFalse(TEXT("Missing lens settings"),ApplyHillCourt(Root,Loop));
    Section->SetNumberField(TEXT("near_lock_yaw_deg"),62.);
    Section->SetNumberField(TEXT("near_free_yaw_deg"),44.);
    Section->SetNumberField(TEXT("near_full_m"),1.05);
    Section->SetNumberField(TEXT("near_end_m"),1.);
    Section->SetNumberField(TEXT("dodge_follow_deg_per_sec"),240.);
    TestFalse(TEXT("Reversed lens band"),ApplyHillCourt(Root,Loop));
    Section->SetNumberField(TEXT("near_end_m"),1.64);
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
        Rig.ConfiguredLens && Rig.NearLock==62 && Rig.NearFree==44 && Rig.Full==105 && Rig.FadeEnd==164 && Rig.Chase==240 &&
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
