#include "TrainingParameters.h"
#include "NiagaraEditorUtilities.h"
#include "NiagaraSystem.h"
#include "NiagaraTypes.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, VFX03Lab, "VFX03Lab");

bool UTrainingParameters::CheckPorts(UNiagaraSystem* System, bool AddMissing)
{
    if (!System || !System->GetPathName().StartsWith(TEXT("/Game/Doupo/FX/VFX03/"))) return false;
    auto Check=[&](const FNiagaraTypeDefinition& Type, FName Name)
    {
        FNiagaraVariable Var(Type,Name);
        if (!System->GetExposedParameters().FindParameterOffset(Var) && AddMissing)
        {
            System->Modify();
            System->GetExposedParameters().AddParameter(Var);
            System->MarkPackageDirty();
        }
        return System->GetExposedParameters().FindParameterOffset(Var)!=nullptr;
    };
    if (System->GetName()==TEXT("NS_Punch"))
        return Check(FNiagaraTypeDefinition::GetIntDef(),TEXT("User.Combo"));
    if (System->GetName()==TEXT("NS_Pull"))
        return Check(FNiagaraTypeDefinition::GetPositionDef(),TEXT("User.Start")) &&
               Check(FNiagaraTypeDefinition::GetPositionDef(),TEXT("User.End"));
    return false;
}
