#include "Modules/ModuleManager.h"

#if WITH_EDITOR
#include "Editor.h"
#include "Engine/LevelStreamingDynamic.h"
#include "LevelEditorViewport.h"
#include "Training/TrainingLoop.h"
#endif

class FDoupoModule final : public FDefaultGameModuleImpl
{
#if WITH_EDITOR
    FDelegateHandle Opened;
    FTSTicker::FDelegateHandle PendingView;
    void PreviewCourt(const FString&, bool AsTemplate)
    {
        if (!GEditor || AsTemplate || IsRunningCommandlet() || IsRunningGame()) return;
        auto* World = GEditor->GetEditorWorldContext().World();
        if (!World || World->GetPackage()->GetName()!=TEXT("/Game/Doupo/Maps/L_Training")) return;
        const FString Path = TEXT("/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit");
        if (!FPackageName::DoesPackageExist(Path)) return;
        for (const auto& Level : World->GetStreamingLevels())
            if (Level && Level->GetWorldAssetPackageName()==Path) return;

        // Do not serialize references to optional art into the entry map.
        // Lock the external level. The preview never saves it or places a target.
        auto* Preview = NewObject<ULevelStreamingDynamic>(World,NAME_None,RF_Transient);
        Preview->SetWorldAssetByPackageName(FName(*Path));
        Preview->bLocked = true;
        Preview->bInitiallyVisible = Preview->bInitiallyLoaded = true;
        Preview->SetShouldBeVisibleInEditor(true);
        Preview->SetShouldBeLoaded(true);
        Preview->SetShouldBeVisible(true);
        World->AddStreamingLevel(Preview);
        World->FlushLevelStreaming(EFlushLevelStreamingType::Full);

        UE_LOG(LogTemp,Display,TEXT("M1Preview visible=%d dirty=%d"),Preview->IsLevelVisible(),World->GetPackage()->IsDirty());
        // The initial map can open before the editor has created a viewport.
        FTSTicker::GetCoreTicker().RemoveTicker(PendingView);
        PendingView = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [EditorWorld=TWeakObjectPtr<UWorld>(World),Retries=100](float) mutable
            {
                auto* Current = EditorWorld.Get();
                if (!Current || !GEditor || Current!=GEditor->GetEditorWorldContext().World() || GEditor->PlayWorld)
                    return false;
                return !FrameCourt(Current) && --Retries>0;
            }),.05f);
    }
    static bool FrameCourt(UWorld* World)
    {
        Doupo::Training::FLoop Spawn;
        Spawn.Camera.Framing.Legacy = false;
        Spawn.Shoulder = 100;
        Spawn.Reset();
        int32 Changed = 0;
        for (auto* View : GEditor->GetLevelViewportClients())
        {
            if (!View || !View->IsPerspective() || View->GetWorld()!=World) continue;
            View->SetViewLocation(Spawn.Camera.Eye);
            View->SetViewRotation(Spawn.Camera.Angles);
            // The editor uses a horizontal field of view. Give the moon a
            // little breathing room even when the viewport is docked.
            View->ViewFOV = 78;
            View->Invalidate();
            ++Changed;
        }
        if (Changed) UE_LOG(LogTemp,Display,TEXT("M1Preview views=%d eye=%s"),Changed,*Spawn.Camera.Eye.ToString());
        return Changed>0;
    }
public:
    virtual void StartupModule() override
    {
        Opened = FEditorDelegates::OnMapOpened.AddRaw(this,&FDoupoModule::PreviewCourt);
    }
    virtual void ShutdownModule() override
    {
        FTSTicker::GetCoreTicker().RemoveTicker(PendingView);
        FEditorDelegates::OnMapOpened.Remove(Opened);
    }
#endif
};

IMPLEMENT_PRIMARY_GAME_MODULE(FDoupoModule, Doupo, "Doupo");
