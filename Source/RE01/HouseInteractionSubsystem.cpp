#include "HouseInteractionSubsystem.h"
#include "CheckpointSession.h"
#include "BatteryGraphics.h"
#include "ItemAim.h"
#include "Animation/BlendSpace.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "StudyScreenState.h"
#include "PasswordFeedback.h"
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
#include "Engine/StaticMeshActor.h"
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
    // Identify the original driveway start before a retry moves the checkpoint.
    constexpr double DrivewayStartMinX=6110.;
    constexpr double KitchenSightSeconds=7.5;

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
    static ConstructorHelpers::FObjectFinder<UBlendSpace> Walk(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run.BS_Idle_Walk_Run"));
    WalkBlend=Walk.Object;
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

void UHouseInteractionSubsystem::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    const FString Level=UGameplayStatics::GetCurrentLevelName(&World);
    if(Level!=TEXT("LVL_LevelBuild") && Level!=TEXT("LVL_LevelBuild_Graybox"))return;
    // Follow the existing distance, line-of-sight and inventory checks, including both panel stages.
    static const TSet<FName> AimPrompts={TEXT("KeyPromptText"),TEXT("InteractionText"),TEXT("FusePrompt"),
        TEXT("ScreenPrompt"),TEXT("ReadPrompt")};
    AActor* Start=nullptr;
    for(TActorIterator<AActor> It(&World);It;++It)
    {
        if(It->GetClass()->GetFName()==TEXT("BP_CheckpointStart_C"))Start=*It;
        if(auto* MeshActor=Cast<AStaticMeshActor>(*It))
        {
            const UStaticMesh* Mesh=MeshActor->GetStaticMeshComponent()->GetStaticMesh();
            if(Mesh && Mesh->GetFName()==TEXT("SM_Gate_Steel"))
            {
                DrivewayGate=MeshActor;
                auto* Text=NewObject<UTextRenderComponent>(MeshActor,TEXT("GatePrompt"));
                Text->SetupAttachment(MeshActor->GetRootComponent());
                Text->SetRelativeLocation(FVector(0,-10,129));
                Text->SetRelativeRotation(FRotator(0,-90,0));
                Text->SetText(FText::FromString(TEXT("Press E")));
                Text->SetWorldSize(7.f);
                Text->SetHorizontalAlignment(EHTA_Center);
                Text->SetVerticalAlignment(EVRTA_TextCenter);
                Text->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));
                Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Text->SetVisibility(false);
                Text->RegisterComponent();
                GatePrompt=Text;
            }
            if(MeshActor->ActorHasTag(TEXT("SaveTypewriter")))
            {
                Typewriter=MeshActor;
                auto* Text=NewObject<UTextRenderComponent>(MeshActor,TEXT("SavePrompt"));
                Text->SetupAttachment(MeshActor->GetRootComponent());
                Text->SetRelativeLocation(FVector(0,0,46));
                Text->SetText(FText::FromString(TEXT("Press E to save")));
                Text->SetWorldSize(4.f);
                Text->SetHorizontalAlignment(EHTA_Center);
                Text->SetVerticalAlignment(EVRTA_TextCenter);
                Text->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));
                Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Text->SetVisibility(false);
                Text->RegisterComponent();
                SavePrompt=Text;
                Prompts.Add(Text);
            }
        }
        if(It->GetClass()->GetFName()==TEXT("BP_StudyComputer_C"))StudyComputer=*It;
        if(It->GetClass()->GetFName()==TEXT("BP_ElectricalBox_C"))PowerPanel=*It;
        if(It->GetClass()->GetFName()==TEXT("BP_Door_C") || It->GetClass()->GetFName()==TEXT("BP_Door_OneSide_C"))
        {
            TInlineComponentArray<UStaticMeshComponent*> Leaves(*It);
            for(auto* Leaf:Leaves)if(Leaf->GetFName()==TEXT("Cube"))
            {
                if(Leaf->GetComponentLocation().Equals(FVector(1548,886,610),2.))BedroomLeaf=Leaf;
                if(Leaf->GetComponentLocation().Equals(FVector(-56,1481,610),2.))BalconyLeaf=Leaf;
            }
        }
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
        {
            if(AimPrompts.Contains(Label->GetFName()))Prompts.Add(Label);
            // Preserve disabled faces (one-use entrance) and the clue-only wall panel.
            if(!Label->bHiddenInGame && !It->GetActorLocation().Equals(FVector(520,-292,200),1.)
                && (Label->GetFName()==TEXT("DoorPromptText") || Label->GetFName()==TEXT("DoorPromptTextBack")))
                DoorLabels.Add(Label);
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
    if(Start && Start->GetActorLocation().X>DrivewayStartMinX)
        CreateSpawnBarrier(Start->GetActorLocation());
}

