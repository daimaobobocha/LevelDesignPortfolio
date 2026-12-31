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
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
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
        if(It->GetClass()->GetFName()==TEXT("BP_FenceCover_C"))FenceCover=*It;
        // The downstairs patrol can despawn before the player reaches the stairs.
        if(It->ActorHasTag(TEXT("LivingRoomPatrol")))BalconyEnemyClass=It->GetClass();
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
    SetViewportHint(Hint,bShow,TEXT("里面太黑了"));
}

void UHouseInteractionSubsystem::SetViewportHint(TSharedPtr<SWidget>& Widget,bool bShow,const TCHAR* Text)
{
    if(Widget.IsValid()==bShow)return;
    auto* Viewport=GetWorld()->GetGameViewport();
    if(!bShow)
    {
        if(Viewport)Viewport->RemoveViewportWidgetContent(Widget.ToSharedRef());
        Widget.Reset();
        return;
    }
    if(!Viewport)return;
    static const auto Typeface=MakeShared<FCompositeFont>(FName(TEXT("Regular")),
        FPaths::EngineContentDir()/TEXT("Slate/Fonts/DroidSansFallback.ttf"),EFontHinting::Default,EFontLoadingPolicy::LazyLoad);
    const FSlateFontInfo Font(Typeface,28);
    Widget=SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
        +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0,174,0,0)
        [SNew(STextBlock).Text(FText::FromString(Text)).Font(Font).ColorAndOpacity(FLinearColor::White)
            .ShadowOffset(FVector2D(2,2)).ShadowColorAndOpacity(FLinearColor::Black)];
    Viewport->AddViewportWidgetContent(Widget.ToSharedRef(),70);
}

void UHouseInteractionSubsystem::ArmCrouchTrigger(AActor& Cover,APawn& Player)
{
    FenceCover.Reset();
    auto* Box=NewObject<UBoxComponent>(Effects->GetOwner(),TEXT("CrouchTrigger"));
    Box->SetupAttachment(Effects.Get());
    // Cover the opening and the last metre of the approach, clear of the E interaction at 1.5 m.
    Box->SetWorldLocationAndRotation(Cover.GetActorLocation()+Cover.GetActorForwardVector()*35,Cover.GetActorRotation());
    Box->InitBoxExtent(FVector(60,66,95));
    Box->SetCanEverAffectNavigation(false);
    Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Box->SetCollisionResponseToAllChannels(ECR_Ignore);
    Box->SetCollisionResponseToChannel(ECC_Pawn,ECR_Overlap);
    Box->SetGenerateOverlapEvents(true);
    Box->RegisterComponent();
    if(Box->IsOverlappingActor(&Player))ShowCrouchHint(*Box);
    else Box->OnComponentBeginOverlap.AddDynamic(this,&UHouseInteractionSubsystem::OnCrouchEntry);
}

void UHouseInteractionSubsystem::OnCrouchEntry(UPrimitiveComponent* Trigger,AActor* Other,UPrimitiveComponent*,
                                               int32,bool,const FHitResult&)
{
    if(Other && Other==UGameplayStatics::GetPlayerPawn(this,0))ShowCrouchHint(*Trigger);
}

void UHouseInteractionSubsystem::ShowCrouchHint(UPrimitiveComponent& Trigger)
{
    Trigger.DestroyComponent();
    CrouchHintEnd=GetWorld()->GetTimeSeconds()+3.;
    SetViewportHint(CrouchHint,true,TEXT("Press C to crouch"));
}

