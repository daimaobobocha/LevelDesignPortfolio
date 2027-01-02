#include "MapBlueprintAuthoringCommandlet.h"
#include "Modules/ModuleManager.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "Engine/Polys.h"
#include "Model.h"
#include "Engine/Brush.h"
#include "FileHelpers.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Editor.h"
#include "Subsystems/EditorActorSubsystem.h"
#include "BoardExteriorWindows.inl"

IMPLEMENT_MODULE(FDefaultModuleImpl, MapBlueprintAuthoring)
// Door prompt generation keeps front and back TextRender labels in sync.

UMapBlueprintAuthoringCommandlet::UMapBlueprintAuthoringCommandlet()
{
    IsClient = false;
    IsServer = false;
    IsEditor = true;
    LogToConsole = true;
}

static TSharedPtr<FJsonValue> JsonVector(const FVector& V)
{
    return MakeShared<FJsonValueArray>(TArray<TSharedPtr<FJsonValue>>{
        MakeShared<FJsonValueNumber>(V.X), MakeShared<FJsonValueNumber>(V.Y), MakeShared<FJsonValueNumber>(V.Z)});
}

static int32 ExportGeometry()
{
    UWorld* World = UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/LVL_LevelBuild"));
    if (!World) return 1;
    TArray<TSharedPtr<FJsonValue>> Brushes;
    for (AActor* Actor : World->PersistentLevel->Actors)
    {
        ABrush* Brush = Cast<ABrush>(Actor);
        if (!Brush || Brush->IsVolumeBrush() || !Brush->Brush || !Brush->Brush->Polys) continue;
        TSharedPtr<FJsonObject> Obj = MakeShared<FJsonObject>();
        Obj->SetStringField(TEXT("name"), Brush->GetActorLabel());
        Obj->SetNumberField(TEXT("type"), int32(Brush->BrushType));
        TArray<TSharedPtr<FJsonValue>> Polygons;
        for (const FPoly& Poly : Brush->Brush->Polys->Element)
        {
            TArray<TSharedPtr<FJsonValue>> Vertices;
            for (const FVector3f& Vertex : Poly.Vertices)
                Vertices.Add(JsonVector(Brush->GetActorTransform().TransformPosition(FVector(Vertex))));
            Polygons.Add(MakeShared<FJsonValueArray>(Vertices));
        }
        Obj->SetArrayField(TEXT("polygons"), Polygons);
        Brushes.Add(MakeShared<FJsonValueObject>(Obj));
    }
    FString Json;
    auto Writer = TJsonWriterFactory<>::Create(&Json);
    FJsonSerializer::Serialize(Brushes, Writer);
    const FString Path = FPaths::ProjectSavedDir() / TEXT("MapAuthoring/brush_geometry.json");
    if (!FFileHelper::SaveStringToFile(Json, *Path)) return 2;
    UE_LOG(LogTemp, Display, TEXT("MAP_EXPORT %d brushes -> %s"), Brushes.Num(), *Path);
    return 0;
}

