#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "HiddenDoorSubsystem.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

UCLASS(BlueprintType)
class RE01_API UHiddenDoorSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UHiddenDoorSubsystem, STATGROUP_Tickables); }
    virtual bool IsTickable() const override { return bCollected && Panel.IsValid() && Trigger.IsValid() && Super::IsTickable(); }

    /** Called by the future clue pickup. The player must still interact at the door. */
    UFUNCTION(BlueprintCallable, Category="Hidden Door")
    void CollectHiddenDoorClue() { bCollected = true; }

    UFUNCTION(BlueprintPure, Category="Hidden Door")
    bool HasHiddenDoorClue() const { return bCollected; }

protected:
    virtual bool DoesSupportWorldType(EWorldType::Type Type) const override
    {
        return Type == EWorldType::Game || Type == EWorldType::PIE;
    }

private:
    bool bCollected = false;
    TWeakObjectPtr<UStaticMeshComponent> Panel;
    TWeakObjectPtr<UBoxComponent> Trigger;
};
