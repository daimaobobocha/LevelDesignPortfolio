#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "BatteryGraphics.generated.h"

// Keep the temporary graphics profile across checkpoint travel.
UCLASS()
class UBatteryGraphics : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    void Update(UWorld& World);
    virtual void Deinitialize() override;
private:
    struct FHouseLight
    {
        TWeakObjectPtr<class UPointLightComponent> Component;
        float OriginalFade;
        float OriginalDistance;
    };
    TWeakObjectPtr<UWorld> LightWorld;
    TArray<FHouseLight> HouseLights;
    void ConfigureLights(UWorld& World);
    void UpdateFloor(const APawn& Player);
    int32 FloorStep=0;
    void Restore();
    bool bApplied=false;
    double NextCheck=0;
    FIntPoint LastSize=FIntPoint::ZeroValue;
};
