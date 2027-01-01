#include "HouseInteractionSubsystem.h"
#include "CheckpointSession.h"
#include "StudyScreenState.h"
#include "Blueprint/GameViewportSubsystem.h"
#include "Blueprint/UserWidget.h"
#include "Engine/GameInstance.h"
#include "Flashlight/DarkAreaFlashlightComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/StaticMesh.h"
#include "Components/TextRenderComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Fonts/CompositeFont.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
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
    constexpr double KitchenSightSeconds=5.;

    bool CanSeePursuer(APlayerController& PC,const APawn& Player,const APawn& Enemy)
    {
        if(Enemy.IsHidden())return false;
        FVector Eye;
        FRotator View;
        PC.GetPlayerViewPoint(Eye,View);
        int32 Width,Height;
        PC.GetViewportSize(Width,Height);
        const auto* Capsule=Cast<UCapsuleComponent>(Enemy.GetRootComponent());
        const double HalfHeight=Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 90.;
        FCollisionQueryParams Query(SCENE_QUERY_STAT(KitchenSight),true,&Player);
        Query.AddIgnoredActor(&Enemy);
        // A railing can hide the torso without hiding the head. Test the actual
        // player view and occlusion, not the enemy's AI perception or facing.
        for(double Offset : {0.2,0.76,-0.55})
        {
            const FVector Point=Enemy.GetActorLocation()+FVector(0,0,HalfHeight*Offset);
            if(FVector::DotProduct(View.Vector(),Point-Eye)<=0.)continue;
            FVector2D Pixel;
            if(!PC.ProjectWorldLocationToScreen(Point,Pixel) ||
               Pixel.X<0 || Pixel.Y<0 || Pixel.X>=Width || Pixel.Y>=Height)continue;
            if(!Player.GetWorld()->LineTraceTestByChannel(Eye,Point,ECC_Visibility,Query))return true;
        }
        return false;
    }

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
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Crosses(TEXT("/Game/Props/Yard/M_SpawnBoundary.M_SpawnBoundary"));
    BoundaryPlane=Plane.Object;
    BoundaryMaterial=Crosses.Object;
}

void UHouseInteractionSubsystem::CreateSpawnBarrier(const FVector& Start)
{
    DriveStartX=Start.X;
    // The two cars have different starts. Give both players about 3 m of
    // travel before the capsule reaches the near face of the road blocker.
    SpawnBarrier=AddPawnBarrier(Effects.Get(),TEXT("SpawnBarrier"),
        FVector(Start.X+345,-700,Start.Z),FVector(10,510,300));
    if(!BoundaryPlane || !BoundaryMaterial)return;
    auto* Signs=NewObject<UStaticMeshComponent>(Effects->GetOwner(),TEXT("BoundaryCrosses"));
    Signs->SetupAttachment(SpawnBarrier.Get());
    Signs->SetStaticMesh(BoundaryPlane);
    Signs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Signs->SetGenerateOverlapEvents(false);
    Signs->SetCanEverAffectNavigation(false);
    Signs->SetCastShadow(false);
    Signs->SetVisibility(false);
    // A single 15-cell strip across the drive. Offset the marks beyond the
    // collision face so several remain in view even when pushing against it.
    Signs->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXY(FVector::YAxisVector,FVector::ZAxisVector).ToQuat(),
        FVector(35,0,52),FVector(3.9,.26,1)));
    BoundaryFade=Signs->CreateDynamicMaterialInstance(0,BoundaryMaterial);
    Signs->RegisterComponent();
    BoundarySigns=Signs;
}

