using UnrealBuildTool;
public class VFX03Lab : ModuleRules
{
    public VFX03Lab(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","Niagara","NiagaraEditor"});
    }
}
