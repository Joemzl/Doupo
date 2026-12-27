using UnrealBuildTool;
public class QYTest : ModuleRules
{
    public QYTest(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","RenderCore","UnrealEd"});
    }
}
