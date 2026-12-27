#include "TrainingContact.h"
#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Training/TrainingLoop.h"
#include "Misc/AutomationTest.h"
#include "Misc/PackageName.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingContactTest,"Doupo.M1.Contact",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FTrainingContactTest::RunTest(const FString& Parameters)
{
    using namespace Doupo::Training;
    if (!FParse::Param(FCommandLine::Get(),TEXT("M1ContactTest")))
    {
        AddInfo(TEXT("C3 disabled. Use -Mode Tests -FitA -ContactTest with prepared geometry."));
        return true;
    }
    FContactGeometry Geometry;
    if (!Geometry.Load(FPaths::ProjectSavedDir()/TEXT("CL12/C3")))
    {
        AddError(TEXT("C3 geometry missing or stale. Rebuild using Tools/Training/contact.py."));
        return false;
    }
    // The rope helix is recessed between turns. A continuous 26 cm band
    // incorrectly accepts the second and third cases below.
    bool End=false;
    TestTrue(TEXT("Rope crown"),Geometry.Probe({0,25.5,100},{0,-1,0},End) && !End);
    TestFalse(TEXT("Rope groove"),Geometry.Probe({0,25.5,102},{0,-1,0},End));
    TestFalse(TEXT("Backing above core"),Geometry.Probe({0,22.1,90},{0,-5,0},End));
    TestTrue(TEXT("Bare core"),Geometry.Probe({0,20,140},{},End) && End);
    TestFalse(TEXT("Air above wood"),Geometry.Probe({0,10,160.1},{0,-30,0},End));
    TestFalse(TEXT("Nail below wrap"),Geometry.Probe({0,20.1,80},{0,-8,0},End));
    const FString Mount=TEXT("/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01/");
    if (!FPackageName::MountPointExists(Mount))
        FPackageName::RegisterMountPoint(Mount,FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Mount.RightChop(6));
    static constexpr double Front[] = {84.94967,84.3535,85.2596};
    static constexpr double Time[] = {.22,.20,.32};
    for (int I=0; I<3; ++I)
    {
        const FString Key=FString::Printf(TEXT("A_QY_Punch%d"),I+1);
        const auto* Clip=LoadObject<UAnimSequence>(nullptr,*(Mount+Key+TEXT(".")+Key));
        if (!TestNotNull(TEXT("FitA reference punch"),Clip)) return false;
        const auto& Ref=Clip->GetSkeleton()->GetReferenceSkeleton();
        const bool Right=I==1;
        const int Bone=Ref.FindBoneIndex(Right ? TEXT("hand_r") : TEXT("hand_l"));
        const int Parent=Ref.FindBoneIndex(Right ? TEXT("lowerarm_r") : TEXT("lowerarm_l"));
        if (Bone==INDEX_NONE || Parent==INDEX_NONE || Ref.GetParentIndex(Bone)!=Parent) return false;
        FTransform Hand, Forearm=FTransform::Identity;
        const FAnimExtractContext Context(Time[I]*Clip->GetPlayLength()/(I==2 ? .88 : .62));
        Clip->GetBoneTransform(Hand,FSkeletonPoseBoneIndex(Bone),Context,false);
        for (int J=Parent; J!=INDEX_NONE; J=Ref.GetParentIndex(J))
        {
            FTransform Local;
            Clip->GetBoneTransform(Local,FSkeletonPoseBoneIndex(J),Context,false);
            Forearm*=Local;
        }
        Hand*=Forearm;
        const auto Query=[&](double Distance,double Height,double Yaw,double Step)
        {
            const FTransform Root(FRotator(0,Yaw-90,0),FVector(0,Distance,Height));
            return Geometry.Query(Right,Hand,Forearm,Root,Root.GetUnitAxis(EAxis::X)*Step);
        };
        const auto Test=Query(108,0,0,0);
        UE_LOG(LogTemp,Display,TEXT("M1C3Ref punch=%d t=%.3f front=%.6f expected=%.6f end=%u palmPair=%d"),
            I+1,Time[I],Test.Front,Front[I],Test.AtEnd,Test.PalmOrPair());
        TestTrue(TEXT("Compressed front within 0.003 cm"),FMath::Abs(Test.Front-Front[I])<.003);
        TestTrue(TEXT("Static contact without advance"),Test.AtEnd!=0 && Test.AtEnd==Test.During);
        TestFalse(TEXT("Beyond actual fist"),Query(112,0,0,32).During!=0);
        TestFalse(TEXT("High core narrower than rope"),Query(108,20,0,0).AtEnd!=0);
        TestFalse(TEXT("Over top"),Query(95,75,0,32).During!=0);
        TestFalse(TEXT("Off axis"),Query(108,0,35,0).During!=0);
    }
    return true;
}
#endif