void UHouseInteractionSubsystem::UpdateSpawnBarrier(const APawn& Player)
{
    if(!SpawnBarrier.IsValid())return;
    if(Player.GetActorLocation().X<PastRoadblockX)
    {
        RemoveSpawnBarrier();
        return;
    }
    auto* Signs=BoundarySigns.Get();
    auto* Fade=BoundaryFade.Get();
    if(!Signs || !Fade)return;

    const auto* Box=SpawnBarrier.Get();
    const FVector Delta=Box->GetComponentLocation()-Player.GetActorLocation();
    const FVector Extent=Box->GetScaledBoxExtent();
    const auto* Capsule=Cast<UCapsuleComponent>(Player.GetRootComponent());
    if(!Capsule)return;
    const double Gap=Delta.X-Extent.X-Capsule->GetScaledCapsuleRadius();
    const bool bTouching=Gap>=-1 && Gap<=1.5 && FMath::Abs(Delta.Y)<Extent.Y && FMath::Abs(Delta.Z)<Extent.Z;
    const double Now=GetWorld()->GetTimeSeconds();
    // Input is still present when collision has reduced velocity to zero.
    // Use world direction so walking backward and turning around both work.
    if(bTouching && Player.GetLastMovementInputVector().X>.05)
    {
        if(PushStart<0)PushStart=Now;
        if(Now-PushStart>=.08)
        {
            LeftBoundary=-1.;
            if(!Signs->IsVisible())Signs->SetVisibility(true);
            Fade->SetScalarParameterValue(TEXT("Visibility"),1.f);
            const double Height=Player.GetActorLocation().Z+Capsule->GetScaledCapsuleHalfHeight()-46.;
            FVector Position=Signs->GetComponentLocation();
            if(!FMath::IsNearlyEqual(Position.Z,Height,.5))
            {
                Position.Z=Height;
                Signs->SetWorldLocation(Position);
            }
        }
    }
    else PushStart=-1.;
    if(!Signs->IsVisible())return;
    if(LeftBoundary<0)
    {
        if(bTouching)return;
        LeftBoundary=Now;
    }
    constexpr double HoldSeconds=3., FadeSeconds=2.;
    const double Elapsed=Now-LeftBoundary-HoldSeconds;
    if(Elapsed<=0)return;
    Fade->SetScalarParameterValue(TEXT("Visibility"),FMath::Max(0.,1.-Elapsed/FadeSeconds));
    if(Elapsed>=FadeSeconds)Signs->SetVisibility(false);
}

void UHouseInteractionSubsystem::RemoveSpawnBarrier()
{
    if(BoundarySigns.IsValid())BoundarySigns->DestroyComponent();
    BoundarySigns.Reset();
    BoundaryFade.Reset();
    if(SpawnBarrier.IsValid())SpawnBarrier->DestroyComponent();
    SpawnBarrier.Reset();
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
        if(It->GetClass()->GetFName()==TEXT("BP_StudyComputer_C"))StudyComputer=*It;
        if(It->GetClass()->GetFName()==TEXT("BP_CheckpointTrigger_C"))
            It->OnDestroyed.AddDynamic(this,&UHouseInteractionSubsystem::OnCheckpointConsumed);
        if(It->GetClass()->GetFName()==TEXT("BP_FenceCover_C"))FenceCover=*It;
        // The downstairs patrol can despawn before the player reaches the stairs.
        if(It->ActorHasTag(TEXT("LivingRoomPatrol")))
        {
            BalconyEnemyClass=It->GetClass();
            KitchenPatrol=Cast<APawn>(*It);
        }
        TInlineComponentArray<UTextRenderComponent*> Labels(*It);
        for(auto* Label:Labels)
            if(AimPrompts.Contains(Label->GetFName()))Prompts.Add(Label);
        if(It->GetClass()->GetFName()==TEXT("BP_Door_C") && It->GetActorLocation().Equals(FVector(360,-60,500),1))
        {
            TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
            for(auto* Part:Parts)if(Part->GetFName()==TEXT("Cube"))Entrance=Part;
        }
    }
    Checkpoint=Start;
    if(auto* Viewport=UGameViewportSubsystem::Get(&World))
    {
        Viewport->OnWidgetAdded.AddUObject(this,&UHouseInteractionSubsystem::OnScreenAdded);
        Viewport->OnWidgetRemoved.AddUObject(this,&UHouseInteractionSubsystem::OnScreenRemoved);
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
    if(Start && Start->GetActorLocation().X>PastRoadblockX)
        CreateSpawnBarrier(Start->GetActorLocation());
    if(!Entrance)
    {
        UE_LOG(LogTemp,Error,TEXT("Missing upstairs corridor door in %s"),*Level);
        return;
    }
    // Keep the blocker fixed in the opening when the leaf swings out.
    Barrier=AddPawnBarrier(Post,TEXT("FlashlightBarrier"),Entrance->GetComponentLocation(),FVector(6,73,115));
}

