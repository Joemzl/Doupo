using UnrealBuildTool;

public class SlatePlay : ModuleRules
{
    public SlatePlay(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore",
            "ApplicationCore", "LevelEditor", "UnrealEd", "MainFrame", "RHI"
        });
    }
}
