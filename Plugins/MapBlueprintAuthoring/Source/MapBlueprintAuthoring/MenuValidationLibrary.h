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
    static bool DispatchDeskInput(APlayerController* Controller, bool bEscape);
    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool DispatchActorKey(AActor* Actor, FName KeyName);
    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool DispatchWidgetKey(UUserWidget* Widget, FName KeyName, bool bRepeat=false);

    UFUNCTION(BlueprintPure, Category="Menu Tests")
    static FString GetPIEStopShortcut();

    UFUNCTION(BlueprintPure, Category="Menu Tests")
    static bool HasPauseKeyBindings(UClass* MenuClass);

    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool RenderMenu(UUserWidget* Widget, const FString& OutputPath);

    // Capture only the live PIE viewport, including its UMG overlays.
    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool CaptureGameplayFrame(UObject* WorldContextObject, const FString& OutputPath);

    // Send input through the real player input stack (respects range/priority/consumption).
    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool SetPlayerKey(APlayerController* Controller, FName KeyName, bool bPressed);

    UFUNCTION(BlueprintCallable, Category="Menu Tests")
    static bool ClickWidgetButton(UUserWidget* Widget, FName ButtonName);
};
