#include "TrainingContact.h"
#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Training/TrainingLoop.h"
#include "Misc/AutomationTest.h"
#include "Misc/PackageName.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"
#include "Misc/Crc.h"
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
    const bool Trial=FParse::Param(FCommandLine::Get(),TEXT("M1FitA"));
    const bool Yield=!Trial || FParse::Param(FCommandLine::Get(),TEXT("M1Yield66"));
    auto Data=MakeShared<FContactGeometry>();
    auto& Geometry=*Data;
    if (!Geometry.Load(FPaths::ProjectDir()/TEXT("Config/Training/C3")))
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
    const FString OfficialRoot=TEXT("/Game/Doupo/Characters/XiaoYan/Teen/QingYi/");
    const FString Mount=Trial ? OfficialRoot+TEXT("Trials/FitA_v01/") : OfficialRoot;
    if (Trial && !FPackageName::MountPointExists(Mount))
        FPackageName::RegisterMountPoint(Mount,FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Mount.RightChop(6));
    static constexpr double Front[] = {84.94967,84.3535,85.2596};
    static constexpr double Time[] = {.22,.20,.32};
    for (int I=0; I<3; ++I)
    {
        const FString Key=FString::Printf(TEXT("A_QY_Punch%d"),I+1);
        auto* Clip=LoadObject<UAnimSequence>(nullptr,*(Mount+Key+TEXT(".")+Key));
        if (!TestNotNull(TEXT("Reference punch on active rig"),Clip)) return false;
        Clip->WaitOnExistingCompression();
        if (!TestTrue(TEXT("Base compression ready"),Clip->IsCompressedDataValid())) return false;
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
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectDir()/TEXT("Config/Training/C3/checks.bin"))) ||
        Bytes.Num()!=1512 || FCrc::MemCrc32(Bytes.GetData(),Bytes.Num())!=0x8c3e8a8a) return false;
    const FString Alt=Trial ? OfficialRoot+TEXT("Trials/FitB_v01/") : OfficialRoot;
    if (Trial && !FPackageName::MountPointExists(Alt))
        FPackageName::RegisterMountPoint(Alt,FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Alt.RightChop(6));
    auto Variant=MakeShared<FContactGeometry>();
    if (Yield && !Variant->Load(FPaths::ProjectDir()/TEXT("Config/Training/C3"),true)) return false;
    const auto& Runtime=Yield ? *Variant : Geometry;
    FMemoryReader Checks(Bytes);
    double Peak=0, CompressedPeak=0;
    int CompressedCases=0, Aerials=0;
    double AirPeak=0;
    while (!Checks.AtEnd())
    {
        int Punch, Air;
        double X, Expected;
        Checks << Punch << Air << X << Expected;
        const auto Result=Geometry.Strike(Punch,X,Air ? X+Time[Punch-1] : -1.,
            FTransform(FVector(0,500,0)),FVector::ZeroVector);
        Peak=FMath::Max(Peak,FMath::Abs(Result.Front-Expected));
        if (!Trial || FParse::Param(FCommandLine::Get(),TEXT("M1Arc")))
        {
            double Weight;
            const int Low=Geometry.ArcBand(X,Weight);
            const double T=X+Time[Punch-1], LandAge=T-.55;
            auto Load=[&](int Slot)
            {
                FString Key=Slot<0 ? FString::Printf(TEXT("A_QY_Punch%d"),Punch) :
                    FString::Printf(TEXT("A_QY_Arc%d_%03d"),Punch,Geometry.Bands[Slot]);
                bool Replacement=Yield && Slot==0;
                if (Air)
                {
                    Replacement=Slot==-1 && T<.55 && FParse::Param(FCommandLine::Get(),TEXT("M1C3"));
                    if (Slot==-1) Key=T<.55 ? TEXT("A_QY_Jump") : TEXT("A_QY_Land");
                    else if (Slot==-2) Key=TEXT("A_QY_Idle");
                    else Key=FString::Printf(TEXT("A_QY_AirPunch%d"),Punch);
                }
                const FString& Dir=Replacement ? Alt : Mount;
                auto* Seq=LoadObject<UAnimSequence>(nullptr,*(Dir+Key+TEXT(".")+Key));
                if (Seq) Seq->WaitOnExistingCompression();
                return Seq && Seq->IsCompressedDataValid() ? Seq : nullptr;
            };
            const auto* Base=Load(-1);
            const auto* A=Load(Low);
            const auto* B=Air ? Load(-2) : Load(Low+1);
            if (!Base || !A || !B) return false;
            const auto& Ref=Base->GetSkeleton()->GetReferenceSkeleton();
            const int Finger=Ref.FindBoneIndex(Punch==2 ? TEXT("hand_r") : TEXT("hand_l"));
            const int Spine=Ref.FindBoneIndex(TEXT("spine_01"));
            if (Spine<0 || Finger<0) return false;
            FTransform Wrist=FTransform::Identity, Arm=FTransform::Identity;
            bool Upper=true;
            for (int Bone=Finger; Bone>=0; Bone=Ref.GetParentIndex(Bone))
            {
                auto Sample=[&](const UAnimSequence* Clip,double Age=-1.)
                {
                    FTransform Local=Ref.GetRefBonePose()[Bone];
                    FAnimExtractContext Context(Age>=0 ? Age : Time[Punch-1]*Clip->GetPlayLength()/(Punch==3 ? .88 : .62));
                    Context.bEnforceCompressedDataSampling=true;
                    Clip->GetBoneTransform(Local,FSkeletonPoseBoneIndex(Bone),Context,false);
                    return Local;
                };
                FTransform Joint;
                if (Air)
                {
                    if (Upper) Joint=Sample(A);
                    else if (T<.55) Joint=Sample(Base,T);
                    else Joint.Blend(Sample(Base,FMath::Min(.2,LandAge)),Sample(B,LandAge),
                        FMath::SmoothStep(.10,.20,LandAge));
                }
                else Joint=Sample(Base);
                if (Upper && !Air)
                    Joint.SetRotation(FQuat::Slerp(Sample(A).GetRotation(),Sample(B).GetRotation(),Weight));
                Wrist*=Joint;
                if (Bone!=Finger) Arm*=Joint;
                if (Bone==Spine) Upper=false;
            }
            const double U=FMath::Clamp(T/.55,0.,1.);
            const FTransform Root(FRotator(0,-90,0),FVector(0,Air ? 108. : X,Air ? 360.*U*(1.-U) : 0.));
            const auto UE=Geometry.Query(Punch==2,Wrist,Arm,Root);
            const auto Clock=Runtime.Strike(Punch,X,Air ? T : -1.,Root,FVector::ZeroVector);
            const double Residual=FMath::Abs(UE.Front-Clock.Front);
            if (Air) { ++Aerials; AirPeak=FMath::Max(AirPeak,Residual); }
            else { ++CompressedCases; CompressedPeak=FMath::Max(CompressedPeak,Residual); }
            UE_LOG(LogTemp,Display,TEXT("M1C3Clip punch=%d d=%.3f w=%.5f ue=%.5f rule=%.5f residual=%.6f mask=%u ruleMask=%u"),
                Punch,X,Weight,UE.Front,Clock.Front,Residual,UE.AtEnd,Clock.AtEnd);
            TestEqual(TEXT("Compressed pose agrees on actual hit"),UE.PalmOrPair(),Clock.PalmOrPair());
        }
    }
    UE_LOG(LogTemp,Display,TEXT("M1C3Chain cases=63 peak=%.7f"),Peak);
    TestTrue(TEXT("Arc stock, interpolated, airborne and across landing"),Peak<.001);
    if (!Trial || FParse::Param(FCommandLine::Get(),TEXT("M1Arc")))
    {
        UE_LOG(LogTemp,Display,TEXT("M1C3Compressed count=%d peak=%.6f"),CompressedCases,CompressedPeak);
        UE_LOG(LogTemp,Display,TEXT("M1C3Air count=%d peak=%.6f"),Aerials,AirPeak);
        TestTrue(TEXT("Compressed airborne pose including landing"),Aerials==18 && AirPeak<.01);
        TestTrue(TEXT("All 45 Arc contact poses read back"),CompressedCases==45 && CompressedPeak<.01);
    }
    FLoop S;
    FString Error;
    S.FistGeometry=Yield ? Variant : Data;
    S.Camera.Framing.Legacy=false;
    if (!S.Initialize(Error)) { AddError(Error); return false; }
    // Exercise the same helper as the close-range lesson, without drawing HUD.
    for (bool Physical : {false,true})
    {
        auto Probe=S;
        if (!Physical) Probe.FistGeometry.Reset();
        Probe.P=Probe.T+FVector(0,140,0);
        TArray<double> Timings;
        int Count=0;
        for (int K=0; K<360; ++K)
        {
            Probe.Camera.Yaw=-90+K%11-5;
            const double Begin=FPlatformTime::Seconds();
            Count+=Probe.InReach(Probe.Rules.Combo[0]);
            Timings.Add((FPlatformTime::Seconds()-Begin)*1.e6);
        }
        Timings.Sort();
        UE_LOG(LogTemp,Display,TEXT("M1C3HUD geometry=%d samples=360 accept=%d p50us=%.3f p95us=%.3f maxus=%.3f"),
            Physical,Count,Timings[180],Timings[341],Timings.Last());
        TestTrue(TEXT("HUD query cannot advance clocks"),Probe.Clock==0 && Probe.Real==0 && !Probe.Hits && !Probe.Id);
    }
    FInput Punch,Jump;
    Punch.Attack=EMove::Punch1;
    Jump.Jump=true;
    TArray<uint32> Baseline;
    for (int Hz : {30,60,120})
    {
        int Line=0;
        bool Crossing=false;
        int HitCount=0;
        auto Play=[&](double Seconds,FInput Keys={})
        {
            while (Seconds>1.e-9)
            {
                const double Dt=FMath::Min(1./Hz,Seconds);
                S.Advance(Keys,Dt);
                if (Crossing)
                    for (const auto& Cue : S.Events)
                    {
                        UE_LOG(LogTemp,Display,TEXT("M1C3Event hz=%d round=%d id=%d event=%s t=%.8f real=%.8f damage=%d"),
                            Hz,Cue.Round,Cue.Id,*Cue.Kind.ToString(),Cue.Clock,Cue.Real,Cue.Damage);
                        if (Cue.Kind==TEXT("Hit"))
                        {
                            ++HitCount;
                            TestTrue(TEXT("Single hit on same punch after landing"),
                                Cue.Id==1 && FMath::Abs(Cue.Clock-.57)<1.e-6 && FMath::Abs(S.LandedAt-.55)<1.e-6);
                        }
                    }
                Seconds-=Dt;
                Keys={};
            }
        };
        auto One=[&](int D,int Angle,bool Lock,int Index,double JumpAt,double Turn)
        {
            S.Reset();
            Crossing=JumpAt==.35 && (D==127 || D==140 || D==108);
            HitCount=0;
            S.P=S.T+FVector(0,D,0);
            S.Camera.Locked=Lock;
            S.Camera.Yaw=-90+Angle;
            S.LastPunch=Index-1;
            if (JumpAt>=0) Play(JumpAt,Jump);
            if (JumpAt==0) S.Advance(Jump,0.);
            const FVector Origin=S.P;
            const bool Prompt=S.InReach(S.Rules.Combo[Index-1]);
            const double Windup=S.Rules.Combo[Index-1].Windup;
            Play(.10,Punch);
            const double Chosen=S.PunchFit.Distance;
            FInput Yaw;
            Yaw.Yaw=Turn;
            Play(Windup-.10+.00001,Yaw);
            const bool Pair=(S.EndParts&1) || (S.EndParts&(S.EndParts-1));
            const uint32 Fingerprint=S.EndParts+(S.SweptParts<<8)+(S.Hits<<16)+(int(S.SectorPass)<<17);
            if (Hz==30) Baseline.Add(Fingerprint);
            else TestTrue(TEXT("Identical masks and hits across clocks"),Baseline[Line]==Fingerprint);
            ++Line;
            UE_LOG(LogTemp,Display,TEXT("M1C3 hz=%d round=%d id=%d punch=%d start=%d angle=%d lock=%d jump=%.3f turn=%.1f fit=%.4f d=%.4f z=%.4f t=%.6f real=%.6f sector=%d end=%u swept=%u hit=%d damage=%d"),
                Hz,S.Round,S.Id,Index,D,Angle,Lock,JumpAt,Turn,Chosen,S.Distance(),S.Height,S.Clock,S.Real,
                S.SectorPass,S.EndParts,S.SweptParts,S.Hits,S.Damage);
            TestTrue(TEXT("Sector plus simultaneous palm or two distinct fingers"),S.PunchIndex()==Index &&
                S.PunchFit.Distance==Chosen && S.Hits==int(S.SectorPass && Pair));
            TestTrue(TEXT("No second move"),S.Distance()+.0001>=66 &&
                FVector::Dist2D(Origin,S.P)<=S.Rules.Combo[Index-1].Lunge+.001);
            if (JumpAt<0 && Turn==0)
                TestEqual(TEXT("B8 grounded punch prompt forecasts actual geometry"),Prompt,S.Hits!=0);
            if (JumpAt<0 && Index==1 && !Angle && !Turn)
                TestEqual(TEXT("C3 front boundary for this revision"),S.Hits,int(D<=141));
            if (D==140 && Angle==5 && !Lock && Index==1)
                TestTrue(TEXT("C3 one finger cannot score"),S.SectorPass && S.EndParts==32 && !S.Hits);
            if (Crossing)
            {
                TestEqual(TEXT("Contact at 127 only, no swept-only credit"),HitCount,int(D==127));
                if (D==108) TestTrue(TEXT("C3 sweep crosses but end misses"),S.SweptParts && !S.EndParts);
                Crossing=false;
            }
            if (JumpAt==.055) TestTrue(TEXT("C3 over top"),!S.Hits);
            if (FMath::Abs(Turn)==90 && !Lock)
                TestTrue(TEXT("C3 actual facing changes after selection"),!S.Hits && S.Distance()>D);
        };
        for (int D : {66,82,95,108,127,140,141,142,143,168,169})
        for (bool Lock : {false,true})
        for (int Angle : {0,-3,3,-5,5,-10,10,-15,15})
            One(D,Angle,Lock,1,-1,0);
        for (int Index : {2,3})
        for (int D : {66,82,95,108,127,140,141,142,143,168,169})
        for (int Angle : {0,-5,5,-10,10,-15,15})
            One(D,Angle,false,Index,-1,0);
        for (bool Lock : {false,true})
        {
            for (double Turn : {-90.,-15.,15.,90.}) One(140,0,Lock,1,-1,Turn);
            for (int D : {95,108,127,130,135,138,140})
            for (double JumpAt : {.055,.275,.30,.32,.35,.48,.54,.56})
                One(D,0,Lock,1,JumpAt,0);
            S.Reset();
            S.P=S.T+FVector(0,140,0);
            S.Camera.Locked=Lock;
            S.Guide.Step=ELesson::Punch;
            Play(.64,Punch);
            Play(.68,Punch);
            Play(1.1,Punch);
            UE_LOG(LogTemp,Display,TEXT("M1C3Combo hz=%d lock=%d hits=%d damage=%d d=%.3f"),Hz,Lock,S.Hits,S.Damage,S.Distance());
            TestTrue(TEXT("C3 three real hits and correct lesson"),S.Hits==3 && S.Damage==100 && S.Guide.Step==ELesson::Retreat);
        }
        // An actual rock crosses the punch path. Neither the predicted advance
        // nor the real step may ignore the capsule just to reach the target.
        S.Reset();
        S.P=FVector(-50,-255,0);
        S.T=FVector(-50,-395,0);
        const FVector Before=S.P;
        Play(.23,Punch);
        TestTrue(TEXT("Rock occludes punch"),!S.Hits && !S.SectorPass && S.P.Equals(S.PunchFit.End,.001) &&
            S.P.Y>=Before.Y-S.Rules.Combo[0].Lunge-.001);
        UE_LOG(LogTemp,Display,TEXT("M1C3Rock hz=%d origin=%.4f end=%.4f d=%.4f hit=%d"),Hz,Before.Y,S.P.Y,S.Distance(),S.Hits);
    }
    return true;
}
#endif
