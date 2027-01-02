#include "HouseInteractionSubsystem.h"
#include "Blueprint/UserWidget.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Components/PanelWidget.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/HUD.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/SViewport.h"

class FWritingDeskInput final : public IInputProcessor
{
    TWeakObjectPtr<UHouseInteractionSubsystem> Owner;
    bool Active() const
    {
        auto* Menu=Owner.IsValid()?Owner->OpeningMenu.Get():nullptr;
        return Menu && Menu->HasKeyboardFocus();
    }
public:
    explicit FWritingDeskInput(UHouseInteractionSubsystem* House):Owner(House){}
    int32 Pending=0;
    void Tick(float,FSlateApplication&,TSharedRef<ICursor>) override {}
    bool HandleKeyDownEvent(FSlateApplication&,const FKeyEvent& Event) override
    {
        if(!Active() || Event.GetKey()!=EKeys::Escape)return false;
        Owner->bInspectPaper=false;
        Pending=0;
        return true;
    }
    bool HandleMouseButtonDownEvent(FSlateApplication&,const FPointerEvent& Event) override
    {
        if(!Active() || Event.GetEffectingButton()!=EKeys::LeftMouseButton)return false;
        auto* House=Owner.Get();
        auto* Viewport=House->GetWorld()->GetGameViewport();
        auto View=Viewport?Viewport->GetGameViewportWidget():nullptr;
        if(!View || !View->GetCachedGeometry().IsUnderLocation(Event.GetScreenSpacePosition()))return false;
        auto* PC=House->GetWorld()->GetFirstPlayerController();
        int32 Row=0;
        if(PC && House->DeskHit(*PC,Row))
        {
            if(House->DeskZoom==0)House->bInspectPaper=true;
            else if(House->DeskZoom==1 && House->bInspectPaper)Pending=Row;
        }
        return true;
    }
};

void UHouseInteractionSubsystem::ReleaseDeskInput()
{
    if(DeskInput && FSlateApplication::IsInitialized())
        FSlateApplication::Get().UnregisterInputPreProcessor(DeskInput);
    DeskInput.Reset();
}

bool UHouseInteractionSubsystem::DeskHit(APlayerController& PC,int32& Row) const
{
    Row=0;
    FHitResult Hit;
    if(!DeskWriter.IsValid() || !PC.GetHitResultUnderCursorByChannel(
        UEngineTypes::ConvertToTraceType(ECC_Visibility),true,Hit) || !Hit.GetActor())return false;
    if(Hit.GetActor()!=DeskWriter.Get())
        return DeskZoom==0 && (Hit.GetActor()==DeskLantern.Get() || Hit.GetActor()==DeskGlass.Get());
    // Convert the actual hit on the front of the sheet to the 512px print swatch.
    const FVector Local=DeskWriter->GetActorTransform().InverseTransformPosition(Hit.ImpactPoint);
    const double Y=256-(Local.Z-27.3)*504/20.5;
    const double X=256-Local.X*504/23;
    if(FMath::Abs(Local.Y-11.885)<.15 && X>=68)
    {
        if(FMath::Abs(Y-213)<20 && X<=254)Row=1;
        if(FMath::Abs(Y-260)<20 && X<=239)Row=2;
    }
    return true;
}

