#include "CoreMinimal.h"
#include "Engine/Blueprint.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNode.h"
#include "Components/PrimitiveComponent.h"
#include "Components/BoxComponent.h"
#include "FileHelpers.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/UnrealType.h"

int32 InspectMapDoors()
{
    FString Out;
    const TCHAR* Names[]={TEXT("BP_Door"),TEXT("BP_Door1"),TEXT("BP_Door2"),TEXT("BP_Door_OneSide"),TEXT("BP_Door_WithKey"),TEXT("BP_Key"),TEXT("BP_ShooterCharacter")};
    for(const TCHAR* Name:Names)
    {
        const TCHAR* Directory=FString(Name)==TEXT("BP_ShooterCharacter")?TEXT("/Game/Variant_Shooter/Blueprints/"):TEXT("/Game/Actors/");
        UBlueprint* BP=LoadObject<UBlueprint>(nullptr,*FString::Printf(TEXT("%s%s.%s"),Directory,Name,Name));
        if(!BP) continue;
        Out+=FString::Printf(TEXT("\nBLUEPRINT %s parent=%s\n"),Name,*BP->ParentClass->GetPathName());
        for(const auto& V:BP->NewVariables) Out+=FString::Printf(TEXT("VAR %s %s default=%s\n"),*V.VarName.ToString(),*V.VarType.PinCategory.ToString(),*V.DefaultValue);
        TArray<UEdGraph*> Graphs; BP->GetAllGraphs(Graphs);
        for(UEdGraph* G:Graphs)
        {
            Out+=TEXT("GRAPH ")+G->GetName()+TEXT("\n");
            for(UEdGraphNode* N:G->Nodes)
            {
                Out+=FString::Printf(TEXT("NODE %s [%s] %s\n"),*N->GetName(),*N->GetClass()->GetName(),*N->GetNodeTitle(ENodeTitleType::FullTitle).ToString().Replace(TEXT("\n"),TEXT(" / ")));
                for(UEdGraphPin* P:N->Pins)
                {
                    Out+=FString::Printf(TEXT("  %s %s default=%s %s"),P->Direction==EGPD_Input?TEXT("IN"):TEXT("OUT"),*P->PinName.ToString(),*P->DefaultValue,P->DefaultObject?*P->DefaultObject->GetPathName():TEXT(""));
                    for(auto* L:P->LinkedTo) Out+=TEXT(" -> ")+L->GetOwningNode()->GetName()+TEXT(".")+L->PinName.ToString();
                    Out+=TEXT("\n");
                }
            }
        }
    }
    UWorld* W=UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/LVL_LevelBuild"));
    if(!W) return 1;
    for(AActor* A:W->PersistentLevel->Actors)
    {
        if(!A || (!A->GetClass()->GetName().Contains(TEXT("Door")) && !A->GetClass()->GetName().Contains(TEXT("BP_Key")))) continue;
        Out+=FString::Printf(TEXT("\nINSTANCE %s name=%s class=%s loc=%s rot=%s\n"),*A->GetActorLabel(),*A->GetName(),*A->GetClass()->GetPathName(),*A->GetActorLocation().ToString(),*A->GetActorRotation().ToString());
        for(TFieldIterator<FProperty> It(A->GetClass());It;++It)
        {
            if(!It->GetOwnerClass()->HasAnyClassFlags(CLASS_CompiledFromBlueprint)) continue;
            FString Value; It->ExportText_InContainer(0,Value,A,A,A,PPF_None);
            Out+=TEXT("  PROPERTY ")+It->GetName()+TEXT(" = ")+Value+TEXT("\n");
        }
        TInlineComponentArray<UPrimitiveComponent*> Comps(A);
        for(auto* C:Comps) Out+=FString::Printf(TEXT("  COMP %s loc=%s rot=%s bounds=%s extent=%s\n"),*C->GetName(),*C->GetComponentLocation().ToString(),*C->GetComponentRotation().ToString(),*C->Bounds.Origin.ToString(),*C->Bounds.BoxExtent.ToString());
    }
    FFileHelper::SaveStringToFile(Out,*(FPaths::ProjectSavedDir()/TEXT("MapAuthoring/door_inspection.txt")));
    return 0;
}
