#pragma once

#include "Kismet/BlueprintFunctionLibrary.h"
#include "ItemAim.generated.h"

UCLASS()
class RE01_API UItemAim : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    // End is the original reach of this item. Keep prompts and E checks on the same trace.
    UFUNCTION(BlueprintCallable, Category="Interaction", meta=(WorldContext="WorldContextObject", AutoCreateRefTerm="ActorsToIgnore"))
    static bool TraceItem(const UObject* WorldContextObject, FVector Start, FVector End,
                          const TArray<AActor*>& ActorsToIgnore, FHitResult& OutHit);
};
