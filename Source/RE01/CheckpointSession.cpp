#include "CheckpointSession.h"
#include "StudyScreenState.h"

#include "HouseInteractionSubsystem.h"
#include "HiddenDoorSubsystem.h"
#include "Flashlight/DarkAreaFlashlightComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"

namespace HouseCheckpoint
{
    // Explicit gameplay fields only. Never copy a widget, timer, overlap, input binding
    // or an object pointer from a world that is about to be torn down.
    struct FPart
    {
        FTransform Relative;
        ECollisionEnabled::Type Collision = ECollisionEnabled::NoCollision;
        bool bVisible = true;
        bool bHidden = false;
        FSoftObjectPath Material;
    };

    struct FProgress
    {
        TMap<FName,bool> Flags;
        TArray<FName> Tags;
        TMap<FName,FPart> Parts;
        bool bCollision = true;
        double Angle = 0.;
        FString Code;
    };

    bool Flag(const UObject* Object, FName Name)
    {
        auto* P = Object ? FindFProperty<FBoolProperty>(Object->GetClass(),Name) : nullptr;
        return P && P->GetPropertyValue_InContainer(Object);
    }

    void Invoke(UObject* Object, FName Name)
    {
        if(UFunction* Fn = Object ? Object->FindFunction(Name) : nullptr)
            if(ensure(Fn->NumParms == 0)) Object->ProcessEvent(Fn,nullptr);
    }

    bool IsPickupOrTrigger(FName Type)
    {
        return Type == TEXT("BP_Key_C") || Type == TEXT("BP_FlashLight_C") ||
               Type == TEXT("BP_CheckpointTrigger_C");
    }

    bool IsDoor(FName Type)
    {
        return Type == TEXT("BP_Door_C") || Type == TEXT("BP_Door1_C") || Type == TEXT("BP_Door2_C") ||
               Type == TEXT("BP_Door_OneSide_C") || Type == TEXT("BP_Door_WithKey_C");
    }

    bool HasProgress(FName Type)
    {
        return IsDoor(Type) || Type == TEXT("BP_MapRoom_C") || Type == TEXT("BP_MapDoorSide_C") ||
               Type == TEXT("BP_ElectricalBox_C") || Type == TEXT("BP_CodeSafe_C") ||
               Type == TEXT("BP_Toolbox_C") || Type == TEXT("BP_FenceCover_C") ||
               Type == TEXT("BP_Curtains_C");
    }

    FProgress ReadActor(AActor& Actor)
    {
        FProgress Data;
        Data.Tags = Actor.Tags;
        Data.bCollision = Actor.GetActorEnableCollision();
        static const FName Flags[] = {
            TEXT("bDiscovered"), TEXT("bKnown"), TEXT("bMapVisible"), TEXT("bOpenedForMap"), TEXT("bCanOpen"),
            TEXT("opened?"), TEXT("oppened?"), TEXT("othersideopened?"), TEXT("Unlocked?"), TEXT("DoorOpen"),
            TEXT("bHandleColorsRevealed"), TEXT("bUnlocked"), TEXT("bOpened"), TEXT("bHasFuse"), TEXT("bFuseInstalled")
        };
        for(FName Name : Flags)
            if(auto* P = FindFProperty<FBoolProperty>(Actor.GetClass(),Name))
                Data.Flags.Add(Name,P->GetPropertyValue_InContainer(&Actor));
        if(auto* Code = FindFProperty<FStrProperty>(Actor.GetClass(),TEXT("CorrectCode")))
            Data.Code = Code->GetPropertyValue_InContainer(&Actor);
        if(auto* Angle = FindFProperty<FDoubleProperty>(Actor.GetClass(),TEXT("OpenAngle")))
            Data.Angle = Angle->GetPropertyValue_InContainer(&Actor);

        TInlineComponentArray<USceneComponent*> Parts(&Actor);
        for(auto* Part : Parts)
        {
            auto* Mesh = Cast<UStaticMeshComponent>(Part);
            if(!Mesh && Part->GetFName()!=TEXT("DoorHinge") && Part->GetFName()!=TEXT("LidPivot") &&
               Part->GetFName()!=TEXT("PanelHinge") && Part->GetFName()!=TEXT("ServiceLight"))continue;
            FPart& SavedPart = Data.Parts.Add(Part->GetFName());
            SavedPart.Relative = Part->GetRelativeTransform();
            SavedPart.bVisible = Part->IsVisible();
            SavedPart.bHidden = Part->bHiddenInGame;
            if(Mesh)
            {
                SavedPart.Collision = Mesh->GetCollisionEnabled();
                if(IsDoor(Actor.GetClass()->GetFName()))
                    if(auto* M = Mesh->GetMaterial(0); M && M->IsAsset()) SavedPart.Material = FSoftObjectPath(M);
            }
        }
        return Data;
    }

