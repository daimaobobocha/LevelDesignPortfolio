#include "HouseInteractionSubsystem.h"
#include "Flashlight/DarkAreaFlashlightComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Fonts/CompositeFont.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    // Both driveways run toward -X. Allow the return trip once the player
    // clears the timber barricade at X=6260 (Tools/Yard/road_layout.py).
    constexpr double PastRoadblockX=6110.;

    UBoxComponent* AddPawnBarrier(USceneComponent* Parent,FName Name,const FVector& Center,
                                  const FVector& Extent,const FRotator& Rotation=FRotator::ZeroRotator)
    {
        auto* Box=NewObject<UBoxComponent>(Parent->GetOwner(),Name);
        Box->SetupAttachment(Parent);
        Box->SetWorldLocationAndRotation(Center,Rotation);
        Box->InitBoxExtent(Extent);
        Box->SetCanEverAffectNavigation(false);
        Box->SetGenerateOverlapEvents(false);
        Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Box->SetCollisionResponseToAllChannels(ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        Box->RegisterComponent();
        return Box;
    }
}

UHouseInteractionSubsystem::UHouseInteractionSubsystem()
{
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Material(TEXT("/Game/UI/Prompt/M_FocusOutline.M_FocusOutline"));
    Outline=Material.Object;
}

void UHouseInteractionSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    const FString Level=UGameplayStatics::GetCurrentLevelName(&World);
    if(Level!=TEXT("LVL_LevelBuild") && Level!=TEXT("LVL_LevelBuild_Graybox"))return;

    // Follow the existing distance, line-of-sight and inventory checks, including both panel stages.
    static const TSet<FName> AimPrompts={TEXT("KeyPromptText"),TEXT("InteractionText"),TEXT("FusePrompt"),
        TEXT("ScreenPrompt"),TEXT("ReadPrompt")};
    UStaticMeshComponent* Entrance=nullptr;
    AActor* Start=nullptr;
    for(TActorIterator<AActor> It(&World);It;++It)
    {
        if(It->GetClass()->GetFName()==TEXT("BP_CheckpointStart_C"))Start=*It;
        TInlineComponentArray<UTextRenderComponent*> Labels(*It);
        for(auto* Label:Labels)
            if(AimPrompts.Contains(Label->GetFName()))Prompts.Add(Label);
        if(It->GetClass()->GetFName()==TEXT("BP_Door_C") && It->GetActorLocation().Equals(FVector(360,-60,500),1))
        {
            TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
            for(auto* Part:Parts)if(Part->GetFName()==TEXT("Cube"))Entrance=Part;
        }
    }
    FActorSpawnParameters Params;
    Params.ObjectFlags|=RF_Transient;
    AActor* Host=World.SpawnActor<AActor>(Params);
    Host->Tags.Add(TEXT("HouseInteractions"));
    auto* Post=NewObject<UPostProcessComponent>(Host,TEXT("FocusOutline"));
    Host->SetRootComponent(Post);
    Post->bUnbound=true;
    Post->bEnabled=false;
    if(Outline)Post->Settings.AddBlendable(Outline,1.f);
    Post->RegisterComponent();
    Effects=Post;
    // Anchor this to the placed checkpoint so turning around can't rotate the wall.
    if(Start && Start->GetActorLocation().X>PastRoadblockX)
    {
        const FVector Forward=Start->GetActorForwardVector().GetSafeNormal2D();
        SpawnBarrier=AddPawnBarrier(Post,TEXT("SpawnBarrier"),Start->GetActorLocation()-Forward*65.,
                                    FVector(10,400,250),Forward.Rotation());
    }
    if(!Entrance)
    {
        UE_LOG(LogTemp,Error,TEXT("Missing upstairs corridor door in %s"),*Level);
        return;
    }
    // Keep the blocker fixed in the opening when the leaf swings out.
    Barrier=AddPawnBarrier(Post,TEXT("FlashlightBarrier"),Entrance->GetComponentLocation(),FVector(6,73,115));
}

