#include "ItemAim.h"
#include "Engine/World.h"
#include "Components/PrimitiveComponent.h"
#include "StudyMagazine.h"

namespace
{
    bool IsItemHit(const FHitResult& Hit)
    {
        const AActor* Actor=Hit.GetActor();
        if (!Actor) return false;
        if (Actor->ActorHasTag(TEXT("SaveTypewriter"))) return true;
        if (Actor->IsA<AStudyMagazine>())
            return Hit.ImpactNormal.Z>.9;
        const FName Class=Actor->GetClass()->GetFName();
        if (Class==TEXT("BP_StudyComputer_C"))
            return Hit.GetComponent() && Hit.GetComponent()->GetFName()==TEXT("ScreenSurface") &&
                FVector::DotProduct(Hit.GetComponent()->GetRightVector(),Hit.ImpactNormal)>.95;
        static const TSet<FName> Items={TEXT("BP_Key_C"),TEXT("BP_FlashLight_C"),TEXT("BP_Toolbox_C"),
            TEXT("BP_CodeSafe_C"),TEXT("BP_ElectricalBox_C"),TEXT("BP_FenceCover_C")};
        return Items.Contains(Class);
    }
}

bool UItemAim::TraceItem(const UObject* WorldContextObject, FVector Start, FVector End,
                         const TArray<AActor*>& ActorsToIgnore, FHitResult& OutHit)
{
    OutHit=FHitResult();
    UWorld* World=WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
    if (!World) return false;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(ItemAim),false);
    Query.AddIgnoredActors(ActorsToIgnore);
    const FVector Ray=End-Start;
    const double Reach=Ray.Size()*1.15;
    const FVector Forward=Ray.GetSafeNormal();
    if (Forward.IsNearlyZero()) return false;
    auto TryRay=[&](const FVector& Direction)
    {
        FHitResult Hit;
        if (!World->LineTraceSingleByChannel(Hit,Start,Start+Direction*Reach,ECC_Visibility,Query)
            || !IsItemHit(Hit)) return false;
        OutHit=Hit;
        return true;
    };
    if (TryRay(Forward)) return true;

    // Sample a 1.5 degree ring from the eye. Each candidate needs a clear sightline.
    FVector Right,Up;
    Forward.FindBestAxisVectors(Right,Up);
    constexpr double Spread=0.02618; // tan(1.5 degrees)
    const FVector DiagA=(Right+Up)*UE_INV_SQRT_2;
    const FVector DiagB=(Right-Up)*UE_INV_SQRT_2;
    for (const FVector& Offset : {Right,-Right,Up,-Up,DiagA,-DiagA,DiagB,-DiagB})
        if (TryRay((Forward+Offset*Spread).GetSafeNormal())) return true;
    return false;
}
