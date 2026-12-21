#include "HiddenDoorSubsystem.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

void UHiddenDoorSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    const FString Level = UGameplayStatics::GetCurrentLevelName(&World);
    if (Level != TEXT("LVL_LevelBuild") && Level != TEXT("LVL_LevelBuild_Graybox")) return;

    for (TActorIterator<AActor> It(&World); It; ++It)
    {
        AActor* Door = *It;
        if (Door->GetClass()->GetPathName() != TEXT("/Game/Actors/BP_Door1.BP_Door1_C") ||
            !Door->GetActorLocation().Equals(FVector(520,-292,200), 1.0)) continue;

        // Suppress the original overlap-driven E binding and both prompt faces.
        // Blocking collision on the wall panel stays active until interaction.
        TInlineComponentArray<UPrimitiveComponent*> Components(Door);
        for (UPrimitiveComponent* Part : Components)
        {
            Part->SetGenerateOverlapEvents(false);
            if (Part->IsA<UTextRenderComponent>()) Part->SetHiddenInGame(true);
        }
        Door->DisableInput(World.GetFirstPlayerController());
        Panel = Door->FindComponentByClass<UStaticMeshComponent>();
        Trigger = Door->FindComponentByClass<UBoxComponent>();
        return;
    }
    UE_LOG(LogTemp, Warning, TEXT("Stairwell door not found in %s"), *Level);
}

void UHiddenDoorSubsystem::Tick(float)
{
    APlayerController* PC = GetWorld()->GetFirstPlayerController();
    if (!PC || !PC->GetPawn() || !PC->WasInputKeyJustPressed(EKeys::E)) return;
    const FVector Local = Trigger->GetComponentTransform().InverseTransformPosition(PC->GetPawn()->GetActorLocation());
    const FVector Extent = Trigger->GetUnscaledBoxExtent();
    if (!FBox(-Extent, Extent).IsInsideOrOn(Local)) return;

    Panel->SetVisibility(false);
    Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Panel.Reset();
}
