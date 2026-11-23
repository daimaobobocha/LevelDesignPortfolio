#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "MenuValidationLibrary.generated.h"

class UUserWidget;

// Editor-only test adapters. No game asset references this class.
UCLASS()
class UMenuValidationLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool DispatchWidgetKey(UUserWidget* Widget, FName KeyName, bool bRepeat=false);

    UFUNCTION(BlueprintPure, Category="Menu Tests")
    static FString GetPIEStopShortcut();

    UFUNCTION(BlueprintPure, Category="Menu Tests")
    static bool HasPauseKeyBindings(UClass* MenuClass);

    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool RenderMenu(UUserWidget* Widget, const FString& OutputPath);
};
