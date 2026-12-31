#include "ClimbLadder.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"

namespace
{
    constexpr float GripX = -72.f;
    constexpr float LandingX = 68.f;
    constexpr uint8 LadderMode = 42;
}

AClimbLadder::AClimbLadder()
{
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("WallFoot")));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Yellow(TEXT("/Game/Actors/Ladder/M_LadderYellow.M_LadderYellow"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Dark(TEXT("/Game/Actors/Ladder/M_LadderGrip.M_LadderGrip"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Steel(TEXT("/Game/Actors/Ladder/M_LadderSteel.M_LadderSteel"));
    auto Parts = [this](FName Name, UStaticMesh* Mesh, UMaterialInterface* Material)
    {
        auto* Part = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
        Part->SetupAttachment(RootComponent);
        Part->SetStaticMesh(Mesh);
        Part->SetMaterial(0, Material);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        return Part;
    };
    Rails = Parts(TEXT("Rails"), Cube.Object, Yellow.Object);
    Fittings = Parts(TEXT("Fittings"), Cube.Object, Dark.Object);
    Rungs = Parts(TEXT("Rungs"), Cylinder.Object, Steel.Object);

    Body = CreateDefaultSubobject<UBoxComponent>(TEXT("LadderBody"));
    Body->SetupAttachment(RootComponent);
    Body->SetCollisionProfileName(TEXT("BlockAll"));
    Body->SetGenerateOverlapEvents(false);
    Body->CanCharacterStepUpOn = ECB_No;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> TextMaterial(TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText"));
    Prompt = CreateDefaultSubobject<UTextRenderComponent>(TEXT("ClimbPrompt"));
    Prompt->SetupAttachment(RootComponent);
    Prompt->SetTextMaterial(TextMaterial.Object);
    Prompt->SetWorldSize(5.f);
    Prompt->SetHorizontalAlignment(EHTA_Center);
    Prompt->SetVerticalAlignment(EVRTA_TextCenter);
    Prompt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    PromptBacking = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PromptBacking"));
    PromptBacking->SetupAttachment(Prompt);
    PromptBacking->SetStaticMesh(Cube.Object);
    PromptBacking->SetMaterial(0,Dark.Object);
    PromptBacking->SetRelativeLocation(FVector(-.45,0,0));
    PromptBacking->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    PromptBacking->SetCastShadow(false);
    PromptBacking->SetCanEverAffectNavigation(false);
    PromptBacking->SetVisibility(false);
    Prompt->SetVisibility(false);
}

void AClimbLadder::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    Rails->ClearInstances();
    Fittings->ClearInstances();
    Rungs->ClearInstances();
    auto Part = [](UInstancedStaticMeshComponent* Group, FVector Center, FVector Size, FRotator Rotation = FRotator::ZeroRotator)
    {
        Group->AddInstance(FTransform(Rotation, Center, Size / 100.));
    };
    const int32 Count = FMath::RoundToInt(LadderHeight / 30.f);
    const int32 Brackets = FMath::CeilToInt(LadderHeight / 145.f);
    for (int Side : {-1, 1})
    {
        const double Y = Side * 44.;
        const double Top = LadderHeight + 86.;
        Part(Rails, {-15,Y,Top/2}, {8,6,Top});
        Part(Fittings, {-15,Y,5}, {9,7,10});
        Part(Fittings, {-15,Y,Top-2}, {8.6,6.6,4});
        Part(Fittings, {-15,Y,Top-31}, {8.6,6.6,37});
        for (int I=0; I<=Brackets; ++I)
        {
            const double Z = 16. + I*(LadderHeight-32.)/Brackets;
            Part(Fittings, {-7,Y,Z}, {14,5,5});
            Part(Fittings, {-1,Y,Z}, {2,10,13});
            Part(Rungs, {-19.3,Y,Z}, {2.8,2.8,1.2}, FRotator(90,0,0));
        }
    }
    for (int I=1; I<=Count; ++I)
    {
        const double Z = I*LadderHeight/Count-2.;
        Part(Rungs, {-15,0,Z}, {4,4,84}, FRotator(0,0,90));
        Part(Fittings, {-15,0,Z+1.85}, {2.6,62,.6});
    }
    Body->SetRelativeLocation(FVector(-10,0,LadderHeight/2));
    Body->SetBoxExtent(FVector(10,47,LadderHeight/2));
}

bool AClimbLadder::CanMount(APlayerController* PC, ACharacter* Player, bool& bTop) const
{
    if (!Player || PC->GetViewTarget()!=Player || PC->IsPaused() || Player->bIsCrouched ||
        !Player->GetCharacterMovement()->IsMovingOnGround()) return false;
    const FVector Local = GetActorTransform().InverseTransformPosition(Player->GetActorLocation());
    const double Feet = Local.Z - Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    bTop = FMath::Abs(Feet - LadderHeight) < 15;
    if (FMath::Abs(Local.Y)>65 || (bTop ? Local.X < -20 || Local.X > 135 :
        FMath::Abs(Feet)>15 || Local.X < -175 || Local.X > -25)) return false;
    const double Facing = FVector::DotProduct(PC->GetControlRotation().Vector().GetSafeNormal2D(),GetActorForwardVector());
    if ((bTop ? -Facing : Facing) < .45) return false;
    const FVector Target = GetActorTransform().TransformPosition(FVector(-30,0,bTop ? LadderHeight+75 : 120));
    FCollisionQueryParams Query(SCENE_QUERY_STAT(LadderReach),false,Player);
    Query.AddIgnoredActor(this);
    return !GetWorld()->LineTraceTestByChannel(Player->GetPawnViewLocation(),Target,ECC_Visibility,Query);
}

void AClimbLadder::Interact()
{
    if (Phase!=EPhase::Idle)
    {
        Release();
        return;
    }
    auto* PC = GetWorld()->GetFirstPlayerController();
    auto* Player = PC ? PC->GetCharacter() : nullptr;
    if (!CanMount(PC,Player,bAtTop)) return;
    Climber = Player;
    StartPosition = Player->GetActorLocation();
    StartView = PC->GetControlRotation();
    Height = bAtTop ? LadderHeight : 0;
    Elapsed = 0;
    Phase = EPhase::Mounting;
    Prompt->SetVisibility(false,true);
    auto* Move = Player->GetCharacterMovement();
    Move->StopMovementImmediately();
    Move->SetMovementMode(MOVE_Custom,LadderMode);
}

void AClimbLadder::Release()
{
    if (Climber.IsValid())
    {
        auto* Move = Climber->GetCharacterMovement();
        if (Move->MovementMode==MOVE_Custom && Move->CustomMovementMode==LadderMode)
            Move->SetMovementMode(MOVE_Falling);
    }
    Phase = EPhase::Idle;
    Climber.Reset();
    DisableInput(GetWorld()->GetFirstPlayerController());
}

bool AClimbLadder::MoveTo(ACharacter* Player, const FVector& Destination)
{
    FHitResult Hit;
    Player->SetActorLocation(Destination,true,&Hit);
    if (!Hit.bBlockingHit) return true;
    Release();
    return false;
}

void AClimbLadder::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* PC = GetWorld()->GetFirstPlayerController();
    auto* Player = PC ? PC->GetCharacter() : nullptr;
    if (Phase==EPhase::Idle)
    {
        bool bTop = false;
        const bool bShow = CanMount(PC,Player,bTop);
        if (Prompt->IsVisible()!=bShow)
        {
            Prompt->SetVisibility(bShow,true);
            if (!bShow) DisableInput(PC);
            else
            {
                Prompt->SetText(FText::FromString(bTop ? TEXT("press E to descend") : TEXT("press E to climb")));
                Prompt->SetRelativeLocation(FVector(bTop ? -20 : -26,0,bTop ? LadderHeight+112 : 155));
                PromptBacking->SetRelativeScale3D(FVector(.004,(Prompt->GetTextLocalSize().Y+5.)/100.,.085));
                const bool bBind = !InputComponent;
                EnableInput(PC);
                if (bBind) InputComponent->BindKey(EKeys::E,IE_Pressed,this,&AClimbLadder::Interact);
            }
        }
        if (bShow)
        {
            FVector Eye;
            FRotator View;
            PC->GetPlayerViewPoint(Eye,View);
            Prompt->SetWorldRotation((Eye-Prompt->GetComponentLocation()).Rotation());
        }
        return;
    }
    if (!Player || Player!=Climber.Get() || PC->GetViewTarget()!=Player ||
        Player->GetCharacterMovement()->MovementMode!=MOVE_Custom ||
        Player->GetCharacterMovement()->CustomMovementMode!=LadderMode)
    {
        Release();
        return;
    }

    const double BaseZ = Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+3.;
    const auto Grip = [&]() { return GetActorTransform().TransformPosition(FVector(GripX,0,BaseZ+Height)); };
    Elapsed += DeltaSeconds;
    if (Phase==EPhase::Mounting)
    {
        const float T = FMath::SmoothStep(0.f,bAtTop ? .55f : .32f,Elapsed);
        if (!MoveTo(Player,FMath::Lerp(StartPosition,Grip(),T))) return;
        const FRotator Face(bAtTop ? -40. : -5.,GetActorRotation().Yaw,0);
        PC->SetControlRotation(FMath::Lerp(StartView,Face,T));
        if (T>=1) Phase=EPhase::Climbing;
    }
    else if (Phase==EPhase::Climbing)
    {
        const int Direction = int(PC->IsInputKeyDown(EKeys::W))-int(PC->IsInputKeyDown(EKeys::S));
        if (!Direction) return;
        Height = FMath::Clamp(Height+Direction*ClimbSpeed*DeltaSeconds,0.f,LadderHeight);
        if (!MoveTo(Player,Grip())) return;
        if (Height<=0) Release();
        else if (Height>=LadderHeight)
        {
            // Clear the lip vertically before crossing onto the platform.
            Phase = EPhase::SteppingOff;
            Elapsed = 0;
        }
    }
    else
    {
        const float T = FMath::SmoothStep(0.f,.42f,Elapsed);
        const FVector End = GetActorTransform().TransformPosition(FVector(LandingX,0,BaseZ+LadderHeight));
        if (MoveTo(Player,FMath::Lerp(Grip(),End,T)) && T>=1) Release();
    }
}

void AClimbLadder::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Phase!=EPhase::Idle) Release();
    Super::EndPlay(Reason);
}
