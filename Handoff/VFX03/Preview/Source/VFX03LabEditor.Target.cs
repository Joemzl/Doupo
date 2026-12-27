using UnrealBuildTool;
public class VFX03LabEditorTarget : TargetRules
{
    public VFX03LabEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("VFX03Lab");
    }
}
