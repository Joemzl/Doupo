#include "FitBPreview.h"
#include "QYFitB.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SceneCaptureComponent2D.h"
#include "AssetCompilingManager.h"
#include "Engine/World.h"
#include "RenderingThread.h"
#include "Animation/MorphTarget.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl,QYTest,"QYTest");

FString UFitBPreview::Sample(USkeletalMeshComponent* Body,UAnimSequence* Clip,float T,bool Corrected,float Fist,float Blink)
{
    FAssetCompilingManager::Get().FinishAllCompilation();
    Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
    Body->SetAnimation(Clip);
    Body->SetPosition(T*Clip->GetPlayLength(),false);
    Body->SetMorphTarget(TEXT("Fist_L"),Fist);
    Body->SetMorphTarget(TEXT("Fist_R"),Fist);
    Body->SetMorphTarget(TEXT("Blink"),Blink);
    Body->TickAnimation(0,false);
    Body->RefreshBoneTransforms();
    if (Corrected && !QYFitB::Apply(*Body)) return TEXT("INVALID");
    const USkeletalMesh* Mesh = Body->GetSkeletalMeshAsset();
    const auto& LOD = Mesh->GetResourceForRendering()->LODRenderData[0];
    FString Msg = FString::Printf(TEXT("vertices=%u tris=%u"),LOD.GetNumVertices(),LOD.GetTotalFaces());
    for (const UMorphTarget* Target : Mesh->GetMorphTargets())
    {
        const int32* Index = Body->ActiveMorphTargets.Find(Target);
        const float W = Index ? Body->MorphTargetWeights[*Index] : 0.f;
        const int32 Deltas = Target->GetMorphLODModels()[0].NumVertices;
        Msg += FString::Printf(TEXT(" %s=%.6f/%d"),*Target->GetName(),W,Deltas);
    }
    Body->MarkRenderDynamicDataDirty();
    return Msg;
}

void UFitBPreview::Capture(USceneCaptureComponent2D* Camera)
{
    FAssetCompilingManager::Get().FinishAllCompilation();
    Camera->GetWorld()->SendAllEndOfFrameUpdates();
    FlushRenderingCommands();
    Camera->CaptureScene();
    FlushRenderingCommands();
}