void UHouseInteractionSubsystem::SetFocus(AActor* Target)
{
    if(Highlighted.Get()==Target && Effects->bEnabled==(Target!=nullptr))return;
    auto Mark=[](AActor* Actor,bool bOn)
    {
        if(!Actor)return;
        const bool bComputer=Actor->GetClass()->GetFName()==TEXT("BP_StudyComputer_C");
        TInlineComponentArray<UStaticMeshComponent*> Parts(Actor);
        for(auto* Part:Parts)
        {
            if(Part->GetFName()==TEXT("PickupLightBeam") || (bComputer && Part->GetFName()!=TEXT("Monitor")))continue;
            Part->SetCustomDepthStencilValue(bOn?237:0);
            Part->SetRenderCustomDepth(bOn);
        }
    };
    Mark(Highlighted.Get(),false);
    Mark(Target,true);
    Highlighted=Target;
    Effects->bEnabled=Target!=nullptr;
}

void UHouseInteractionSubsystem::SetHint(bool bShow)
{
    if(Hint.IsValid()==bShow)return;
    auto* Viewport=GetWorld()->GetGameViewport();
    if(!bShow)
    {
        if(Viewport)Viewport->RemoveViewportWidgetContent(Hint.ToSharedRef());
        Hint.Reset();
        return;
    }
    if(!Viewport)return;
    static const auto Typeface=MakeShared<FCompositeFont>(FName(TEXT("Regular")),
        FPaths::EngineContentDir()/TEXT("Slate/Fonts/DroidSansFallback.ttf"),EFontHinting::Default,EFontLoadingPolicy::LazyLoad);
    const FSlateFontInfo Font(Typeface,28);
    Hint=SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
        +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0,174,0,0)
        [SNew(STextBlock).Text(FText::FromString(TEXT("里面太黑了"))).Font(Font).ColorAndOpacity(FLinearColor::White)
            .ShadowOffset(FVector2D(2,2)).ShadowColorAndOpacity(FLinearColor::Black)];
    Viewport->AddViewportWidgetContent(Hint.ToSharedRef(),70);
}

void UHouseInteractionSubsystem::Tick(float)
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    APawn* Player=PC?PC->GetPawn():nullptr;
    if(SpawnBarrier.IsValid() && Player && Player->GetActorLocation().X<PastRoadblockX)
    {
        SpawnBarrier->DestroyComponent();
        SpawnBarrier.Reset();
    }
    const bool bPlaying=Player && !PC->IsPaused() && PC->GetViewTarget()==Player;
    AActor* Target=nullptr;
    if(bPlaying)
        for(const auto& Label:Prompts)
            if(Label.IsValid() && Label->IsVisible() && !Label->bHiddenInGame && !Label->GetOwner()->IsHidden())
            {
                Target=Label->GetOwner();
                break;
            }
    SetFocus(Target);
    if(!Barrier.IsValid())return;
    auto* Light=Player?Player->FindComponentByClass<UDarkAreaFlashlightComponent>():nullptr;
    if(Light && Light->HasCollectedFlashlight())
    {
        Barrier->DestroyComponent();
        Barrier.Reset();
        SetHint(false);
        return;
    }
    const FVector Delta=Player?Barrier->GetComponentLocation()-Player->GetActorLocation():FVector::ZeroVector;
    SetHint(bPlaying && FMath::Abs(Delta.X)<165 && FMath::Abs(Delta.Y)<92 && FMath::Abs(Delta.Z)<105 &&
        (FMath::Abs(Delta.X)<60 || FVector::DotProduct(PC->GetControlRotation().Vector(),Delta.GetSafeNormal())>.45));
}

void UHouseInteractionSubsystem::Deinitialize()
{
    SetHint(false);
    Super::Deinitialize();
}
