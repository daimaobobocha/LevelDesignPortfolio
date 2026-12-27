#include "StudyMagazine.h"
#include "Components/BoxComponent.h"
#include "Components/TextRenderComponent.h"
#include "Materials/MaterialInterface.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

AStudyMagazine::AStudyMagazine()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bTickEvenWhenPaused = true;
    PrimaryActorTick.TickGroup = TG_PostUpdateWork;
    InputPriority = 500;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Base")));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
    auto* Pages = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Paper"));
    Pages->SetupAttachment(RootComponent);
    Pages->SetStaticMesh(Cube.Object);
    Pages->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Pages->SetRelativeScale3D(FVector(.258,.388,.006));
    Pages->SetRelativeLocation(FVector(0,0,.3));
    Cover = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Cover"));
    Cover->SetupAttachment(RootComponent);
    Cover->SetStaticMesh(Plane.Object);
    Cover->SetRelativeScale3D(FVector(.26,.39,1));
    Cover->SetRelativeLocation(FVector(0,0,.63));
    Cover->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Target = CreateDefaultSubobject<UBoxComponent>(TEXT("ReadingTarget"));
    Target->SetupAttachment(RootComponent);
    Target->InitBoxExtent(FVector(13,19.5,.35));
    Target->SetRelativeLocation(FVector(0,0,.35));
    Target->SetGenerateOverlapEvents(false);
    Target->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Target->SetCollisionResponseToAllChannels(ECR_Ignore);
    Target->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);

    static ConstructorHelpers::FObjectFinder<UMaterialInterface> PromptMaterial(
        TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText"));
    ReadPrompt = CreateDefaultSubobject<UTextRenderComponent>(TEXT("ReadPrompt"));
    ReadPrompt->SetupAttachment(RootComponent);
    ReadPrompt->SetRelativeLocation(FVector(-9,-14,14));
    ReadPrompt->SetText(FText::FromString(TEXT("press E")));
    ReadPrompt->SetWorldSize(4.f);
    ReadPrompt->SetHorizontalAlignment(EHTA_Center);
    ReadPrompt->SetVerticalAlignment(EVRTA_TextCenter);
    ReadPrompt->SetTextMaterial(PromptMaterial.Object);
    ReadPrompt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    ReadPrompt->SetVisibility(false);
}

void AStudyMagazine::BeginPlay()
{
    Super::BeginPlay();
    ReaderInput = NewObject<UInputComponent>(this);
    ReaderInput->RegisterComponent();
    ReaderInput->Priority = 10000;
    ReaderInput->bBlockInput = true;
    for (FKey Key : {EKeys::E, EKeys::Escape})
        ReaderInput->BindKey(Key,IE_Pressed,this,&AStudyMagazine::Close).bExecuteWhenPaused = true;
}

bool AStudyMagazine::CanRead(APlayerController* PC) const
{
    if (!PC || !RulesPage || !GetWorld()->GetGameViewport() || PC->IsPaused() ||
        !PC->GetPawn() || PC->GetViewTarget()!=PC->GetPawn()) return false;
    FVector Eye;
    FRotator View;
    PC->GetPlayerViewPoint(Eye,View);
    FHitResult Hit;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(StudyMagazine),false,PC->GetPawn());
    return GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+View.Vector()*200,ECC_Visibility,Query)
        && Hit.GetComponent()==Target && Hit.ImpactNormal.Z>.9;
}

void AStudyMagazine::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (bReading) return;
    auto* PC = GetWorld()->GetFirstPlayerController();
    SetFocus(CanRead(PC));
    if (bFocused)
    {
        FVector Eye;
        FRotator View;
        PC->GetPlayerViewPoint(Eye,View);
        ReadPrompt->SetWorldRotation((Eye-ReadPrompt->GetComponentLocation()).Rotation());
    }
}

void AStudyMagazine::RemoveOverlay()
{
    if (Overlay && GetWorld()->GetGameViewport())
        GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Overlay.ToSharedRef());
    Overlay.Reset();
    PageBrush.Reset();
}

void AStudyMagazine::SetFocus(bool bShow)
{
    if (bShow==bFocused) return;
    bFocused=bShow;
    ReadPrompt->SetVisibility(bShow);
    auto* PC=GetWorld()->GetFirstPlayerController();
    if (!bShow)
    {
        DisableInput(PC);
        return;
    }
    const bool bFirst=!InputComponent;
    EnableInput(PC);
    if (bFirst) InputComponent->BindKey(EKeys::E,IE_Pressed,this,&AStudyMagazine::Read);
}

void AStudyMagazine::Read()
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    if (!bFocused || !CanRead(PC) || !UGameplayStatics::SetGamePaused(this,true)) return;
    SetFocus(false);
    bReading=true;
    PC->PushInputComponent(ReaderInput);
    PageBrush=MakeShared<FSlateBrush>();
    PageBrush->SetResourceObject(RulesPage);
    PageBrush->ImageSize=FVector2D(1024,1536);
    PageBrush->DrawAs=ESlateBrushDrawType::Image;
    Overlay=SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
        +SOverlay::Slot()
        [SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(FLinearColor(.006,.005,.004,.97)).Padding(FMargin(6,6,6,36))
            [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
                [SNew(SImage).Image(PageBrush.Get())]]]
        +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0,0,0,7)
        [SNew(STextBlock).Text(FText::FromString(TEXT("E  /  Esc    Close")))
            .Font(FCoreStyle::GetDefaultFontStyle("Bold",13)).ColorAndOpacity(FLinearColor::White)];
    GetWorld()->GetGameViewport()->AddViewportWidgetContent(Overlay.ToSharedRef(),1000);
}

void AStudyMagazine::Close()
{
    if (!bReading) return;
    bReading=false;
    if (auto* PC=GetWorld()->GetFirstPlayerController()) PC->PopInputComponent(ReaderInput);
    RemoveOverlay();
    UGameplayStatics::SetGamePaused(this,false);
}

void AStudyMagazine::EndPlay(const EEndPlayReason::Type Reason)
{
    Close();
    RemoveOverlay();
    Super::EndPlay(Reason);
}
