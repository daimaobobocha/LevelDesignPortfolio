#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StudyMagazine.generated.h"

class SWidget;
class SImage;
class STextBlock;
class UTexture2D;
class UBoxComponent;
class UTextRenderComponent;
struct FSlateBrush;

UCLASS()
class RE01_API AStudyMagazine : public AActor
{
    GENERATED_BODY()
public:
    AStudyMagazine();
    UTexture2D* GetExamplePage() const { return ExamplePage.Get(); }
    virtual void Tick(float DeltaSeconds) override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

    UPROPERTY(VisibleAnywhere, Category="Magazine")
    TObjectPtr<UStaticMeshComponent> Cover;

    UPROPERTY(EditAnywhere, Category="Magazine")
    TObjectPtr<UTexture2D> RulesPage;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Magazine")
    bool bFocused = false;

    UPROPERTY(VisibleInstanceOnly, Transient, Category="Magazine")
    bool bReading = false;

private:
    UPROPERTY()
    TObjectPtr<UBoxComponent> Target;
    UPROPERTY(VisibleAnywhere, Category="Magazine")
    TObjectPtr<UTextRenderComponent> ReadPrompt;
    UPROPERTY(Transient)
    TObjectPtr<UInputComponent> ReaderInput;
    UPROPERTY()
    TObjectPtr<UTexture2D> ExamplePage;
    TSharedPtr<SWidget> Overlay;
    TSharedPtr<FSlateBrush> PageBrush;
    TSharedPtr<SImage> PageImage;
    TSharedPtr<STextBlock> PageHint;
    void PreviousPage();
    void NextPage();
    void ShowSpread(UTexture2D* Texture, const TCHAR* Hint);
    bool CanRead(APlayerController* PC) const;
    void SetFocus(bool bShow);
    void Read();
    void Close();
    void RemoveOverlay();
};
