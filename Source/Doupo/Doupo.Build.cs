using UnrealBuildTool;

public class Doupo : ModuleRules
{
    public Doupo(ReadOnlyTargetRules Target) : base(Target)
    {
        RuntimeDependencies.Add("$(ProjectDir)/data/combat_params.json", StagedFileType.UFS);
        foreach (string File in new[] { "target", "hands", "arc", "yield" })
            RuntimeDependencies.Add("$(ProjectDir)/Config/Training/C3/" + File + ".bin", StagedFileType.UFS);
        if (Target.Platform == UnrealTargetPlatform.Win64) PublicSystemLibraries.Add("bcrypt.lib");
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "ApplicationCore" });
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new[] { "Json", "InputCore", "Niagara", "Slate", "SlateCore", "RHI", "RenderCore" });
    }
}