    void ApplyActor(AActor& Actor, const FProgress& Data)
    {
        Actor.Tags = Data.Tags;
        if(auto* Code = FindFProperty<FStrProperty>(Actor.GetClass(),TEXT("CorrectCode")))
            Code->SetPropertyValue_InContainer(&Actor,Data.Code);
        if(auto* Angle = FindFProperty<FDoubleProperty>(Actor.GetClass(),TEXT("OpenAngle")))
            Angle->SetPropertyValue_InContainer(&Actor,Data.Angle);
        for(const auto& Item : Data.Flags)
            if(auto* P = FindFProperty<FBoolProperty>(Actor.GetClass(),Item.Key))
                P->SetPropertyValue_InContainer(&Actor,Item.Value);

        if(Data.Flags.FindRef(TEXT("bUnlocked")))Invoke(&Actor,TEXT("UnlockSafe"));
        Actor.SetActorEnableCollision(Data.bCollision);
        TInlineComponentArray<USceneComponent*> Parts(&Actor);
        for(auto* Part : Parts)
        {
            const FPart* State = Data.Parts.Find(Part->GetFName());
            if(!State)continue;
            if(Part->Mobility == EComponentMobility::Movable && !Part->GetRelativeTransform().Equals(State->Relative))
                Part->SetRelativeTransform(State->Relative,false,nullptr,ETeleportType::TeleportPhysics);
            Part->SetVisibility(State->bVisible);
            Part->SetHiddenInGame(State->bHidden);
            if(auto* Mesh = Cast<UStaticMeshComponent>(Part))
            {
                Mesh->SetCollisionEnabled(State->Collision);
                if(!State->Material.IsNull())
                    if(auto* Material = Cast<UMaterialInterface>(State->Material.TryLoad()))
                        Mesh->SetMaterial(0,Material);
            }
        }
    }
}

struct FHouseSnapshot
{
    FString Level;
    FTransform Anchor;
    TOptional<double> Health;
    TSet<FName> Remaining;
    TMap<FName,HouseCheckpoint::FProgress> Actors;
    bool bFlashlight = false;
    bool bFlashlightSwitch = false;
    bool bAllowed = true;
    bool bHasClue = false;
    uint8 OutdoorVisits = 0;
    bool bKitchenPatrolFinished = false;
    bool bHallEncountered = false;
    bool bGateTried = false;
    bool bReadMagazine = false;
    TMap<FName,FText> BirthdayMail;
    bool bUpstairsIntercepted = false;
    bool bKitchenIntercepted = false;
    double KitchenSightRemaining = -1.;
    TOptional<FTransform> Pursuer;
    TOptional<FStudyScreenState> StudyScreen;
};

bool UCheckpointSession::SaveAtTypewriter(UHouseInteractionSubsystem& House, APawn& Player, const AActor& Machine)
{
    if(!House.Checkpoint.IsValid() || !House.bCheckpointReady || House.bAwaitingRetry || bRestoring)return false;
    auto* HP=FindFProperty<FNumericProperty>(Player.GetClass(),TEXT("Current HP"));
    if(!HP || !HP->IsFloatingPoint())return false;
    const double Health=HP->GetFloatingPointPropertyValue(HP->ContainerPtrToValuePtr<void>(&Player));
    if(Health<=0.)return false;

    // Stand clear of the counter even when saving from a crouch or at an angle.
    const FVector Front=-Machine.GetActorRightVector();
    FVector Anchor=Machine.GetActorLocation()+Front*115.;
    Anchor.Z=Machine.GetActorLocation().Z-2.;
    if(!House.Checkpoint->SetActorLocationAndRotation(Anchor,(-Front).Rotation(),false,nullptr,ETeleportType::TeleportPhysics))
        return false;
    Capture(House,nullptr,Health);
    return true;
}

