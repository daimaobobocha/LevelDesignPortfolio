#pragma once

#include "CoreMinimal.h"
#include "Components/SlateWrapperTypes.h"

class UUserWidget;

// The viewport and the CRT have separate Slate parents. Share only their UI state,
// never the widget, player controller, input focus or a previous world's pointers.
struct FStudyScreenState
{
    explicit FStudyScreenState(UUserWidget& Screen);
    static UUserWidget* InteractiveWidget(AActor& Computer);
    void DrawMonitor(AActor& Computer) const;
    void Restore(AActor& Computer) const;

private:
    void Apply(UUserWidget& Screen) const;
    FString Move;
    FString EnterAttempt;
    bool bAuthenticated = false;
    TMap<FName, ESlateVisibility> Visibility;
    TMap<FName, FText> Text;
};