void UHouseInteractionSubsystem::TryBalconyAmbush(APawn& Player)
{
    // The two maps share the upstairs doorway centred at (-56,1481,610).
    static const FBox Approach(FVector(-160,1250,530),FVector(0,1480,690));
    if(!Approach.IsInsideOrOn(Player.GetActorLocation()))return;
    const auto* Light=Player.FindComponentByClass<UDarkAreaFlashlightComponent>();
    if(!Light || !Light->HasCollectedFlashlight())return;

    // Spawn inside the door's enemy overlap volume so it immediately opens for the chase.
    const FVector Balcony(-56,1548,600);
    const FTransform Spawn((Player.GetActorLocation()-Balcony).GetSafeNormal2D().Rotation(),Balcony);
    auto* Enemy=GetWorld()->SpawnActorDeferred<APawn>(BalconyEnemyClass,Spawn,nullptr,nullptr,
        ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding);
    if(!Enemy)return;
    BalconyEnemyClass=nullptr; // Consume once per level, even if the chase ends.
    Enemy->Tags.Add(TEXT("BalconyAmbush"));
    UKismetSystemLibrary::SetBoolPropertyByName(Enemy,TEXT("bSpawnWarningEnabled"),false);
    UKismetSystemLibrary::SetBoolPropertyByName(Enemy,TEXT("bDisappearWhenChaseLost"),true);
    Enemy->AutoPossessAI=EAutoPossessAI::PlacedInWorldOrSpawned;
    Enemy->FinishSpawning(Spawn);
    BalconyEnemy=Enemy;
    // Enter BP_Enemy_v2's normal chase state, also used by the RUN and audio managers.
    UKismetSystemLibrary::SetBytePropertyByName(Enemy,TEXT("EnemyState"),2);
    UKismetSystemLibrary::SetBoolPropertyByName(Enemy,TEXT("CanDetectPlayer"),true);
    if(auto* Seen=FindFProperty<FNumericProperty>(Enemy->GetClass(),TEXT("LastSeenTime")))
        Seen->SetFloatingPointPropertyValue(Seen->ContainerPtrToValuePtr<void>(Enemy),GetWorld()->GetTimeSeconds());
}

void UHouseInteractionSubsystem::FollowHallway(const APawn& Player)
{
    // The graybox balcony can lack a path across the sill. Walk the straight,
    // visible stretch with normal pawn collision until path following takes over.
    APawn* Enemy=BalconyEnemy.Get();
    const FVector From=Enemy->GetActorLocation();
    const FVector To=Player.GetActorLocation();
    static const FBox Hall(FVector(-160,-180,530),FVector(15,1600,690));
    if(!Hall.IsInsideOrOn(From) || !Hall.IsInsideOrOn(To) || To.Y>=From.Y-75)return;
    const auto* Movement=Cast<UCharacterMovementComponent>(Enemy->GetMovementComponent());
    if(!Movement || !Movement->GetLastUpdateRequestedVelocity().IsNearlyZero())return;
    FCollisionQueryParams Query;
    Query.AddIgnoredActor(Enemy);
    Query.AddIgnoredActor(&Player);
    if(!GetWorld()->LineTraceTestByChannel(From,To,ECC_Visibility,Query))
        Enemy->AddMovementInput((To-From).GetSafeNormal2D());
}

void UHouseInteractionSubsystem::Tick(float)
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    APawn* Player=PC?PC->GetPawn():nullptr;
    // BP_FenceCover releases its collision only after the sheet finishes moving.
    if(Player && FenceCover.IsValid() && !FenceCover->GetActorEnableCollision())
        ArmCrouchTrigger(*FenceCover.Get(),*Player);
    if(CrouchHint && GetWorld()->GetTimeSeconds()>=CrouchHintEnd)
        SetViewportHint(CrouchHint,false,nullptr);
    if(SpawnBarrier.IsValid() && Player && Player->GetActorLocation().X<PastRoadblockX)
    {
        SpawnBarrier->DestroyComponent();
        SpawnBarrier.Reset();
    }
    const bool bPlaying=Player && !PC->IsPaused() && PC->GetViewTarget()==Player;
    if(bPlaying && BalconyEnemyClass)TryBalconyAmbush(*Player);
    if(bPlaying && BalconyEnemy.IsValid())FollowHallway(*Player);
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
    SetViewportHint(CrouchHint,false,nullptr);
    SetHint(false);
    Super::Deinitialize();
}