void UHouseInteractionSubsystem::OnScreenRemoved(UWidget* Widget)
{
    AActor* Computer=StudyComputer.Get();
    if(Computer && Widget && Widget==FStudyScreenState::InteractiveWidget(*Computer))
        FStudyScreenState(*CastChecked<UUserWidget>(Widget)).DrawMonitor(*Computer);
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
    // Trigger just after the upstairs turn. Keep the whole trigger at least
    // 12 m from the balcony so entering near the door cannot spawn a point-blank attack.
    static const FBox Approach(FVector(-160,120,530),FVector(0,320,690));
    if(!Approach.IsInsideOrOn(Player.GetActorLocation()))return;
    const auto* Light=Player.FindComponentByClass<UDarkAreaFlashlightComponent>();
    if(!Light || !Light->HasCollectedFlashlight())return;

    // Spawn inside the door's enemy overlap volume so it immediately opens for the chase.
    const FVector Balcony(-56,1548,600);
    bHallEncountered=StartChaseAt(Balcony,(Player.GetActorLocation()-Balcony).GetSafeNormal2D());
    // Retire any remaining first patrol so it cannot wake up after the hall encounter.
    if(bHallEncountered && KitchenPatrol.IsValid())KitchenPatrol->Destroy();
}

bool UHouseInteractionSubsystem::StartChaseAt(const FVector& Location,const FVector& Direction)
{
    const FTransform Spawn(Direction.Rotation(),Location);
    APawn* Enemy=BalconyEnemy.Get();
    if(bHallEncountered)
    {
        // Escape doors may only reposition the existing pursuer. Once lost,
        // an unused intercept must never start a third encounter.
        if(!Enemy)return false;
        if(!Enemy->TeleportTo(Location,Spawn.Rotator()))return false;
        if(auto* Controller=Enemy->GetController())Controller->StopMovement();
        if(auto* Movement=Enemy->GetMovementComponent())Movement->StopMovementImmediately();
    }
    else
    {
        Enemy=GetWorld()->SpawnActorDeferred<APawn>(BalconyEnemyClass,Spawn,nullptr,nullptr,
            ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding);
        if(!Enemy)return false;
        Enemy->Tags.Add(TEXT("BalconyAmbush"));
        UKismetSystemLibrary::SetBoolPropertyByName(Enemy,TEXT("bSpawnWarningEnabled"),false);
        UKismetSystemLibrary::SetBoolPropertyByName(Enemy,TEXT("bDisappearWhenChaseLost"),true);
        Enemy->AutoPossessAI=EAutoPossessAI::PlacedInWorldOrSpawned;
        Enemy->FinishSpawning(Spawn);
        BalconyEnemy=Enemy;
    }
    // Enter BP_Enemy_v2's normal chase state, also used by the RUN and audio managers.
    UKismetSystemLibrary::SetBytePropertyByName(Enemy,TEXT("EnemyState"),2);
    UKismetSystemLibrary::SetBoolPropertyByName(Enemy,TEXT("CanDetectPlayer"),true);
    if(auto* Seen=FindFProperty<FNumericProperty>(Enemy->GetClass(),TEXT("LastSeenTime")))
        Seen->SetFloatingPointPropertyValue(Seen->ContainerPtrToValuePtr<void>(Enemy),GetWorld()->GetTimeSeconds());
    return true;
}

