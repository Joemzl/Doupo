#include "Training/TrainingPawn.h"
#include "TrainingAudio.h"
#include "TrainingCourt.h"
#include "TrainingContact.h"
#include "TrainingPose.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/Skeleton.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "HAL/FileManager.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"

namespace
{
template<class T>
T* TrainingAsset(const FString& Folder, const FString& Asset)
{
    const FString Package = Folder/Asset;
    if (!FPackageName::DoesPackageExist(Package)) return nullptr;
    T* Loaded = LoadObject<T>(nullptr,*(Package+TEXT(".")+Asset));
    UE_LOG(LogTemp,Display,TEXT("M1Asset requested=%s actual=%s"),*Package,*GetPathNameSafe(Loaded));
    // A redirect to an earlier trial or another outfit is not a valid take.
    return Loaded && Loaded->GetOutermost()->GetName()==Package && Loaded->GetName()==Asset ? Loaded : nullptr;
}
}

ATrainingPawn::ATrainingPawn()
{
    auto* Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("TrainingBody"));
    Capsule->InitCapsuleSize(40,90);
    Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    SetRootComponent(Capsule);
    CreateDefaultSubobject<UTrainingAudio>(TEXT("TrainingAudio"));
    Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("QingYi"));
    Body->SetupAttachment(RootComponent);
    Body->SetRelativeLocation(FVector(0,0,-90));
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Dummy = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WoodTarget"));
    Thread = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PullThread"));
    Wave = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GroundWave"));
    for (auto* Mesh : {Dummy.Get(),Thread.Get(),Wave.Get()})
    {
        Mesh->SetupAttachment(RootComponent);
        Mesh->SetAbsolute(true,true,true);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
    Wave->SetCastShadow(false);
    Wave->SetVisibility(false);
    Wave->SetCanEverAffectNavigation(false);
    Thread->SetCanEverAffectNavigation(false);
    Thread->SetCastShadow(false);
    Thread->SetVisibility(false);
}

