#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ClimbLadder.generated.h"

class UBoxComponent;
class UInstancedStaticMeshComponent;
class UTextRenderComponent;

/** Place the origin at the foot of the wall, with local +X pointing into the landing. */
UCLASS()
class RE01_API AClimbLadder : public AActor
{
    GENERATED_BODY()
public:
    AClimbLadder();
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ladder", meta=(ClampMin="120", ClampMax="2000", Units="cm"))
    float LadderHeight = 240.f;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Ladder", meta=(ClampMin="30", ClampMax="400"))
    float ClimbSpeed = 135.f;

private:
    UPROPERTY(VisibleAnywhere, Category="Ladder")
    TObjectPtr<UInstancedStaticMeshComponent> Rails;
    UPROPERTY(VisibleAnywhere, Category="Ladder")
    TObjectPtr<UInstancedStaticMeshComponent> Fittings;
    UPROPERTY(VisibleAnywhere, Category="Ladder")
    TObjectPtr<UInstancedStaticMeshComponent> Rungs;
    UPROPERTY(VisibleAnywhere, Category="Ladder")
    TObjectPtr<UBoxComponent> Body;
    UPROPERTY(VisibleAnywhere, Category="Ladder")
    TObjectPtr<UTextRenderComponent> Prompt;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> PromptBacking;

    enum class EPhase { Idle, Mounting, Climbing, SteppingOff };
    EPhase Phase = EPhase::Idle;
    TWeakObjectPtr<ACharacter> Climber;
    FVector StartPosition;
    FRotator StartView;
    float Elapsed = 0;
    float Height = 0;
    bool bAtTop = false;

    bool CanMount(APlayerController* PC, ACharacter* Player, bool& bTop) const;
    void Interact();
    void Release();
    bool MoveTo(ACharacter* Player, const FVector& Destination);
};
