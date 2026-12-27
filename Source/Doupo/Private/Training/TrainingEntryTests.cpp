#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Editor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "EngineUtils.h"
#include "LevelEditorViewport.h"
#include "Engine/LevelStreaming.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingEditorTest,"Doupo.M1.Editor",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FTrainingEditorTest::RunTest(const FString& Parameters)
{
    if (!GEditor || GEditor->PlayWorld || !GEditor->GetEditorWorldContext().World()) return false;
    auto* EditorWorld = GEditor->GetEditorWorldContext().World();
    const int32 Expected = FPackageName::DoesPackageExist(
        TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit")) ? 1 : 0;
    TestTrue(TEXT("Training entry"),EditorWorld->GetMapName().EndsWith(TEXT("L_Training")));
    TestEqual(TEXT("Preview only"),EditorWorld->GetStreamingLevels().Num(),Expected);
    TestEqual(TEXT("Single environment"),EditorWorld->GetLevels().Num(),1+Expected);
    for (const auto& Level : EditorWorld->GetStreamingLevels())
        TestTrue(TEXT("Read-only environment"),Level && Level->IsLevelVisible() && Level->bLocked);
    if (Expected)
    {
        const FString Folder(TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit"));
        TArray<FString> Files;
        IFileManager::Get().FindFiles(Files,*(FPackageName::LongPackageNameToFilename(Folder)/TEXT("*.uasset")),true,false);
        int Loaded = 0, Statics = 0;
        for (const FString& File : Files)
        {
            const FString Key = FPaths::GetBaseFilename(File);
            if (LoadObject<UObject>(nullptr,*(Folder/(Key+TEXT(".")+Key)))) ++Loaded;
        }
        for (const auto& Level : EditorWorld->GetStreamingLevels())
            TestTrue(TEXT("Zero transform"),Level && Level->LevelTransform.Equals(FTransform::Identity));
        for (TActorIterator<AActor> It(EditorWorld); It; ++It)
        {
            TInlineComponentArray<UStaticMeshComponent*> Meshes(*It);
            for (const auto* Part : Meshes)
                if (const UStaticMesh* Mesh = Part->GetStaticMesh())
                {
                    if (!Mesh->GetPathName().StartsWith(Folder)) continue;
                    ++Statics;
                    TestTrue(TEXT("Preview contains no gameplay target or collision"),
                        Mesh->GetFName()!="SM_TrainingTarget" && Part->GetCollisionEnabled()==ECollisionEnabled::NoCollision);
                }
        }
        TestEqual(TEXT("All environment packages readable"),Loaded,Files.Num());
        TestTrue(TEXT("No empty preview"),Statics>0);
        AddInfo(FString::Printf(TEXT("M1Environment assets=%d levels=%d statics=%d"),
            Loaded,EditorWorld->GetStreamingLevels().Num(),Statics));
        int32 Priority = MIN_int32, Winners = 0, Count = 0;
        for (TActorIterator<ADirectionalLight> It(EditorWorld); It; ++It)
        {
            const auto* Light = It->GetComponent();
            if (!Light || !Light->IsVisible() || !Light->bAffectsWorld) continue;
            ++Count;
            if (Light->ForwardShadingPriority>Priority)
            {
                Priority = Light->ForwardShadingPriority;
                Winners = 0;
            }
            if (Light->ForwardShadingPriority==Priority) ++Winners;
        }
        AddInfo(FString::Printf(TEXT("M1Lights count=%d highest=%d winners=%d"),Count,Priority,Winners));
        TestEqual(TEXT("One unambiguous primary light for forward shading"),Winners,1);
    }
    TestFalse(TEXT("Entry unmodified"),EditorWorld->GetPackage()->IsDirty());
    if (FParse::Param(FCommandLine::Get(),TEXT("M1EditorShot")))
    {
        bool Saved = false;
        for (auto* View : GEditor->GetLevelViewportClients())
        {
            if (!View || !View->IsPerspective() || View->GetWorld()!=EditorWorld || !View->Viewport) continue;
            const FIntPoint Size = View->Viewport->GetSizeXY();
            UE_LOG(LogTemp,Display,TEXT("M1EditorShot size=%s location=%s angle=%s fov=%.2f"),*Size.ToString(),
                *View->GetViewLocation().ToString(),*View->GetViewRotation().ToString(),View->ViewFOV);
            if (Size.X<100 || Size.Y<100) continue;
            TArray<FColor> Pixels;
            View->Viewport->Draw();
            if (GetViewportScreenShot(View->Viewport,Pixels))
                Saved = FFileHelper::CreateBitmap(*(FPaths::ProjectSavedDir()/TEXT("M1/Editor.bmp")),Size.X,Size.Y,Pixels.GetData());
            break;
        }
        TestTrue(TEXT("Editor viewport capture"),Saved);
    }
    return true;
}
#endif
