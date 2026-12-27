using UnrealBuildTool;

public class Doupo : ModuleRules
{
    public Doupo(ReadOnlyTargetRules Target) : base(Target)
    {
        RuntimeDependencies.Add("$(ProjectDir)/data/combat_params.json", StagedFileType.UFS);
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "ApplicationCore" });
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new[] { "Json", "InputCore", "Niagara", "Slate", "SlateCore", "RHI", "RenderCore" });
    }
}