void UCheckpointSession::Capture(UHouseInteractionSubsystem& House, const AActor* Consumed, TOptional<double> Health)
{
    using namespace HouseCheckpoint;
    UWorld* World = House.GetWorld();
    APawn* Player = UGameplayStatics::GetPlayerPawn(World,0);
    if(!Player || !House.Checkpoint.IsValid())return;
    auto State = MakeShared<FHouseSnapshot>();
    State->Level = UGameplayStatics::GetCurrentLevelName(World);
    State->Anchor = House.Checkpoint->GetActorTransform();
    State->Health = Health;
    if(AActor* Computer = House.StudyComputer.Get())
        if(auto* Login = FStudyScreenState::InteractiveWidget(*Computer))
            State->StudyScreen.Emplace(*Login);
    House.DiscoverGrounds(*Player);
    State->OutdoorVisits = House.OutdoorVisits;
    State->bHasClue = World->GetSubsystem<UHiddenDoorSubsystem>()->HasHiddenDoorClue();
    if(auto* Light = Player->FindComponentByClass<UDarkAreaFlashlightComponent>())
    {
        State->bFlashlight = Light->HasCollectedFlashlight();
        State->bFlashlightSwitch = Light->bSwitchOn;
        State->bAllowed = Light->bAllowFlashlight;
    }
    for(TActorIterator<AActor> It(World); It; ++It)
    {
        if(*It == Consumed || It->IsActorBeingDestroyed())continue;
        const FName Type = It->GetClass()->GetFName();
        if(IsPickupOrTrigger(Type) && !Flag(*It,TEXT("KeyCollected")))State->Remaining.Add(It->GetFName());
        if(HasProgress(Type))State->Actors.Add(It->GetFName(),ReadActor(**It));
    }
    State->bHallEncountered = House.bHallEncountered;
    State->bGateTried = House.bGateTried;
    State->bReadMagazine = House.bReadMagazine;
    State->BirthdayMail = House.BirthdayMail;
    State->bUpstairsIntercepted = House.bUpstairsIntercepted;
    State->bKitchenIntercepted = House.bKitchenIntercepted;
    if(House.BalconyEnemy.IsValid() && !House.bKitchenIntercepted)
        State->KitchenSightRemaining = House.KitchenSightDeadline-World->GetTimeSeconds();
    // The first patrol is cancelled on entry to the kitchen, including during its warning.
    State->bKitchenPatrolFinished = !House.KitchenPatrol.IsValid() ||
        Flag(House.KitchenPatrol.Get(),TEXT("bBathroomExitTriggered")) || House.bHallEncountered;
    if(House.BalconyEnemy.IsValid())State->Pursuer = House.BalconyEnemy->GetActorTransform();
    else if(APawn* Patrol = House.KitchenPatrol.Get(); Patrol && !Patrol->IsHidden())
    {
        // The same chase state (2) that drives RUN can also be active on the first route.
        auto* Mode = FindFProperty<FByteProperty>(Patrol->GetClass(),TEXT("EnemyState"));
        if(Mode && Mode->GetPropertyValue_InContainer(Patrol)==2)
        {
            State->bKitchenPatrolFinished = true;
            State->Pursuer = Patrol->GetActorTransform();
        }
    }
    Saved = State;
    UE_LOG(LogTemp,Display,TEXT("Checkpoint captured %s at %s"),*State->Level,*State->Anchor.GetLocation().ToString());
}

void UCheckpointSession::Retry(UWorld& World)
{
    if(!Saved || bRestoring || Saved->Level!=UGameplayStatics::GetCurrentLevelName(&World))return;
    bRestoring = true;
    // BP_ShooterPlayerController also tries to spawn a replacement at a random
    // PlayerStart when its pawn is destroyed. These maps use a placed pawn;
    // do not run that fallback during world teardown.
    if(auto* PC = World.GetFirstPlayerController())
        if(APawn* Pawn = PC->GetPawn())Pawn->OnDestroyed.RemoveAll(PC);
    UGameplayStatics::OpenLevel(&World,FName(*Saved->Level));
}

