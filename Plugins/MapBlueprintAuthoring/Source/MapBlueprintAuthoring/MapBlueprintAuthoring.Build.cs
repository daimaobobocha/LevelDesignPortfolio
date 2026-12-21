using UnrealBuildTool;
public class MapBlueprintAuthoring : ModuleRules
{
    public MapBlueprintAuthoring(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateIncludePaths.Add(ModuleDirectory);
        PrivateIncludePaths.Add(System.IO.Path.Combine(EngineDirectory, "Source/Editor/UMGEditor/Private"));
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "UnrealEd", "Kismet", "KismetCompiler",
            "BlueprintGraph", "UMG", "UMGEditor", "Slate", "SlateCore", "InputCore",
            "Json", "JsonUtilities", "AssetRegistry", "RenderCore", "MeshDescription", "StaticMeshDescription"
        });
    }
}
