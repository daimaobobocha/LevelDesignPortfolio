#pragma once
#include "Commandlets/Commandlet.h"
#include "MapBlueprintAuthoringCommandlet.generated.h"

UCLASS()
class UMapBlueprintAuthoringCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UMapBlueprintAuthoringCommandlet();
    virtual int32 Main(const FString& Params) override;
};
