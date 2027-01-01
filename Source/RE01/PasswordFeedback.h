#pragma once

#include "CoreMinimal.h"

class UUserWidget;

// The interactive widget ticks while paused. The physical CRT updates on state changes.
void UpdatePasswordFeedback(UUserWidget& Screen, TOptional<FString>* Previous = nullptr);
