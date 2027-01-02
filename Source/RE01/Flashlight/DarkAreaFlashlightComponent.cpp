#include "DarkAreaFlashlightComponent.h"

#include "DarkAreaFlashlightSubsystem.h"
#include "Components/BoxComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

DEFINE_LOG_CATEGORY_STATIC(LogDarkAreaFlashlight, Log, All);

UDarkAreaFlashlightComponent::UDarkAreaFlashlightComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

void UDarkAreaFlashlightComponent::BeginPlay()
{
    Super::BeginPlay();
    // Run after character movement and existing Blueprint gameplay/latent actions.
    AddTickPrerequisiteActor(GetOwner());
    if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
    {
        AddTickPrerequisiteComponent(Character->GetCharacterMovement());
    }
    ResolveSpotLight();
    RefreshFlashlight();
}

void UDarkAreaFlashlightComponent::ResolveSpotLight()
{
    if (SpotLight.IsValid() || !GetOwner())
    {
        return;
    }
    TInlineComponentArray<USpotLightComponent*> Lights(GetOwner());
    for (USpotLightComponent* Light : Lights)
    {
        if (Light->GetFName() == SpotLightComponentName)
        {
            SpotLight = Light;
            return;
        }
    }
    // SCS runtime names may differ from their editor display label.
    // A unique existing spotlight is safe; multiple ambiguous lights are not.
    if (Lights.Num() == 1)
    {
        SpotLight = Lights[0];
    }
    else if (!bReportedMissingLight)
    {
        UE_LOG(LogDarkAreaFlashlight, Warning, TEXT("%s: cannot uniquely resolve existing SpotLight '%s' (%d candidates). No light created."),
            *GetNameSafe(GetOwner()), *SpotLightComponentName.ToString(), Lights.Num());
        bReportedMissingLight = true;
    }
}

bool UDarkAreaFlashlightComponent::CanTurnOnFlashlight_Implementation() const
{
    return true;
}

void UDarkAreaFlashlightComponent::SetFlashlightAllowed(bool bAllowed)
{
    bAllowFlashlight = bAllowed;
    RefreshFlashlight();
}

bool UDarkAreaFlashlightComponent::RequestFlashlightPickup(AActor* Pickup)
{
    ACharacter* Character = Cast<ACharacter>(GetOwner());
    auto* Registry = GetWorld() ? GetWorld()->GetSubsystem<UDarkAreaFlashlightSubsystem>() : nullptr;
    return Character && Registry && Registry->RequestFlashlightPickup(*Character, *this, Pickup);
}

void UDarkAreaFlashlightComponent::ToggleFlashlight()
{
    if (!bHasCollectedFlashlight) return;
    bSwitchOn = !bSwitchOn;
    RefreshFlashlight();
}

void UDarkAreaFlashlightComponent::RefreshFlashlight()
{
    UWorld* World = GetWorld();
    ACharacter* Character = Cast<ACharacter>(GetOwner());
    if (!World || !World->IsGameWorld() || !Character)
    {
        return;
    }
    UDarkAreaFlashlightSubsystem* Registry = World->GetSubsystem<UDarkAreaFlashlightSubsystem>();
    if (!Registry)
    {
        return;
    }
    ResolveSpotLight();
    Registry->UpdateFlashlightPickups(*Character, *this);
    if (bLogTransitions)
    {
        TSet<TWeakObjectPtr<UBoxComponent>> Boxes;
        Registry->CollectOverlappingBoxes(*Character, Boxes);
        ActiveBoxCount = Boxes.Num();
    }
    const bool bPreviousOn = bIsFlashlightOn;
    bIsFlashlightOn = bHasCollectedFlashlight && bSwitchOn && bAllowFlashlight && CanTurnOnFlashlight();

    if (USpotLightComponent* Light = SpotLight.Get())
    {
        // Enforce the final render state if an old Blueprint event also writes visibility.
        // This touches only this existing light, never its children or other gameplay.
        Light->SetVisibility(bIsFlashlightOn, false);
        Light->SetHiddenInGame(!bIsFlashlightOn, false);
    }
    if (bLogTransitions && bPreviousOn != bIsFlashlightOn)
    {
        UE_LOG(LogDarkAreaFlashlight, Display, TEXT("%s Light=%s"), *Character->GetName(), bIsFlashlightOn ? TEXT("ON") : TEXT("OFF"));
    }
}

void UDarkAreaFlashlightComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    const auto* PC = GetWorld()->GetFirstPlayerController();
    if (bHasCollectedFlashlight && PC && PC->GetPawn()==GetOwner() && PC->GetViewTarget()==GetOwner()
        && !PC->IsPaused() && PC->WasInputKeyJustPressed(EKeys::Q))
    {
        ToggleFlashlight();
        return;
    }
    RefreshFlashlight();
}

void UDarkAreaFlashlightComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    bSwitchOn = false;
    SpotLight.Reset();
    Super::EndPlay(EndPlayReason);
}