void ATrainingPawn::PrepareScene()
{
    using namespace Doupo::Training;
    const FString Court = TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit");
    FString Character = TEXT("/Game/Doupo/Characters/XiaoYan/Teen/QingYi");
    bool Bake05=false, Trial = false, WearB = false, Wear02=false, Wear03=false, Hem05=false, PassSide=false, SampleCourt=false;
    FString Alternate=Character,Outfit=Character,PassFolder=Character,SampleName;
#if WITH_EDITOR
    Trial = FParse::Param(FCommandLine::Get(),TEXT("M1FitA"));
    Bake05=FParse::Param(FCommandLine::Get(),TEXT("M1CL05"));
    TrialBody=Trial || Bake05;
    if (Bake05)
    {
        const FString Alias=Character+TEXT("/");
        if (Trial || !Replay || !IsRunningGame() || !FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen")) ||
            FParse::Param(FCommandLine::Get(),TEXT("M1Fixture")) ||
            IFileManager::Get().DirectoryExists(*(FPaths::ProjectContentDir()/Alias.RightChop(6))))
        { FailEntry(ETrainingEntry::Character); return; }
        const bool P2=FParse::Param(FCommandLine::Get(),TEXT("M1ClothP2"));
        const FString Base=FPaths::ProjectSavedDir()/(P2 ? TEXT("CL12/CL05P2/Content") : TEXT("CL12/CL05/Content"))/Alias.RightChop(6);
        FPackageName::RegisterMountPoint(Alias,Base);
        UE_LOG(LogTemp,Display,TEXT("M1Trial run=%s variant=CL05 ta=066fb1e release=0 clothP2=%d base=%s"),*RunIdentity,P2,*Base);
    }
    if (Trial || Bake05)
    {
        if (FParse::Param(FCommandLine::Get(),TEXT("M1UE07"))) SampleName=TEXT("UE07");
        if (FParse::Param(FCommandLine::Get(),TEXT("M1UE08"))) SampleName=TEXT("UE08");
        SampleCourt=!SampleName.IsEmpty() && IsRunningGame();
        if (SampleCourt)
        {
            const FString Alias=Court+TEXT("/");
            const FString Base=FPaths::ProjectSavedDir()/TEXT("CL12")/SampleName/TEXT("Content")/Alias.RightChop(6);
            FPackageName::RegisterMountPoint(Alias,Base);
            UE_LOG(LogTemp,Display,TEXT("M1StudyCourt %s base=%s"),*SampleName,*Base);
        }
    }
    if (Trial)
    {
        Alternate /= TEXT("Trials/FitB_v01");
        WearB=FParse::Param(FCommandLine::Get(),TEXT("M1FitB"));
        if (WearB || FParse::Param(FCommandLine::Get(),TEXT("M1C3")))
        {
            const FString Alias=Alternate+TEXT("/");
            if (!FPackageName::MountPointExists(Alias))
                FPackageName::RegisterMountPoint(Alias,FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Alias.RightChop(6));
        }
        Wear02=WearB && FParse::Param(FCommandLine::Get(),TEXT("M1FitB02"));
        Outfit=Alternate;
        if (Wear02)
        {
            Outfit=Character/TEXT("Trials/FitB_v02");
            const FString Alias=Outfit+TEXT("/");
            if (!FPackageName::MountPointExists(Alias))
                FPackageName::RegisterMountPoint(Alias,FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Alias.RightChop(6));
            Wear03=FParse::Param(FCommandLine::Get(),TEXT("M1FitB03"));
            Hem05=Wear03 && FParse::Param(FCommandLine::Get(),TEXT("M1FitB03f"));
            PassSide=FParse::Param(FCommandLine::Get(),TEXT("M1PassSide"));
            if (Wear03 || PassSide)
            {
                PassFolder=Character/TEXT("Trials/FitB_v03");
                const FString Mount03=PassFolder+TEXT("/");
                if (!FPackageName::MountPointExists(Mount03))
                    FPackageName::RegisterMountPoint(Mount03,FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Mount03.RightChop(6));
            }
            UE_LOG(LogTemp,Display,TEXT("M1Trial skin=%s run=02 start=01 stop=02 pass=%d"),Hem05 ? TEXT("SK_QY_FitB03f") : Wear03 ? TEXT("SK_QY_FitB03b") : TEXT("SK_QY_FitB02"),PassSide);
        }
        Character /= TEXT("Trials/FitA_v01");
        const FString Mount = Character+TEXT("/");
        const FString Folder = FPaths::ProjectSavedDir()/TEXT("FitA/Content")/Mount.RightChop(6);
        if (!FPackageName::MountPointExists(Mount)) FPackageName::RegisterMountPoint(Mount,Folder);
        UE_LOG(LogTemp,Display,TEXT("M1Trial FitA_v01 folder=%s"),*Folder);
    }
#endif
    bool Fixture = false;
#if WITH_EDITOR
    Fixture = !Trial && FParse::Param(FCommandLine::Get(),TEXT("M1Fixture"));
#endif
    const bool StandardLayout=!Trial && !Fixture;
    const bool Official=StandardLayout && !Bake05;
    const FString Effect = TEXT("/Game/Doupo/FX/VFX03");
#if WITH_EDITOR
    const bool PalmTrial=(Trial || Bake05) && IsRunningGame() && FParse::Param(FCommandLine::Get(),TEXT("M1PalmTrial"));
    if (PalmTrial && !NoFX)
    {
        const FString Alias=Effect+TEXT("/");
        FPackageName::RegisterMountPoint(Alias,FPaths::ProjectSavedDir()/TEXT("CL12/B4/Content")/Alias.RightChop(6));
    }
#endif
    bool Loaded = false;
    if (FPackageName::DoesPackageExist(Court/TEXT("L_Moonlit")))
    {
        for (const auto& Level : GetWorld()->GetStreamingLevels())
        {
            if (Level && Level->GetWorldAssetPackageName().EndsWith(TEXT("L_Moonlit")))
            {
                Environment = Cast<ULevelStreamingDynamic>(Level);
                if (Environment) break;
            }
        }
        Loaded = Environment!=nullptr;
        if (!Loaded)
            Environment = ULevelStreamingDynamic::LoadLevelInstanceBySoftObjectPtr(this,
                TSoftObjectPtr<UWorld>(FSoftObjectPath(Court/TEXT("L_Moonlit.L_Moonlit"))),
                FVector::ZeroVector,FRotator::ZeroRotator,Loaded);
        UE_LOG(LogTemp,Display,TEXT("M1Court count=%d level=%s"),GetWorld()->GetStreamingLevels().Num(),
            Environment ? *Environment->GetWorldAssetPackageName() : TEXT("none"));
    }

    auto* Cylinder = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    auto* Cube = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    auto* Sphere = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    auto* Material = LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    auto Tint = [Material](UStaticMeshComponent* Part,FLinearColor Color)
    {
        if (Material)
        {
            auto* MI = Part->CreateDynamicMaterialInstance(0,Material);
            if (MI) MI->SetVectorParameterValue(TEXT("Color"),Color);
        }
    };
    auto Shape = [&](UStaticMesh* Mesh, FVector Pos, FVector Size, FLinearColor Color, USceneComponent* Parent = nullptr)
    {
        auto* Part = NewObject<UStaticMeshComponent>(this);
        Part->SetStaticMesh(Mesh);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Tint(Part,Color);
        Part->SetupAttachment(Parent ? Parent : RootComponent.Get());
        if (!Parent) { Part->SetAbsolute(true,true,true); DevCourt.Add(Part); }
        Part->SetRelativeLocation(Pos);
        Part->SetRelativeScale3D(Size/100.);
        Part->RegisterComponent();
        return Part;
    };
    UE_LOG(LogTemp,Display,TEXT("M1Court hull=ART27 shift=%.0f"),RockShift());
    if (Fixture && !Loaded)
    {
        Shape(Cylinder,{0,0,-12},{1200,1200,24},{.092f,.13f,.18f});
        for (const auto& R : Rocks()) Shape(Sphere,R.Center,R.Extent*2,{.055f,.08f,.12f});
        auto Light = [&](FRotator Rotation,FLinearColor Color,float Power)
        {
            auto* Sun = NewObject<UDirectionalLightComponent>(this);
            Sun->SetMobility(EComponentMobility::Movable);
            Sun->SetWorldRotation(Rotation);
            Sun->SetLightColor(Color);
            Sun->SetIntensity(Power);
            Sun->RegisterComponent();
            DevCourt.Add(Sun);
        };
        Light({-44,128,0},{.58f,.78f,1.f},5.f);
        Light({-28,-45,0},{1.f,.78f,.52f},2.f);
        auto* Fog = NewObject<UExponentialHeightFogComponent>(this);
        Fog->SetFogInscatteringColor({.018f,.045f,.09f});
        Fog->SetFogDensity(.04f);
        Fog->RegisterComponent();
        DevCourt.Add(Fog);
    }

    auto* Target = TrainingAsset<UStaticMesh>(Court,TEXT("SM_TrainingTarget"));
    if (SampleCourt)
    {
        const FString Source=Target ? Target->GetOutermost()->GetLoadedPath().GetLocalFullPath() : TEXT("");
        UE_LOG(LogTemp,Display,TEXT("M1StudyCourt target=%s"),*Source);
        if (!Source.Contains(TEXT("CL12/")+SampleName+TEXT("/"))) { FailEntry(ETrainingEntry::Court); return; }
    }
    Dummy->SetStaticMesh(Target ? Target : Fixture ? Cylinder : nullptr);
    DummyLift = Target ? 0 : 80;
    if (Fixture && !Target)
    {
        Dummy->SetWorldScale3D({.52f,.52f,1.6});
        Tint(Dummy,{.45f,.19f,.07f});
        Shape(Cylinder,{0,0,-44},{125,125,12},{.21f,.08f,.03f},Dummy);
        Shape(Cylinder,{0,0,22},{106,106,8},{.76f,.07f,.035f},Dummy);
        Shape(Cylinder,{0,0,39},{103,103,3},{.93f,.54f,.15f},Dummy);
    }
    Dummy->SetWorldRotation(FRotator::ZeroRotator);
    if (StandardLayout || (SampleCourt && FParse::Param(FCommandLine::Get(),TEXT("M1Veil"))))
    {
        SolidPost=Dummy->GetMaterial(0);
        auto* SourceMat=TrainingAsset<UMaterialInterface>(Court,TEXT("M_TrainingTarget_Veil"));
        if (SourceMat && SolidPost) Veil=UMaterialInstanceDynamic::Create(SourceMat,this);
        if (!Veil) { FailEntry(ETrainingEntry::Court); return; }
        Veil->SetScalarParameterValue(TEXT("OcclusionFade"),0.f);
        UE_LOG(LogTemp,Display,TEXT("M1VeilMaterial run=%s trial=%d post=%s material=%s"),*RunIdentity,!Official,
            *SolidPost->GetPathName(),*SourceMat->GetPathName());
    }

    GarmentDriver=StandardLayout || WearB;
    auto* Skin = TrainingAsset<USkeletalMesh>(Wear03 ? PassFolder : WearB ? Outfit : Character,Hem05 ? TEXT("SK_QY_FitB03f") : Wear03 ? TEXT("SK_QY_FitB03b") : Wear02 ? TEXT("SK_QY_FitB02") : WearB ? TEXT("SK_QY_FitB") : Trial ? TEXT("SK_QY_FitA") : TEXT("SK_XiaoYan_Teen_QingYi"));
    int32 AnimCount = 0;
    if (Skin)
    {
        Body->SetSkeletalMesh(Skin);
        Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        // The single node is sampled by combat time. Keep the component's pose refresh enabled.
        Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        for (int I=0; I<int(EMove::Count); ++I)
        {
            UAnimSequence* Sequence = TrainingAsset<UAnimSequence>(WearB && EMove(I)==EMove::Run ? Outfit : Character,FString(TEXT("A_QY_"))+Doupo::Training::Name(EMove(I)));
            if (Sequence && Sequence->GetSkeleton()!=Skin->GetSkeleton()) Sequence = nullptr;
            Clips.Add(Sequence);
            if (Sequence) ++AnimCount;
        }
        const TCHAR* Extras[] = {TEXT("DodgeBack"),TEXT("DodgeLeft"),TEXT("DodgeRight"),
            TEXT("Jump"),TEXT("Land"),TEXT("AirPunch1"),TEXT("AirPunch2"),TEXT("AirPunch3"),
            TEXT("AirPull"),TEXT("AirBurst"),TEXT("DodgeBackSettle")};
        static_assert(UE_ARRAY_COUNT(Extras)==UE_ARRAY_COUNT(Specials));
        for (int I=0; I<UE_ARRAY_COUNT(Extras); ++I)
        {
            auto* Clip = TrainingAsset<UAnimSequence>(Character,FString(TEXT("A_QY_"))+Extras[I]);
            if (Clip && Clip->GetSkeleton()==Skin->GetSkeleton() && Clip->GetPlayLength()>0)
                Specials[I] = Clip;
        }
        auto Conforms = [Skin](const UAnimSequence* Seq,double Duration,int Keys)
        {
            return Seq && Seq->GetSkeleton()==Skin->GetSkeleton() &&
                FMath::Abs(Seq->GetPlayLength()-Duration)<.01 && Seq->GetNumberOfSampledKeys()==Keys;
        };
        if (GarmentDriver)
        {
            const auto* Rig=Skin->GetSkeleton();
            bool Valid=Rig && (!StandardLayout || Rig->GetOutermost()->GetName().StartsWith(Character+TEXT("/"))) &&
                Skin->GetRefSkeleton().GetNum()==22 && Skin->GetMorphTargets().Num()==39 &&
                Conforms(Clips[int(EMove::Run)],.60,37);
            for (const FName Key : FLookWeights::Names) Valid &= Skin->FindMorphTarget(Key)!=nullptr;
            for (const TCHAR* Key : {TEXT("Fist_L"),TEXT("Fist_R"),TEXT("Blink")})
                Valid &= Skin->FindMorphTarget(Key)!=nullptr;
            UE_LOG(LogTemp,Display,TEXT("M1Rig skeleton=%s driver=307af89 valid=%d"),*GetPathNameSafe(Rig),Valid);
            if (!Valid) { FailEntry(ETrainingEntry::Character); return; }
        }
        const bool C3=StandardLayout || WearB || (Trial && FParse::Param(FCommandLine::Get(),TEXT("M1C3")));
#if WITH_EDITOR
        if (Trial && C3)
        {
            const FString& Folder=Alternate;
            for (int I : {0,3,10})
            {
                auto* Clip=TrainingAsset<UAnimSequence>(Folder,FString(TEXT("A_QY_"))+Extras[I]);
                if (Clip) Clip->WaitOnExistingCompression();
                Specials[I]=Clip && Clip->IsCompressedDataValid() ? Clip : nullptr;
            }
        }
#endif
        if (C3)
        {
            if (!Conforms(Specials[0],.28,18) || !Conforms(Specials[10],.20,13) ||
                !Conforms(Specials[3],.55,34) || !Conforms(Specials[4],.20,13))
            {
                FailEntry(ETrainingEntry::Character);
                return;
            }
            Loop.MotionC3=true;
            UE_LOG(LogTemp,Display,TEXT("M1MotionC3 back=18 settle=13 jump=34 land=13 static=1"));
        }
        if (!Conforms(Specials[0],.28,18) || !Conforms(Specials[10],.20,13))
        {
            UE_LOG(LogTemp,Display,TEXT("M1BackPair incompatible keys=%d/%d"),
                Specials[0] ? Specials[0]->GetNumberOfSampledKeys() : 0,
                Specials[10] ? Specials[10]->GetNumberOfSampledKeys() : 0);
            Specials[0] = Specials[10] = nullptr;
        }
        if (StandardLayout || WearB || (Trial && FParse::Param(FCommandLine::Get(),TEXT("M1Arc"))))
        {
            const bool Yield=StandardLayout || WearB || (C3 && FParse::Param(FCommandLine::Get(),TEXT("M1Yield66")));
            int Found=0;
            for (int I=0; I<27; ++I)
            {
                const FString Key=FString::Printf(TEXT("A_QY_Arc%d_%03d"),1+I/9,FContactGeometry::Bands[I%9]);
                auto* Seq=TrainingAsset<UAnimSequence>(Trial && Yield && I%9==0 ? Alternate : Character,Key);
                if (!Conforms(Seq,I<18 ? .62 : .88,I<18 ? 38 : 54)) continue;
#if WITH_EDITOR
                Seq->WaitOnExistingCompression();
                if (!Seq->IsCompressedDataValid()) continue;
#endif
                ArcClips[I]=Seq;
                ++Found;
            }
            auto Geometry=MakeShared<FContactGeometry>();
            if (Found!=27 || !Geometry->Load(FPaths::ProjectDir()/TEXT("Config/Training/C3"),Yield))
            {
                FailEntry(ETrainingEntry::Character);
                return;
            }
            Loop.FistGeometry=Geometry;
            UE_LOG(LogTemp,Display,TEXT("M1Arc clips=%d body=%s query=Hand02 post=12f3bdd pose=6698822 yield66=%d"),Found,*GetNameSafe(Skin),Yield);
        }
        else if (Trial && FParse::Param(FCommandLine::Get(),TEXT("M1CloseStudy")))
        {
            FParse::Value(FCommandLine::Get(),TEXT("M1ShortBias="),Loop.FitBias);
            Loop.FitBias = FMath::Clamp(Loop.FitBias,0.,1.);
            int Found = 0;
            for (int I=0; I<15; ++I)
            {
                const FString Name = FString::Printf(TEXT("A_QY_Close%d_%03d"),1+I/5,FPunchFit::Distances[I%5]);
                auto* Seq = TrainingAsset<UAnimSequence>(Character,Name);
                if (!Conforms(Seq,I<10 ? .62 : .88,I<10 ? 38 : 54)) continue;
                CloseStudy[I] = Seq;
                ++Found;
            }
            UseCloseStudy = Found==15;
            UE_LOG(LogTemp,Display,TEXT("M1CloseStudy valid=%d enabled=%d"),Found,UseCloseStudy);
        }
        if (StandardLayout || PassSide)
        {
            for (int I=0; I<2; ++I)
            {
                auto* Clip=TrainingAsset<UAnimSequence>(StandardLayout ? Character : PassFolder,I ? TEXT("A_QY_PassSideR") : TEXT("A_QY_PassSideL"));
                if (!Conforms(Clip,.40,25)) { FailEntry(ETrainingEntry::Character); return; }
                PassClips[I]=Clip;
            }
            UE_LOG(LogTemp,Display,TEXT("M1Pass clips=2 source=8823a89"));
        }
        if (StandardLayout || (WearB && FParse::Param(FCommandLine::Get(),TEXT("M1Circle"))))
        {
            const TCHAR* Steps[]={TEXT("A_QY_CircleR066"),TEXT("A_QY_CircleL066"),
                TEXT("A_QY_CircleR108"),TEXT("A_QY_CircleL108")};
            for (int I=0; I<4; ++I)
            {
                auto* Clip=TrainingAsset<UAnimSequence>(StandardLayout ? Character : Alternate,Steps[I]);
                if (!Conforms(Clip,I<2 ? .50 : .40,I<2 ? 31 : 25))
                {
                    FailEntry(ETrainingEntry::Character);
                    return;
                }
                Circles[I]=Clip;
            }
            UE_LOG(LogTemp,Display,TEXT("M1Circle clips=4 source=14bbe0b"));
        }
        if (StandardLayout || !FParse::Param(FCommandLine::Get(),TEXT("M1NoTravel")))
        {
            const TCHAR* Directions[] = {TEXT(""),TEXT("Left"),TEXT("Right"),TEXT("Back")};
            for (int I=0; I<8; ++I)
            {
                const FString Name = FString::Printf(TEXT("A_QY_Run%s%s"),Directions[I%4],I<4 ? TEXT("Start") : TEXT("Stop"));
                auto* Seq = TrainingAsset<UAnimSequence>(Wear02 && I==4 ? Outfit : WearB && I==0 ? Alternate : Character,Name);
                if (Conforms(Seq,.2,13)) RunEdges[I] = Seq;
            }
            const TCHAR* Names[] = {TEXT("A_QY_RunLeft"),TEXT("A_QY_RunRight"),TEXT("A_QY_RunBack")};
            for (int I=0; I<3; ++I)
            {
                auto* Clip = TrainingAsset<UAnimSequence>(Character,Names[I]);
                if (Clip && Clip->GetSkeleton()==Skin->GetSkeleton() && FMath::Abs(Clip->GetPlayLength()-.6)<.01)
                    TravelClips[I] = Clip;
            }
        }
    }
    else if (Fixture)
    {
        const FLinearColor Jade(.025f,.23f,.21f), Ink(.015f,.035f,.064f);
        for (int Sign : {-1,1})
        {
            Shape(Cylinder,{0,Sign*12.,-55},{17,17,70},Ink,RootComponent);
            Shape(Sphere,{6,Sign*12.,-84},{29,17,12},Ink,RootComponent);
        }
        Shape(Cylinder,{0,0,-13},{46,46,42},Jade,RootComponent);
        Shape(Sphere,{0,0,21},{45,55,72},Jade,RootComponent);
        Shape(Cylinder,{0,0,0},{47,47,10},Ink,RootComponent);
        Shape(Cylinder,{0,0,4},{48,48,2},{.9f,.55f,.14f},RootComponent);
        Shape(Sphere,{0,0,64},{34,32,39},Ink,RootComponent);
        Shape(Sphere,{-9,0,81},{18,18,18},Ink,RootComponent);
        Shape(Sphere,{10,-26,22},{21,19,52},Jade,RootComponent);
        LeadHand = Shape(Sphere,{12,26,22},{21,19,52},Jade,RootComponent);
    }

    if (!NoFX)
    {
        if (auto* Ground = TrainingAsset<UMaterialInterface>(Effect,TEXT("M_GroundWave")))
        {
            Wave->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
            Wave->SetWorldScale3D({2.35,2.35,1});
            WaveMaterial = Wave->CreateDynamicMaterialInstance(0,Ground);
        }
    }
    bool UseStroke=Official;
#if WITH_EDITOR
    UseStroke |= PalmTrial;
#endif
    if (UseStroke && !NoFX && Wave->GetStaticMesh())
    {
        if (auto* Stroke=TrainingAsset<UMaterialInterface>(Effect,TEXT("M_BurstPalm")))
        {
            PalmStroke=NewObject<UStaticMeshComponent>(this,TEXT("BurstPalm"));
            PalmStroke->SetMobility(EComponentMobility::Movable);
            PalmStroke->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            PalmStroke->SetCanEverAffectNavigation(false);
            PalmStroke->SetCastShadow(false);
            PalmStroke->SetVisibility(false);
            PalmStroke->SetStaticMesh(Wave->GetStaticMesh());
            StrokeMaterial=PalmStroke->CreateDynamicMaterialInstance(0,Stroke);
            PalmStroke->RegisterComponent();
        }
        UE_LOG(LogTemp,Display,TEXT("M1StrokeTrial ready=%d official=%d run=%s"),StrokeMaterial!=nullptr,Official,*RunIdentity);
    }
    if (UseStroke && !NoFX && !StrokeMaterial) { FailEntry(ETrainingEntry::Effects); return; }
    auto* Line = NoFX ? nullptr : TrainingAsset<UMaterialInterface>(Effect,TEXT("M_PullThread"));
    if (Line)
    {
        Thread->SetStaticMesh(Cylinder);
        Thread->SetMaterial(0,Line);
    }
    int Count = 0;
    for (const TCHAR* Key : {TEXT("NS_Qi"),TEXT("NS_Pull"),TEXT("NS_Impact"),TEXT("NS_Punch"),TEXT("NS_Palm"),TEXT("NS_Step")})
    {
        auto* FXAsset = NoFX ? nullptr : TrainingAsset<UNiagaraSystem>(Effect,Key);
        UNiagaraComponent* Part = nullptr;
        if (FXAsset)
        {
            Part = NewObject<UNiagaraComponent>(this);
            Part->SetAutoActivate(false);
            Part->SetAsset(FXAsset);
            Part->SetForceSolo(true);
            Part->SetAutoDestroy(false);
            Part->SetVisibility(false);
            Part->RegisterComponent();
            ++Count;
        }
        FX.Add(Part);
    }
    Technical = TrialBody || !Loaded || !Target || !Skin || AnimCount!=int(EMove::Count) || Count!=6 || !Line || !WaveMaterial;
    int ExtraCount = 0;
    for (const auto& Clip : Specials) if (Clip) ++ExtraCount;
    int EdgeCount = 0;
    for (const auto& Clip : RunEdges) if (Clip) ++EdgeCount;
    const int Total = AnimCount+ExtraCount+EdgeCount+int(!!TravelClips[0])+int(!!TravelClips[1])+int(!!TravelClips[2]);
    UE_LOG(LogTemp,Display,TEXT("M1Takes total=%d edges=%d backPair=%d"),Total,EdgeCount,Specials[0]!=nullptr);
    Technical |= EdgeCount!=8;
    Technical |= ExtraCount!=UE_ARRAY_COUNT(Specials) || !TravelClips[0] || !TravelClips[1] || !TravelClips[2];
    UE_LOG(LogTemp,Display,TEXT("M1MotionAssets extra=%d back=%d left=%d right=%d jump=%d land=%d settle=%d palm=%d"),
        ExtraCount,Specials[0]!=nullptr,Specials[1]!=nullptr,Specials[2]!=nullptr,Specials[3]!=nullptr,
        Specials[4]!=nullptr,Specials[10]!=nullptr,Skin && Body->DoesSocketExist(TEXT("Palm_R")));
    // Only the explicitly labelled automation fixture may use a development body.
    if (!Fixture)
    {
        if (!Loaded || !Target) FailEntry(ETrainingEntry::Court);
        else if (!Skin || Total!=30) FailEntry(ETrainingEntry::Character);
        else if (!NoFX && (Count!=6 || !Line || !WaveMaterial)) FailEntry(ETrainingEntry::Effects);
    }
    UE_LOG(LogTemp,Display,TEXT("M1Sources fixture=%d trial=%d short=%d skin=%s court=%s target=%s fx=%s takes=%d run=%s"),
        Fixture,TrialBody,UseCloseStudy,*GetPathNameSafe(Skin),*Court,*GetPathNameSafe(Target),*Effect,Total,*RunIdentity);
    UE_LOG(LogTemp,Display,TEXT("M1Library run=%s core=%d arc=%d pass=%d circle=%d official=%d"),
        *RunIdentity,Total,Loop.FistGeometry.IsValid() ? 27 : 0,PassClips[0] && PassClips[1] ? 2 : 0,Circles[0] ? 4 : 0,Official);
    UE_LOG(LogTemp,Display,TEXT("M1SourcePolicy official=%d c3=%d arc=%d garment=%d root=%s run=%s"),
        Official,Loop.MotionC3,Loop.FistGeometry.IsValid(),GarmentDriver,*Character,*RunIdentity);
    UE_LOG(LogTemp,Display,TEXT("CL12Entry technical=%d band=%s"),Technical,Technical ? TEXT("provisional") : TEXT("none"));
    UE_LOG(LogTemp,Display,TEXT("M1Assets environment=%d target=%d skin=%d animations=%d effects=%d line=%d wave=%d"),
        Loaded,Target!=nullptr,Skin!=nullptr,AnimCount,Count,Line!=nullptr,WaveMaterial!=nullptr);
    UE_LOG(LogTemp,Display,TEXT("M1Travel left=%d right=%d back=%d"),
        TravelClips[0]!=nullptr,TravelClips[1]!=nullptr,TravelClips[2]!=nullptr);
}
