#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Editor.h"
#include "LevelEditorViewport.h"
#include "Engine/LevelStreaming.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTrainingEditorTest,"Doupo.M1.Editor",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FTrainingEditorTest::RunTest(const FString& Parameters)
{
    if (!GEditor || GEditor->PlayWorld || !GEditor->GetEditorWorldContext().World()) return false;
    if (FParse::Param(FCommandLine::Get(),TEXT("M1EditorShot")))
    {
        auto* EditorWorld = GEditor->GetEditorWorldContext().World();
        TestEqual(TEXT("Preview only"),EditorWorld->GetStreamingLevels().Num(),1);
        TestEqual(TEXT("Single environment"),EditorWorld->GetLevels().Num(),2);
        for (const auto& Level : EditorWorld->GetStreamingLevels())
            TestTrue(TEXT("Read-only environment"),Level && Level->IsLevelVisible() && Level->bLocked);
        TestFalse(TEXT("Entry unmodified"),EditorWorld->GetPackage()->IsDirty());
        bool Saved = false;
        for (auto* View : GEditor->GetLevelViewportClients())
        {
            if (!View || !View->IsPerspective() || View->GetWorld()!=EditorWorld || !View->Viewport) continue;
            const FIntPoint Size = View->Viewport->GetSizeXY();
            UE_LOG(LogTemp,Display,TEXT("M1EditorShot size=%s location=%s angle=%s"),*Size.ToString(),
                *View->GetViewLocation().ToString(),*View->GetViewRotation().ToString());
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
