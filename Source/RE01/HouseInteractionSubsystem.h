#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Components/SlateWrapperTypes.h"
#include "HouseInteractionSubsystem.generated.h"

class UBoxComponent;
class UMaterialInterface;
class UPostProcessComponent;
class UTextRenderComponent;
class SWidget;
class UWidget;

UCLASS()
class RE01_API UHouseInteractionSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    UHouseInteractionSubsystem();
    void RecordMagazine() { bReadMagazine=true; }
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Deinitialize() override;
    virtual void Tick(float DeltaTime) override;
    virtual bool IsTickableWhenPaused() const override { return true; }
    virtual bool IsTickable() const override { return Effects.IsValid() && Super::IsTickable(); }
    virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UHouseInteractionSubsystem, STATGROUP_Tickables); }

protected:
    virtual bool DoesSupportWorldType(EWorldType::Type Type) const override
    {
        return Type == EWorldType::Game || Type == EWorldType::PIE;
    }

private:
    friend class UCheckpointSession;
    friend class UReadingFiles;
    bool bReadMagazine=false;
    TMap<FName,FText> BirthdayMail;
    UFUNCTION()
    void RecordBirthdayMail();
    TWeakObjectPtr<AActor> Checkpoint;
    TWeakObjectPtr<AActor> StudyComputer;
    TWeakObjectPtr<class UUserWidget> PasswordScreen;
    TWeakObjectPtr<UWidget> OpeningMenu;
    TWeakObjectPtr<AActor> OpeningCamera;
    friend class FWritingDeskInput;
    TSharedPtr<class FWritingDeskInput> DeskInput;
    TWeakObjectPtr<AActor> DeskWriter;
    TWeakObjectPtr<AActor> DeskLantern,DeskGlass;
    TWeakObjectPtr<class UMaterialInstanceDynamic> DeskPaper,DeskFlame;
    TWeakObjectPtr<class UPointLightComponent> DeskLight;
    float DeskZoom=0;
    bool bInspectPaper=false;
    int32 PaperRow=0;
    double DeskStartTime=0;
    float DeskIntensity=0;
    bool bDeskFading=false;
    double LastDeskTick=0;
    bool DeskHit(APlayerController& PC,int32& Row) const;
    void UpdateOpeningShot(APlayerController& PC);
    void ReleaseDeskInput();
    TOptional<bool> OpeningHUDVisible;
    TMap<TWeakObjectPtr<UWidget>,ESlateVisibility> OpeningOverlays;
    void HideOpeningOverlay(UWidget* Widget);
    void ShowOpeningShot(UUserWidget& Menu);
    void CloseOpeningShot();
    TOptional<FString> LastPasswordInput;
    void OnScreenRemoved(UWidget* Widget);
    bool bCheckpointReady=false;
    bool bAwaitingRetry=false;
    UFUNCTION()
    void OnCheckpointConsumed(AActor* Trigger);
    UPROPERTY()
    TObjectPtr<UMaterialInterface> Outline;
    TWeakObjectPtr<UPostProcessComponent> Effects;
    TArray<TWeakObjectPtr<UTextRenderComponent>> Prompts;
    TWeakObjectPtr<AActor> Highlighted;
    TWeakObjectPtr<UBoxComponent> SpawnBarrier;
    void CreateSpawnBarrier(const FVector& Start);
    void UpdateSpawnBarrier(const APawn& Player);
    UPROPERTY()
    TObjectPtr<class UStaticMesh> BoundaryPlane;
    UPROPERTY()
    TObjectPtr<UMaterialInterface> BoundaryMaterial;
    TWeakObjectPtr<class UStaticMeshComponent> BoundarySigns;
    TWeakObjectPtr<class UMaterialInstanceDynamic> BoundaryFade;
    double PushStart=-1.;
    double LeftBoundary=-1.;
    uint8 OutdoorVisits=0;
    double DriveStartX=0;
    void DiscoverGrounds(const APawn& Player);
    void OnScreenAdded(UWidget* Widget, ULocalPlayer* LocalPlayer);
    TWeakObjectPtr<class UUserWidget> PendingMap;
    void UpdateGroundMap(UUserWidget& Map, const APawn& Player);
    TWeakObjectPtr<AActor> Typewriter;
    TWeakObjectPtr<UTextRenderComponent> SavePrompt;
    TSharedPtr<SWidget> SavedHint;
    double SavedHintEnd=0.;
    void UpdateTypewriter(APlayerController* PC);
    TWeakObjectPtr<AActor> DrivewayGate;
    TWeakObjectPtr<UTextRenderComponent> GatePrompt;
    TArray<TWeakObjectPtr<UTextRenderComponent>> DoorLabels;
    TSharedPtr<SWidget> ControlHint;
    double WalkingTime=0.;
    double SprintPromptUntil=0.;
    double FlashlightPromptUntil=0.;
    bool bHadFlashlight=false;
    void UpdateControlHints(APawn* Player,float DeltaTime);
    TSharedPtr<SWidget> GateHint;
    bool bGateTried=false;
    double GateLockedUntil=0;
    double MapHintUntil=0;
    TSharedPtr<SWidget> MapHint;
    void UpdateGateHint(APlayerController* PC);
    TWeakObjectPtr<AActor> FenceCover;
    UPROPERTY(Transient)
    TSubclassOf<APawn> BalconyEnemyClass;
    TWeakObjectPtr<APawn> KitchenPatrol;
    TWeakObjectPtr<APawn> BalconyEnemy;
    bool bHallEncountered=false;
    bool bUpstairsIntercepted=false;
    bool bKitchenIntercepted=false;
    double KitchenSightDeadline=-1.;
    TWeakObjectPtr<AActor> PassageDoor;
    FVector PassageCenter=FVector::ZeroVector;
    FVector PassageDirection=FVector::ZeroVector;
    double PassageDeadline=0;
    bool StartChaseAt(const FVector& Location,const FVector& Direction);
    void CheckEscapeRoutes(APawn& Player,APlayerController& PC);
    void UpdatePassage(const APawn& Player);
    TWeakObjectPtr<AActor> PowerPanel;
    TWeakObjectPtr<UStaticMeshComponent> BedroomLeaf;
    TWeakObjectPtr<UStaticMeshComponent> BalconyLeaf;
    TArray<TWeakObjectPtr<UStaticMeshComponent>> WalkOpenedDoors;
    TWeakObjectPtr<class ACharacter> PowerWalker;
    UPROPERTY()
    TObjectPtr<class UBlendSpace> WalkBlend;
    bool bPowerWalkTriggered=false;
    int32 WalkPoint=0;
    double LandingEnd=0.;
    void UpdatePowerWalk(APawn& Player,APlayerController& PC,float DeltaTime);
    void TryBalconyAmbush(APawn& Player);
    void FollowHallway(const APawn& Player);
    TSharedPtr<SWidget> CrouchHint;
    double CrouchHintEnd=0;
    void ArmCrouchTrigger(AActor& Cover, APawn& Player);
    UFUNCTION()
    void OnCrouchEntry(UPrimitiveComponent* Trigger, AActor* Other, UPrimitiveComponent* OtherComponent,
                       int32 BodyIndex, bool bFromSweep, const FHitResult& Hit);
    void ShowCrouchHint(UPrimitiveComponent& Trigger);
    void SetViewportHint(TSharedPtr<SWidget>& Widget, bool bShow, const TCHAR* Text);
    void SetFocus(AActor* Target);
};