int32 UMapBlueprintAuthoringCommandlet::Main(const FString& Params)
{
    if (Params.Contains(TEXT("UpdateItemAim"))) { extern int32 UpdateItemAim(); return UpdateItemAim(); }
    if (Params.Contains(TEXT("BalconyPassage"))) { extern int32 GenerateBalconyPassage(); return GenerateBalconyPassage(); }
    if (Params.Contains(TEXT("EscapeDoors"))) { extern int32 GenerateEscapeDoors(); return GenerateEscapeDoors(); }
    if (Params.Contains(TEXT("FenceCover"))) { extern int32 GenerateFenceCover(); return GenerateFenceCover(); }
    if (Params.Contains(TEXT("StudyComputerInteraction"))) { extern int32 GenerateStudyComputerInteraction(); return GenerateStudyComputerInteraction(); }
    if (Params.Contains(TEXT("BindEnemyFootstepAnimation"))) { extern int32 BindEnemyFootstepAnimation(); return BindEnemyFootstepAnimation(); }
    if (Params.Contains(TEXT("EnemyFootsteps"))) { extern int32 GenerateEnemyFootsteps(); return GenerateEnemyFootsteps(); }
    if (Params.Contains(TEXT("RefreshThreatSteps"))) { extern int32 RefreshThreatSteps(); return RefreshThreatSteps(); }
    if (Params.Contains(TEXT("SofaDetour"))) { extern int32 GenerateSofaDetour(); return GenerateSofaDetour(); }
    if (Params.Contains(TEXT("KitchenPatrol"))) { extern int32 GenerateKitchenPatrol(); return GenerateKitchenPatrol(); }
    if (Params.Contains(TEXT("InspectEnemyPatrol"))) { extern int32 InspectEnemyPatrol(); return InspectEnemyPatrol(); }
    if (Params.Contains(TEXT("ChaseDespawn"))) { extern int32 GenerateChaseDespawn(); return GenerateChaseDespawn(); }
    if (Params.Contains(TEXT("ChaseAudio"))) { extern int32 GenerateChaseAudio(); return GenerateChaseAudio(); }
    if (Params.Contains(TEXT("EnemyContactDeath"))) { extern int32 GenerateEnemyContactDeath(); return GenerateEnemyContactDeath(); }
    if (Params.Contains(TEXT("ChaseTuning"))) { extern int32 GenerateChaseTuning(); return GenerateChaseTuning(); }
    if (Params.Contains(TEXT("CurtainPrompt"))) { extern int32 GenerateCurtainPrompt(); return GenerateCurtainPrompt(); }
    if (Params.Contains(TEXT("BathroomExitEncounter"))) { extern int32 GenerateBathroomExitEncounter(); return GenerateBathroomExitEncounter(); }
    if (Params.Contains(TEXT("ThreatWarning"))) { extern int32 GenerateThreatWarning(bool); return GenerateThreatWarning(Params.Contains(TEXT("ManagerOnly"))); }
    if (Params.Contains(TEXT("DeathShortcut"))) { extern int32 GenerateDeathShortcut(); return GenerateDeathShortcut(); }
    if (Params.Contains(TEXT("NamedKeyPrompts"))) { extern int32 GenerateKeyNames(); return GenerateKeyNames(); }
    if (Params.Contains(TEXT("GuardMapDoors"))) { extern int32 GuardMapDoors(); return GuardMapDoors(); }
    if (Params.Contains(TEXT("MapKnowledge"))) { extern int32 GenerateMapKnowledge(); return GenerateMapKnowledge(); }
    if (Params.Contains(TEXT("DoorHandleReveal"))) { extern int32 GenerateDoorHandleReveal(); return GenerateDoorHandleReveal(); }
    if (Params.Contains(TEXT("InteractionKey"))) { extern int32 GenerateInteractionKey(); return GenerateInteractionKey(); }
    if (Params.Contains(TEXT("FusePower"))) { extern int32 GenerateFusePower(); return GenerateFusePower(); }
    if (Params.Contains(TEXT("PasswordWidgets"))) { extern int32 UpdatePasswordWidgets(); return UpdatePasswordWidgets(); }
    if (Params.Contains(TEXT("StudyLogin"))) { extern int32 GenerateStudyLogin(); return GenerateStudyLogin(); }
    if (Params.Contains(TEXT("StudyPower"))) { extern int32 GenerateStudyPower(); return GenerateStudyPower(); }
    if (Params.Contains(TEXT("ToolboxInteraction"))) { extern int32 GenerateToolboxInteraction(); return GenerateToolboxInteraction(); }
    if (Params.Contains(TEXT("SafeKeyAndToolbox"))) { extern int32 GenerateSafeKeyAndToolbox(); return GenerateSafeKeyAndToolbox(); }
    if (Params.Contains(TEXT("ElectricalBoxInteraction"))) { extern int32 GenerateElectricalBoxInteraction(); return GenerateElectricalBoxInteraction(); }
    if (Params.Contains(TEXT("ElectricalBox"))) { extern int32 GenerateElectricalBox(); return GenerateElectricalBox(); }
    if (Params.Contains(TEXT("StudyCompanion"))) { extern int32 GenerateStudyCompanion(); return GenerateStudyCompanion(); }
    if (Params.Contains(TEXT("InspectStudyWall")))
    {
        auto* World=UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/LVL_LevelBuild_Graybox"));if(!World)return 1;
        for(AActor* Actor:World->PersistentLevel->Actors) if(auto* Brush=Cast<ABrush>(Actor))
            if(Brush->GetName()==TEXT("Brush_92") && Brush->Brush && Brush->Brush->Polys)
                for(const auto& Poly:Brush->Brush->Polys->Element) UE_LOG(LogTemp,Display,TEXT("STUDY_WALL_MATERIAL %s"),*GetPathNameSafe(Poly.Material));
        return 0;
    }
    if (Params.Contains(TEXT("MobileWhiteboard"))) { extern int32 GenerateMobileWhiteboard(); return GenerateMobileWhiteboard(); }
    if (Params.Contains(TEXT("StudyWhiteboard"))) { extern int32 GenerateStudyWhiteboard(); return GenerateStudyWhiteboard(); }
    if (Params.Contains(TEXT("CodeSafe"))) { extern int32 GenerateCodeSafe(); return GenerateCodeSafe(); }
    if (Params.Contains(TEXT("CheckpointTriggers"))) { extern int32 GenerateCheckpointTriggers(); return GenerateCheckpointTriggers(); }
    if (Params.Contains(TEXT("DeathCheckpoint"))) { extern int32 GenerateDeathCheckpoint(); return GenerateDeathCheckpoint(); }
    if (Params.Contains(TEXT("KeyInteraction"))) { extern int32 GenerateKeyInteraction(); return GenerateKeyInteraction(); }
    if (Params.Contains(TEXT("KeyVisual"))) { extern int32 GenerateKeyVisual(); return GenerateKeyVisual(); }
    if (Params.Contains(TEXT("FlashlightPickup"))) { extern int32 GenerateFlashlightPickup(); return GenerateFlashlightPickup(); }
    if (Params.Contains(TEXT("KeyPrompt"))) { extern int32 GenerateKeyPrompt(); return GenerateKeyPrompt(); }
    if (Params.Contains(TEXT("BoardWindows"))) return BoardExteriorWindows();
    if (Params.Contains(TEXT("Menus")))
    {
        extern int32 GenerateGameMenus();
        return GenerateGameMenus();
    }
    if (Params.Contains(TEXT("DoorText")))
    {
        extern int32 GenerateDoorTextPrompts();
        return GenerateDoorTextPrompts();
    }
    if (Params.Contains(TEXT("FixProjection")))
    {
        extern int32 FixMapProjection();
        return FixMapProjection();
    }
    if (Params.Contains(TEXT("Explore")))
    {
        extern int32 GenerateExploredMap();
        return GenerateExploredMap();
    }
    if (Params.Contains(TEXT("InspectDoors")))
    {
        extern int32 InspectMapDoors();
        return InspectMapDoors();
    }
    if (Params.Contains(TEXT("Generate")))
    {
        extern int32 GenerateMapBlueprints();
        return GenerateMapBlueprints();
    }
    return ExportGeometry();
}