void UHouseInteractionSubsystem::OnScreenRemoved(UWidget* Widget)
{
    if(Widget && Widget==OpeningMenu.Get())CloseOpeningShot();
    if(Widget==PasswordScreen.Get())
    {
        PasswordScreen.Reset();
        LastPasswordInput.Reset();
    }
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
    if(DeskWriter.IsValid() && (Highlighted==DeskWriter || Target==DeskWriter.Get()))
    {
        Mark(DeskLantern.Get(),Target==DeskWriter.Get());
        Mark(DeskGlass.Get(),Target==DeskWriter.Get());
    }
    Highlighted=Target;
    Effects->bEnabled=Target!=nullptr;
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

void UHouseInteractionSubsystem::UpdateTypewriter(APlayerController* PC)
{
    auto* Machine=Typewriter.Get();
    auto* Prompt=SavePrompt.Get();
    const double Now=GetWorld()->GetTimeSeconds();
    if(SavedHint && (!PC || Now>=SavedHintEnd))SetViewportHint(SavedHint,false,nullptr);
    if(!Machine || !Prompt)return;
    if(!PC || SavedHint || FVector::DistSquared(PC->GetPawn()->GetActorLocation(),Machine->GetActorLocation())>FMath::Square(300.))
    {
        Prompt->SetVisibility(false);
        return;
    }
    FVector Eye;
    FRotator View;
    PC->GetPlayerViewPoint(Eye,View);
    FHitResult Hit;
    const bool Focused=UItemAim::TraceItem(this,Eye,Eye+View.Vector()*150.,{PC->GetPawn()},Hit) && Hit.GetActor()==Machine;
    Prompt->SetVisibility(Focused);
    if(!Focused)return;
    Prompt->SetWorldRotation((Eye-Prompt->GetComponentLocation()).Rotation());
    if(PC->WasInputKeyJustPressed(EKeys::E) &&
        GetWorld()->GetGameInstance()->GetSubsystem<UCheckpointSession>()->SaveAtTypewriter(*this,*PC->GetPawn(),*Machine))
    {
        Prompt->SetVisibility(false);
        SavedHintEnd=Now+2.;
        SetViewportHint(SavedHint,true,TEXT("Checkpoint saved"));
    }
}

void UHouseInteractionSubsystem::UpdateControlHints(APawn* Player,float DeltaTime)
{
    const double Now=GetWorld()->GetTimeSeconds();
    if(Player)
    {
        // Count actual locomotion only. Idling at spawn and pushing a wall do not count.
        if(WalkingTime<2. && Player->GetVelocity().SizeSquared2D()>100. && !Player->GetLastMovementInputVector().IsNearlyZero())
        {
            WalkingTime+=DeltaTime;
            if(WalkingTime>=2.)SprintPromptUntil=Now+3.;
        }
        const auto* Light=Player->FindComponentByClass<UDarkAreaFlashlightComponent>();
        if(Light && Light->HasCollectedFlashlight() && !bHadFlashlight)
        {
            bHadFlashlight=true;
            SprintPromptUntil=0.;
            FlashlightPromptUntil=Now+4.;
            SetViewportHint(ControlHint,false,nullptr);
        }
        if(Light && Light->bIsFlashlightOn)FlashlightPromptUntil=0.;
    }
    const bool bFlashlight=Now<FlashlightPromptUntil;
    SetViewportHint(ControlHint,Player && !GateHint && !MapHint && !CrouchHint && !SavedHint &&
        (bFlashlight || Now<SprintPromptUntil),bFlashlight ? TEXT("Press Q to turn on the flashlight") : TEXT("Hold Shift to sprint"));
}

void UHouseInteractionSubsystem::UpdateGateHint(APlayerController* PC)
{
    auto* Text=GatePrompt.Get();
    if(!PC || !DrivewayGate.IsValid())
    {
        if(Text)Text->SetVisibility(false);
        SetViewportHint(GateHint,false,nullptr);
        SetViewportHint(MapHint,false,nullptr);
        return;
    }
    const double Now=GetWorld()->GetTimeSeconds();
    if(!bGateTried)
    {
        // Local X spans both leaves. Keep the trigger off the adjoining fence.
        const FVector Local=DrivewayGate->GetActorTransform().InverseTransformPositionNoScale(
            PC->GetPawn()->GetActorLocation());
        const bool bNear=Local.Y<0 && Local.SizeSquared2D()<=FMath::Square(125.) && Local.Z>0 && Local.Z<200;
        if(Text)Text->SetVisibility(bNear);
        if(!bNear || !PC->WasInputKeyJustPressed(EKeys::E))
        {
            return;
        }
        if(Text)Text->SetVisibility(false);
        bGateTried=true;
        GateLockedUntil=Now+2.;
        MapHintUntil=GateLockedUntil+4.;
        SetViewportHint(GateHint,false,nullptr);
    }
    SetViewportHint(GateHint,Now<GateLockedUntil,TEXT("locked"));
    SetViewportHint(MapHint,Now>=GateLockedUntil && Now<MapHintUntil,TEXT("Press M to open the map"));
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

// A scripted sighting uses the patrol's appearance without starting its AI,
// contact damage, chase music or checkpoint logic.
void UHouseInteractionSubsystem::UpdatePowerWalk(APawn& Player,APlayerController& PC,float DeltaTime)
{
    // Main bedroom, gallery, stair landing, west hall and balcony (centimetres).
    static const FVector Landing(530,-120,590);
    static const FVector Path[]={
        {1548,755,590},{550,755,590},Landing,
        {-30,-120,590},{-30,1200,590},{-56,1595,590}
    };
    constexpr int32 LandingIndex=2;
    constexpr double Speed=180.;
    auto Passage=[&](AActor* Door,bool Open)
    {
        if(!Door)return;
        if(auto* Event=Door->FindFunction(Open?TEXT("EnemyPassageOpen"):TEXT("EnemyPassageClose")))
            Door->ProcessEvent(Event,nullptr);
    };
    auto OpenDoor=[&](UStaticMeshComponent* Leaf)
    {
        if(!Leaf || Leaf->GetCollisionEnabled()==ECollisionEnabled::NoCollision)return;
        Passage(Leaf->GetOwner(),true);
        WalkOpenedDoors.AddUnique(Leaf);
    };
    auto* Walker=PowerWalker.Get();
    if(!bPowerWalkTriggered)
    {
        auto* Panel=PowerPanel.Get();
        if(!Panel)return;
        auto* Installed=FindFProperty<FBoolProperty>(Panel->GetClass(),TEXT("bFuseInstalled"));
        if(!Installed || !Installed->GetPropertyValue_InContainer(Panel))return;
        bPowerWalkTriggered=true;
        auto* Model=BalconyEnemyClass ? Cast<ACharacter>(BalconyEnemyClass->GetDefaultObject()) : nullptr;
        if(!Model || !BedroomLeaf.IsValid() || !BalconyLeaf.IsValid() || !WalkBlend)return;
        FActorSpawnParameters Params;
        Params.ObjectFlags|=RF_Transient;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        Walker=GetWorld()->SpawnActor<ACharacter>(ACharacter::StaticClass(),FVector(1548,990,590),FRotator(0,-90,0),Params);
        if(!Walker)return;
        PowerWalker=Walker;
        Walker->Tags.Add(TEXT("PowerWalk"));
        Walker->SetActorEnableCollision(false);
        Walker->GetCharacterMovement()->DisableMovement();
        Walker->GetCharacterMovement()->SetComponentTickEnabled(false);
        auto* Mesh=Walker->GetMesh();
        auto* Source=Model->GetMesh();
        Mesh->SetSkeletalMesh(Source->GetSkeletalMeshAsset());
        Mesh->SetRelativeTransform(Source->GetRelativeTransform());
        for(int32 I=0;I<Source->GetNumMaterials();++I)Mesh->SetMaterial(I,Source->GetMaterial(I));
        Mesh->PlayAnimation(WalkBlend,true);
        OpenDoor(BedroomLeaf.Get());
    }

    // Close only doors opened by this walk, never on top of the player.
    WalkOpenedDoors.RemoveAll([&](const TWeakObjectPtr<UStaticMeshComponent>& Weak)
    {
        auto* Leaf=Weak.Get();
        if(!Leaf)return true;
        auto* Door=Leaf->GetOwner();
        if((Walker && FVector::Dist2D(Walker->GetActorLocation(),Leaf->GetComponentLocation())<145.) ||
            Door->IsOverlappingActor(&Player) || (BalconyEnemy.IsValid() && Door->IsOverlappingActor(BalconyEnemy.Get())))
            return false;
        if(Leaf->GetCollisionEnabled()==ECollisionEnabled::NoCollision)Passage(Door,false);
        return true;
    });
    if(!Walker)return;
    auto Finish=[&](){Walker->Destroy();PowerWalker.Reset();};
    if(LandingEnd>0.)
    {
        if(GetWorld()->GetTimeSeconds()<LandingEnd)
        {
            Walker->SetActorRotation(FMath::RInterpConstantTo(
                Walker->GetActorRotation(),FRotator::ZeroRotator,DeltaTime,260.));
            return;
        }
        if(!CanSeePursuer(PC,Player,*Walker)){Finish();return;}
        LandingEnd=0.;
    }
    const FVector Pos=Walker->GetActorLocation();
    if(WalkPoint==0 && Pos.Y>886)OpenDoor(BedroomLeaf.Get());
    if(WalkPoint==UE_ARRAY_COUNT(Path)-1 && Pos.Y>1330)OpenDoor(BalconyLeaf.Get());
    const FVector Delta=Path[WalkPoint]-Pos;
    const double Step=Speed*DeltaTime;
    const bool Arrived=Delta.SizeSquared()<=Step*Step;
    const auto Facing=FMath::RInterpConstantTo(Walker->GetActorRotation(),Delta.Rotation(),DeltaTime,320.);
    Walker->SetActorLocationAndRotation(Arrived ? Path[WalkPoint] : Pos+Delta.GetSafeNormal()*Step,Facing);
    const bool AtLanding=Arrived && WalkPoint==LandingIndex;
    if(auto* Anim=Walker->GetMesh()->GetSingleNodeInstance())
        Anim->SetBlendSpacePosition(FVector(0,AtLanding?0.:Speed,0));
    if(!Arrived)return;
    ++WalkPoint;
    if(AtLanding)LandingEnd=GetWorld()->GetTimeSeconds()+2.;
    else if(WalkPoint==UE_ARRAY_COUNT(Path))Finish();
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
            // Consume the one-shot on entry so the chase cannot redirect
            // when the sight window expires inside the kitchen.
            bKitchenIntercepted=true;
            UE_LOG(LogTemp,Display,TEXT("Kitchen intercept skipped: pursuer seen %.2fs ago"),
                   Now+KitchenSightSeconds-KitchenSightDeadline);
            return;
        }
    }
    if(!Stairs && !Gallery && !Kitchen)return;
    // The landing is open. Redirect the chase without looking for a door to open.
    if(Stairs)
    {
        if(StartChaseAt(FVector(282,-130,599),FVector::ForwardVector))
            bUpstairsIntercepted=true;
        return;
    }
    // Select the opposite kitchen entrance using the threshold just crossed.
    const bool FromHall=Kitchen && Feet.Y<870 && Feet.X<315;
    const FVector Center=Gallery ? FVector(353,452,610)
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

void UHouseInteractionSubsystem::Tick(float DeltaTime)
{
    if(auto* Graphics=GetWorld()->GetGameInstance()->GetSubsystem<UBatteryGraphics>())
        Graphics->Update(*GetWorld());
    if(auto* Screen=PasswordScreen.Get())
        UpdatePasswordFeedback(*Screen,&LastPasswordInput);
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
    UpdateTypewriter(bPlaying ? PC : nullptr);
    if(!bGateTried || GateHint || MapHint || MapHintUntil>GetWorld()->GetTimeSeconds())
        UpdateGateHint(bPlaying ? PC : nullptr);
    UpdateControlHints(bPlaying ? Player : nullptr,DeltaTime);
    // Only restrict presentation. Keep the door Blueprints' overlap events for AI and locking.
    for(const auto& Weak:DoorLabels)
    {
        auto* Text=Weak.Get();
        if(!Text || !Text->GetVisibleFlag())continue;
        const bool bFar=!bPlaying || FVector::DistSquared2D(Player->GetActorLocation(),Text->GetComponentLocation())>FMath::Square(112.);
        if(Text->bHiddenInGame!=bFar)Text->SetHiddenInGame(bFar);
    }
    if(bPlaying)UpdateSpawnBarrier(*Player);
    if(Player && !PC->IsPaused() && (!bPowerWalkTriggered || PowerWalker.IsValid() || WalkOpenedDoors.Num()))
        UpdatePowerWalk(*Player,*PC,DeltaTime);
    if(bPlaying && BalconyEnemyClass)
    {
        if(!bHallEncountered)
        {
            if(!PowerWalker.IsValid())TryBalconyAmbush(*Player);
        }
        else
        {
            UpdatePassage(*Player);
            if(BalconyEnemy.IsValid())CheckEscapeRoutes(*Player,*PC);
        }
    }
    if(bPlaying && BalconyEnemy.IsValid())FollowHallway(*Player);
    AActor* Target=nullptr;
    if(OpeningCamera.IsValid() && PC && PC->GetViewTarget()==OpeningCamera.Get())
    {
        UpdateOpeningShot(*PC);
        return;
    }
    if(bPlaying)
        for(const auto& Label:Prompts)
            if(Label.IsValid() && Label->IsVisible() && !Label->bHiddenInGame && !Label->GetOwner()->IsHidden())
            {
                Target=Label->GetOwner();
                break;
            }
    SetFocus(Target);
}

void UHouseInteractionSubsystem::Deinitialize()
{
    ReleaseDeskInput();
    SetViewportHint(ControlHint,false,nullptr);
    SetViewportHint(GateHint,false,nullptr);
    SetViewportHint(MapHint,false,nullptr);
    if(auto* Viewport=UGameViewportSubsystem::Get())
    {
        Viewport->OnWidgetAdded.RemoveAll(this);
        Viewport->OnWidgetRemoved.RemoveAll(this);
    }
    SetViewportHint(CrouchHint,false,nullptr);
    SetViewportHint(SavedHint,false,nullptr);
    Super::Deinitialize();
}
