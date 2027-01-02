#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "ReadingFiles.generated.h"

class UCanvasPanel;
class UHouseInteractionSubsystem;

// A child of the pause menu. Reading never changes the world's pause or input mode.
UCLASS()
class RE01_API UReadingFiles : public UUserWidget
{
    GENERATED_BODY()
public:
    static void Install(UUserWidget& Menu, UHouseInteractionSubsystem& House);
    virtual FReply NativeOnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event) override;
    virtual FReply NativeOnMouseWheel(const FGeometry& Geometry,const FPointerEvent& Event) override;
    virtual FReply NativeOnMouseButtonDown(const FGeometry& Geometry,const FPointerEvent& Event) override;
private:
    TWeakObjectPtr<UUserWidget> OwnerMenu;
    UPROPERTY() TObjectPtr<UCanvasPanel> Index;
    UPROPERTY() TObjectPtr<UCanvasPanel> Letter;
    UPROPERTY() TObjectPtr<UCanvasPanel> Book;
    UPROPERTY() TObjectPtr<class UImage> Page;
    UPROPERTY() TObjectPtr<class UTextBlock> Counter;
    UPROPERTY() TObjectPtr<class UButton> Prev;
    UPROPERTY() TObjectPtr<class UButton> Next;
    UPROPERTY() TObjectPtr<UTexture2D> Rules;
    UPROPERTY() TObjectPtr<UTexture2D> Examples;
    void Build(UHouseInteractionSubsystem& House);
    void ShowPanel(UCanvasPanel* Panel);
    UFUNCTION() void OpenFiles();
    UFUNCTION() void OpenBook();
    UFUNCTION() void OpenMail();
    UFUNCTION() void Back();
    UFUNCTION() void SecondPage();
};