void UHouseInteractionSubsystem::UpdateOpeningShot(APlayerController& PC)
{
    // The start menu pauses world time. Both the wick and dolly use real seconds.
    const double Now=FPlatformTime::Seconds();
    const float Dt=FMath::Clamp(Now-LastDeskTick,0.,.08);
    LastDeskTick=Now;
    if(DeskStartTime==0)DeskStartTime=Now;
    const float Elapsed=Now-DeskStartTime;
    const float Rise=FMath::SmoothStep(0.f,5.f,Elapsed);
    const float T=FMath::Max(0.f,Elapsed-5.f);
    const float Flame=Rise*(.83f+.17f*FMath::Sin(T*3.2f)+.09f*FMath::Sin(T*6.7f)+.055f*FMath::Sin(T*14.1f)+.03f*FMath::Sin(T*23.5f));
    if(bDeskFading && PC.PlayerCameraManager)
    {
        PC.PlayerCameraManager->SetManualCameraFade(1.f-Rise,FLinearColor::Black,false);
        if(Elapsed>=5.f)
        {
            PC.PlayerCameraManager->StopCameraFade();
            bDeskFading=false;
        }
    }
    if(auto* Light=DeskLight.Get())Light->SetIntensity(DeskIntensity*Flame);
    if(auto* Glass=DeskFlame.Get())Glass->SetScalarParameterValue(TEXT("Flame"),5.5f*Flame);
    auto* Writer=DeskWriter.Get();
    auto* Camera=OpeningCamera.Get();
    if(!Writer || !Camera || !DeskInput)return;
    if(DeskInput->Pending)
    {
        const FName Action=DeskInput->Pending==1?FName("ResumeGame"):FName("QuitGame");
        DeskInput->Pending=0;
        if(auto* Menu=OpeningMenu.Get())
            if(auto* Fn=Menu->FindFunction(Action))Menu->ProcessEvent(Fn,nullptr);
        return;
    }
    const float Old=DeskZoom;
    DeskZoom=FMath::Clamp(Old+(bInspectPaper?1.f:-1.f)*Dt/.78f,0.f,1.f);
    if(Old!=DeskZoom)
    {
        const double A=FMath::SmoothStep(0.f,1.f,DeskZoom);
        const FRotator Wide(-25,160,0);
        const FTransform Frame=Writer->GetActorTransform();
        const FVector Paper=Frame.TransformPosition(FVector(0,11.885,29.45));
        const FVector Close=Frame.TransformPosition(FVector(0,-29,33.5));
        const FVector Eye=FMath::Lerp(FVector(850,-12,-2505)-Wide.Vector()*117.9586,Close,A);
        const FVector Target=FMath::Lerp(FVector(850,-12,-2505),Paper,A);
        Camera->SetActorLocationAndRotation(Eye,(Target-Eye).Rotation());
        if(PC.PlayerCameraManager)PC.PlayerCameraManager->UpdateCamera(0.f);
    }
    int32 Row=0;
    const bool OnDeskItem=DeskHit(PC,Row);
    SetFocus(OnDeskItem && !bInspectPaper && DeskZoom==0 ? Writer : nullptr);
    if(!bInspectPaper || DeskZoom!=1)Row=0;
    if(PaperRow!=Row)
    {
        PaperRow=Row;
        if(auto* Page=DeskPaper.Get())Page->SetScalarParameterValue(TEXT("Selection"),Row);
    }
}


void UHouseInteractionSubsystem::HideOpeningOverlay(UWidget* Widget)
{
    if(!Widget || Widget==OpeningMenu.Get() || OpeningOverlays.Contains(Widget))return;
    OpeningOverlays.Add(Widget,Widget->GetVisibility());
    Widget->SetVisibility(ESlateVisibility::Collapsed);
}

