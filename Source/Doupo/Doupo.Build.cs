using UnrealBuildTool;

public class Doupo : ModuleRules
{
    public Doupo(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.Add("Core");
        PrivateDependencyModuleNames.AddRange(new[] { "CoreUObject", "Engine", "Json", "InputCore", "Niagara", "SlateCore" });
    }
}
