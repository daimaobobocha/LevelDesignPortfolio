#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "HouseInteractionSubsystem.generated.h"

class UBoxComponent;
class UMaterialInterface;
class UPostProcessComponent;
class UTextRenderComponent;
class SWidget;

UCLASS()
class RE01_API UHouseInteractionSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    UHouseInteractionSubsystem();
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Deinitialize() override;
    virtual void Tick(float DeltaTime) override;
    virtual bool IsTickableWhenPaused() const override { return true; }
    virtual bool IsTickable() const override { return Effects.IsValid() && Super::IsTickable(); }
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UHouseInteractionSubsystem, STATGROUP_Tickables); }

protected:
    virtual bool DoesSupportWorldType(EWorldType::Type Type) const override
    {
        return Type == EWorldType::Game || Type == EWorldType::PIE;
    }

private:
    UPROPERTY()
    TObjectPtr<UMaterialInterface> Outline;
    TWeakObjectPtr<UPostProcessComponent> Effects;
    TArray<TWeakObjectPtr<UTextRenderComponent>> Prompts;
    TWeakObjectPtr<AActor> Highlighted;
    TWeakObjectPtr<UBoxComponent> Barrier;
    TWeakObjectPtr<UBoxComponent> SpawnBarrier;
    TSharedPtr<SWidget> Hint;
    void SetHint(bool bShow);
    void SetFocus(AActor* Target);
};