void UCheckpointSession::BeginHouse(UHouseInteractionSubsystem& House, APawn& Player)
{
    using namespace HouseCheckpoint;
    UWorld* World = House.GetWorld();
    if(!bRestoring || !Saved || Saved->Level!=UGameplayStatics::GetCurrentLevelName(World))
    {
        bRestoring = false;
        Capture(House,nullptr);
        return;
    }
    bRestoring = false;
    const FHouseSnapshot& State = *Saved;
    AActor* Menu = nullptr;
    AActor* Panel = nullptr;
    TArray<AActor*> Remove;
    for(TActorIterator<AActor> It(World); It; ++It)
    {
        const FName Type = It->GetClass()->GetFName();
        if(Type == TEXT("BP_MenuInput_C"))Menu = *It;
        if(Type == TEXT("BP_ElectricalBox_C"))Panel = *It;
        if(IsPickupOrTrigger(Type) && !State.Remaining.Contains(It->GetFName()))Remove.Add(*It);
        if(const auto* Data = State.Actors.Find(It->GetFName()))ApplyActor(**It,*Data);
    }
    // Retire consumed triggers before moving the pawn. Restoration cannot issue a new save.
    for(AActor* A : Remove)A->Destroy();
    if(Flag(Panel,TEXT("bFuseInstalled")))
    {
        House.bPowerWalkTriggered=true;
        Invoke(Panel,TEXT("RestoreUpstairsPower"));
    }
    else if(Flag(Panel,TEXT("bHasFuse")))Invoke(Panel,TEXT("ReceiveFuse"));
    if(State.StudyScreen.IsSet() && House.StudyComputer.IsValid())
        State.StudyScreen->Restore(*House.StudyComputer.Get());
    if(State.bHasClue)World->GetSubsystem<UHiddenDoorSubsystem>()->CollectHiddenDoorClue();
    House.OutdoorVisits = State.OutdoorVisits;
    if(House.FenceCover.IsValid() && !House.FenceCover->GetActorEnableCollision())House.FenceCover.Reset();
    if(State.bKitchenPatrolFinished && House.KitchenPatrol.IsValid())House.KitchenPatrol->Destroy();

    House.Checkpoint->SetActorTransform(State.Anchor);
    Player.SetActorLocationAndRotation(State.Anchor.GetLocation(),State.Anchor.Rotator(),false,nullptr,ETeleportType::TeleportPhysics);
    if(auto* PC = World->GetFirstPlayerController())PC->SetControlRotation(State.Anchor.Rotator());
    if(auto* Move = Player.GetMovementComponent())Move->StopMovementImmediately();
    if(auto* Light = Player.FindComponentByClass<UDarkAreaFlashlightComponent>())
    {
        Light->bHasCollectedFlashlight = State.bFlashlight;
        Light->bSwitchOn = State.bFlashlightSwitch;
        Light->SetFlashlightAllowed(State.bAllowed);
    }
    // Automatic checkpoints keep their original full-health respawn.
    if(State.Health.IsSet())
        if(auto* HP=FindFProperty<FNumericProperty>(Player.GetClass(),TEXT("Current HP")))
            HP->SetFloatingPointPropertyValue(HP->ContainerPtrToValuePtr<void>(&Player),State.Health.GetValue());
    House.bUpstairsIntercepted = State.bUpstairsIntercepted;
    House.bKitchenIntercepted = State.bKitchenIntercepted;
    if(State.KitchenSightRemaining>=0.)
        House.KitchenSightDeadline = World->GetTimeSeconds()+State.KitchenSightRemaining;
    if(State.Pursuer.IsSet() &&
       House.StartChaseAt(State.Pursuer->GetLocation(),State.Pursuer->GetRotation().GetForwardVector()) &&
       !State.bHallEncountered)
    {
        House.KitchenPatrol = House.BalconyEnemy;
        House.BalconyEnemy.Reset();
        House.KitchenPatrol->Tags.Remove(TEXT("BalconyAmbush"));
        House.KitchenPatrol->Tags.AddUnique(TEXT("LivingRoomPatrol"));
    }
    House.bHallEncountered = State.bHallEncountered;
    House.bGateTried = State.bGateTried;
    House.bReadMagazine = State.bReadMagazine;
    House.BirthdayMail = State.BirthdayMail;
    House.bHadFlashlight = State.bFlashlight;
    House.WalkingTime = 2.;

    // The freshly loaded map opens its normal start menu in BeginPlay.
    if(Menu)
        if(auto* Widget = FindFProperty<FObjectProperty>(Menu->GetClass(),TEXT("MenuWidget")))
            Invoke(Widget->GetObjectPropertyValue_InContainer(Menu),TEXT("ResumeGame"));
    UE_LOG(LogTemp,Display,TEXT("Checkpoint restored %s at %s"),*State.Level,*State.Anchor.GetLocation().ToString());
}
