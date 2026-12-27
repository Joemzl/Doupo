using UnrealBuildTool;

public class Doupo : ModuleRules
{
    public Doupo(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new[] { "Json", "InputCore", "Niagara", "Slate", "SlateCore", "RHI", "RenderCore" });
    }
}