void UHouseInteractionSubsystem::CheckEscapeRoutes(APawn& Player,APlayerController& PC)
{
    if(bUpstairsIntercepted && bKitchenIntercepted)return;
    FVector Feet=Player.GetActorLocation();
    if(auto* Capsule=Cast<UCapsuleComponent>(Player.GetRootComponent()))
        Feet.Z-=Capsule->GetScaledCapsuleHalfHeight();
    // The stair run and the gallery above the TV are alternate exits from the same hall.
    const bool Stairs=!bUpstairsIntercepted && FBox(FVector(815,-300,280),FVector(1010,0,435)).IsInsideOrOn(Feet);
    const bool Gallery=!bUpstairsIntercepted && FBox(FVector(1020,600,480),FVector(1280,865,530)).IsInsideOrOn(Feet);
    const bool Kitchen=!bKitchenIntercepted && FBox(FVector(40,700,175),FVector(600,1460,235)).IsInsideOrOn(Feet);
    if(!bKitchenIntercepted)
    {
        const double Now=GetWorld()->GetTimeSeconds();
        if(!Kitchen && CanSeePursuer(PC,Player,*BalconyEnemy.Get()))
            KitchenSightDeadline=Now+KitchenSightSeconds;
        if(Kitchen && Now<=KitchenSightDeadline)
        {
            // Consume the one-shot on entry. Do not redirect the chase five
            // seconds later while the player is still inside the kitchen.
            bKitchenIntercepted=true;
            UE_LOG(LogTemp,Display,TEXT("Kitchen intercept skipped: pursuer seen %.2fs ago"),
                   Now+KitchenSightSeconds-KitchenSightDeadline);
            return;
        }
    }
    if(!Stairs && !Gallery && !Kitchen)return;
    // Select the opposite kitchen entrance using the threshold just crossed.
    const bool FromHall=Kitchen && Feet.Y<870 && Feet.X<315;
    const FVector Center=Stairs ? FVector(360,-130,610) : Gallery ? FVector(353,452,610)
        : FromHall ? FVector(620,1250,310) : FVector(151,685,310);
    const FVector Forward=!Kitchen ? FVector::ForwardVector : FromHall ? -FVector::ForwardVector : FVector::RightVector;
    const bool OneWay=Gallery || (Kitchen && !FromHall);
    const FName Class=OneWay ? TEXT("BP_Door_OneSide_C") : TEXT("BP_Door_C");
    for(TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if(It->GetClass()->GetFName()!=Class)continue;
        TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
        for(auto* Part:Parts)
        {
            if(Part->GetFName()!=TEXT("Cube") || !Part->GetComponentLocation().Equals(Center,2.))continue;
            // Leave standard doors to their native enemy overlap. One-way doors use the
            // same Blueprint open/close chain as the player, without simulating E.
            auto* Open=OneWay ? It->FindFunction(TEXT("EnemyPassageOpen")) : nullptr;
            if(OneWay && !Open)return;
            if(!StartChaseAt(Center-Forward*78-FVector(0,0,11),Forward))return;
            if(OneWay && Part->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
                It->ProcessEvent(Open,nullptr);
            PassageDoor=*It;
            PassageCenter=Center;
            PassageDirection=Forward;
            PassageDeadline=GetWorld()->GetTimeSeconds()+2.0;
            if(Kitchen)bKitchenIntercepted=true;
            else bUpstairsIntercepted=true;
            UE_LOG(LogTemp,Display,TEXT("Escape intercept %s at %s"),*It->GetName(),*Center.ToString());
            return;
        }
    }
}

void UHouseInteractionSubsystem::UpdatePassage(const APawn& Player)
{
    AActor* Door=PassageDoor.Get();
    if(!Door)return;
    if(APawn* Enemy=BalconyEnemy.Get())
    {
        const double Progress=FVector::DotProduct(Enemy->GetActorLocation()-PassageCenter,PassageDirection);
        // Clear the sill before pathfinding takes over, even when the closed leaf cuts the navmesh.
        if(Progress<105 && GetWorld()->GetTimeSeconds()<PassageDeadline)
        {
            Enemy->AddMovementInput(PassageDirection);
            return;
        }
        if(Door->IsOverlappingActor(Enemy))return;
    }
    if(Door->IsOverlappingActor(&Player))return;
    if(auto* Close=Door->FindFunction(TEXT("EnemyPassageClose")))Door->ProcessEvent(Close,nullptr);
    PassageDoor.Reset();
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

void UHouseInteractionSubsystem::OnCheckpointConsumed(AActor* Trigger)
{
    // BP_CheckpointTrigger destroys itself only when it has moved the anchor successfully.
    if(!bCheckpointReady || bAwaitingRetry || !Checkpoint.IsValid() || GetWorld()->bIsTearingDown)return;
    if(!Trigger->GetActorLocation().Equals(Checkpoint->GetActorLocation(),.1))return;
    GetWorld()->GetGameInstance()->GetSubsystem<UCheckpointSession>()->Capture(*this,Trigger);
}

void UHouseInteractionSubsystem::Tick(float)
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    APawn* Player=PC?PC->GetPawn():nullptr;
    if(Player && Checkpoint.IsValid())
    {
        if(!bCheckpointReady)
        {
            if(!GetWorld()->HasBegunPlay())return;
            GetWorld()->GetGameInstance()->GetSubsystem<UCheckpointSession>()->BeginHouse(*this,*Player);
            bCheckpointReady=true;
        }
        // The existing death screen pauses the world. R, Enter and the button all
        // unpause through RespawnAtCheckpoint. Rebuild the world on that transition.
        if(PC->IsPaused())
        {
            if(auto* Dead=FindFProperty<FBoolProperty>(Checkpoint->GetClass(),TEXT("bIsDead")))
                bAwaitingRetry=Dead->GetPropertyValue_InContainer(Checkpoint.Get());
        }
        else if(bAwaitingRetry)
        {
            GetWorld()->GetGameInstance()->GetSubsystem<UCheckpointSession>()->Retry(*GetWorld());
            return;
        }
    }
    if(Player)
    {
        DiscoverGrounds(*Player);
        if(auto* Map=PendingMap.Get())
        {
            UpdateGroundMap(*Map,*Player);
            PendingMap.Reset();
        }
    }
    // BP_FenceCover releases its collision only after the sheet finishes moving.
    if(Player && FenceCover.IsValid() && !FenceCover->GetActorEnableCollision())
        ArmCrouchTrigger(*FenceCover.Get(),*Player);
    if(CrouchHint && GetWorld()->GetTimeSeconds()>=CrouchHintEnd)
        SetViewportHint(CrouchHint,false,nullptr);
    const bool bPlaying=Player && !PC->IsPaused() && PC->GetViewTarget()==Player;
    if(bPlaying)UpdateSpawnBarrier(*Player);
    if(bPlaying && BalconyEnemyClass)
    {
        if(!bHallEncountered)TryBalconyAmbush(*Player);
        else
        {
            UpdatePassage(*Player);
            if(BalconyEnemy.IsValid())CheckEscapeRoutes(*Player,*PC);
        }
    }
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
    if(auto* Viewport=UGameViewportSubsystem::Get())
    {
        Viewport->OnWidgetAdded.RemoveAll(this);
        Viewport->OnWidgetRemoved.RemoveAll(this);
    }
    SetViewportHint(CrouchHint,false,nullptr);
    SetHint(false);
    Super::Deinitialize();
}
