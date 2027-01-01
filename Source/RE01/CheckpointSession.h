#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "CheckpointSession.generated.h"

class UHouseInteractionSubsystem;
struct FHouseSnapshot;

// Lives across a retry's level travel, but never across separate play sessions.
UCLASS()
class RE01_API UCheckpointSession : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    void BeginHouse(UHouseInteractionSubsystem& House, APawn& Player);
    void Capture(UHouseInteractionSubsystem& House, const AActor* Consumed, TOptional<double> Health = {});
    bool SaveAtTypewriter(UHouseInteractionSubsystem& House, APawn& Player, const AActor& Machine);
    void Retry(UWorld& World);

private:
    TSharedPtr<const FHouseSnapshot> Saved;
    bool bRestoring = false;
};