void UHouseInteractionSubsystem::ShowOpeningShot(UUserWidget& Menu)
{
    const auto* Start=FindFProperty<FBoolProperty>(Menu.GetClass(),TEXT("bStartMenu"));
    auto* PC=Menu.GetOwningPlayer();
    if(!Start || !Start->GetPropertyValue_InContainer(&Menu) || !PC || OpeningCamera.IsValid())return;

    // Match the approved desk framing without moving the pawn or changing its aim.
    const FVector Target(850,-12,-2505);
    const FRotator Aim(-25,160,0);
    FActorSpawnParameters Params;
    Params.ObjectFlags|=RF_Transient;
    auto* Camera=GetWorld()->SpawnActor<ACameraActor>(Target-Aim.Vector()*117.9586,Aim,Params);
    if(!Camera)return;
    Camera->GetCameraComponent()->SetFieldOfView(52);
    Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
    OpeningMenu=&Menu;
    OpeningCamera=Camera;
    DeskStartTime=0;
    LastDeskTick=FPlatformTime::Seconds();
    bDeskFading=true;
    DeskZoom=0;
    bInspectPaper=false;
    PaperRow=0;
    for(TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("CellWritingRoom")))continue;
        if(auto* Mesh=It->FindComponentByClass<UStaticMeshComponent>())
        {
            if(!Mesh->GetStaticMesh())continue;
            const auto Name=Mesh->GetStaticMesh()->GetFName();
            if(Name==TEXT("SM_CellHDWriter"))
            {
                DeskWriter=*It;
                DeskPaper=Mesh->CreateDynamicMaterialInstance(0);
            }
            if(Name==TEXT("SM_CellHDLantern"))DeskLantern=*It;
            if(Name==TEXT("SM_CellHDChimney"))
            {
                DeskGlass=*It;
                DeskFlame=Mesh->CreateDynamicMaterialInstance(0);
                // The glowing glass sits in the open center of the metal frame.
                Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
                Mesh->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
                Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            }
        }
        if(auto* Light=It->FindComponentByClass<UPointLightComponent>())
        {
            DeskLight=Light;
            DeskIntensity=Light->Intensity;
            Light->SetIntensity(0.f);
        }
    }
    if(auto* Glass=DeskFlame.Get())Glass->SetScalarParameterValue(TEXT("Flame"),0.f);
    if(PC->PlayerCameraManager)PC->PlayerCameraManager->SetManualCameraFade(1.f,FLinearColor::Black,false);
    DeskInput=MakeShared<FWritingDeskInput>(this);
    FSlateApplication::Get().RegisterInputPreProcessor(DeskInput,0);
    PC->SetViewTarget(Camera);
    if(PC->PlayerCameraManager)PC->PlayerCameraManager->UpdateCamera(0.f);

    // Keep the existing focused key handler, with no visual or clickable menu controls.
    if(auto* Root=Cast<UPanelWidget>(Menu.GetRootWidget()))
        for(auto* Child:Root->GetAllChildren())Child->SetVisibility(ESlateVisibility::Collapsed);
    Menu.SetVisibility(ESlateVisibility::Visible);
    Menu.SetCursor(EMouseCursor::Default);
    if(auto* HUD=PC->GetHUD())
    {
        OpeningHUDVisible=HUD->bShowHUD;
        HUD->bShowHUD=false;
    }
    TArray<UUserWidget*> Overlays;
    UWidgetBlueprintLibrary::GetAllWidgetsOfClass(&Menu,Overlays,UUserWidget::StaticClass(),true);
    for(auto* Widget:Overlays)HideOpeningOverlay(Widget);
}

void UHouseInteractionSubsystem::CloseOpeningShot()
{
    ReleaseDeskInput();
    if(auto* Page=DeskPaper.Get())Page->SetScalarParameterValue(TEXT("Selection"),0);
    if(auto* Light=DeskLight.Get())Light->SetIntensity(DeskIntensity);
    DeskLight.Reset();
    if(auto* Glass=DeskFlame.Get())Glass->SetScalarParameterValue(TEXT("Flame"),5.5f);
    auto* Camera=OpeningCamera.Get();
    auto* PC=GetWorld()->GetFirstPlayerController();
    if(bDeskFading && PC && PC->PlayerCameraManager)PC->PlayerCameraManager->StopCameraFade();
    bDeskFading=false;
    if(OpeningHUDVisible.IsSet() && PC && PC->GetHUD())PC->GetHUD()->bShowHUD=OpeningHUDVisible.GetValue();
    OpeningHUDVisible.Reset();
    if(OpeningCamera.IsValid() && Highlighted.IsValid())SetFocus(nullptr);
    if(auto* Glass=DeskGlass.Get())
        if(auto* Mesh=Glass->FindComponentByClass<UStaticMeshComponent>())
            Mesh->SetCollisionProfileName(TEXT("NoCollision"));
    DeskGlass.Reset();
    DeskLantern.Reset();
    DeskWriter.Reset();
    if(Camera && PC && PC->GetViewTarget()==Camera)
    {
        PC->SetViewTarget(PC->GetPawn());
        if(PC->PlayerCameraManager)PC->PlayerCameraManager->UpdateCamera(0.f);
    }
    for(const auto& Entry:OpeningOverlays)
        if(auto* Widget=Entry.Key.Get())Widget->SetVisibility(Entry.Value);
    OpeningOverlays.Reset();
    if(Camera)Camera->Destroy();
    OpeningCamera.Reset();
    OpeningMenu.Reset();
}

