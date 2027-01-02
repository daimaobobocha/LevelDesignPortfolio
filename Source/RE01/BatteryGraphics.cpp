#include "BatteryGraphics.h"
#include "Components/SpotLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ConfigUtilities.h"
#include "UnrealClient.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#endif

namespace
{
    const FName BatteryTag(TEXT("RE01Battery60"));
    constexpr float LightScale=.4f;
    bool OnBatteryPower()
    {
#if PLATFORM_WINDOWS
        SYSTEM_POWER_STATUS Status{};
        if(::GetSystemPowerStatus(&Status) && Status.ACLineStatus!=255)
            return Status.ACLineStatus==0;
#endif
        return FPlatformMisc::IsRunningOnBattery();
    }

    void OverrideGraphics(const TCHAR* Name,float Value)
    {
        if(auto* CVar=IConsoleManager::Get().FindConsoleVariable(Name))
            CVar->Set(Value,ECVF_SetByGameOverride,BatteryTag);
    }
}

void UBatteryGraphics::ConfigureLights(UWorld& World)
{
    LightWorld=&World;
    HouseLights.Reset();
    FloorStep=0;
    for(TActorIterator<AActor> It(&World);It;++It)
    {
        if(It->IsA<APawn>())continue;
        TInlineComponentArray<UPointLightComponent*> Lights(*It);
        for(auto* Light:Lights)
        {
            // Leave the player's beam, directional fixtures and authored distance limits alone.
            if(Light->IsA<USpotLightComponent>() || Light->MaxDrawDistance>0 || Light->AttenuationRadius>1500.f)continue;
            const FVector P=Light->GetComponentLocation();
            if(P.X < -100 || P.X > 2050 || P.Y < -1500 || P.Y > 1650 || P.Z<100)continue;
            HouseLights.Add({Light,Light->MaxDistanceFadeRange,Light->MaxDrawDistance});
            // Fade after the camera has cleared the light's influence by several metres.
            Light->MaxDrawDistance=(Light->AttenuationRadius+450.f)/LightScale;
            Light->MaxDistanceFadeRange=250.f;
            Light->MarkRenderStateDirty();
        }
    }
}

void UBatteryGraphics::UpdateFloor(const APawn& Player)
{
    // The open stairs and gallery have views into the lower hall. Restore the
    // lights on approach, before the player can see over the edge.
    FVector Feet=Player.GetActorLocation();
    if(auto* Capsule=Cast<UCapsuleComponent>(Player.GetRootComponent()))
        Feet.Z-=Capsule->GetScaledCapsuleHalfHeight();
    const double OpeningDistance=FMath::Min(
        FVector::Dist2D(Feet,FVector(820,-145,0)),
        FVector::Dist2D(Feet,FVector(1150,735,0)));
    const double Upper=FMath::SmoothStep(420.,495.,Feet.Z)*FMath::SmoothStep(250.,525.,OpeningDistance);
    const int32 Step=FMath::RoundToInt(Upper*16);
    if(Step==FloorStep)return;
    FloorStep=Step;
    // Only change render distances. The fuse, switches and checkpoint system
    // own visibility and intensity. Zero draw distance means unlimited in UE.
    for(const auto& Entry:HouseLights)
        if(auto* Light=Entry.Component.Get();Light && Light->GetComponentLocation().Z<=475)
        {
            Light->MaxDrawDistance=FMath::Lerp((Light->AttenuationRadius+450.f)/LightScale,1.f,Step/16.f);
            Light->MarkRenderStateDirty();
        }
}

void UBatteryGraphics::Update(UWorld& World)
{
    if(bApplied && LightWorld.Get()==&World)
        if(auto* PC=World.GetFirstPlayerController())
            if(APawn* Player=PC->GetPawn())UpdateFloor(*Player);
    const double Now=FPlatformTime::Seconds();
    if(Now<NextCheck && (!bApplied || LightWorld.Get()==&World))return;
    NextCheck=Now+3;
    static const bool Force=FParse::Param(FCommandLine::Get(),TEXT("Battery60"));
    static const bool Skip=FParse::Param(FCommandLine::Get(),TEXT("FullQuality"));
    static const FString Adapter=FPlatformMisc::GetPrimaryGPUBrand();
    // The integrated Arc in the Core Ultra 155H also needs this budget on AC.
    // Keep the old battery-only policy for other Arc adapters.
    static const bool Integrated=Adapter.Equals(TEXT("Intel(R) Arc(TM) Graphics"),ESearchCase::IgnoreCase);
    if(Skip || !(Force || Integrated || (Adapter.Contains(TEXT("Intel(R) Arc")) && OnBatteryPower())))
    {
        Restore();
        return;
    }
    if(!bApplied)
    {
        // Tag the actual renderer settings so the user's saved presets stay intact.
        for(const TCHAR* Section:{TEXT("ShadowQuality@0"),TEXT("PostProcessQuality@0"),
            TEXT("EffectsQuality@0"),TEXT("ReflectionQuality@0"),TEXT("GlobalIlluminationQuality@0")})
            UE::ConfigUtilities::ApplyCVarSettingsFromIni(Section,*GScalabilityIni,ECVF_SetByGameOverride,false,BatteryTag);
        OverrideGraphics(TEXT("r.AntiAliasingMethod"),0);
        OverrideGraphics(TEXT("r.Tonemapper.Quality"),0);
        OverrideGraphics(TEXT("r.VolumetricCloud"),0);
        OverrideGraphics(TEXT("r.ScreenPercentage"),100);
        OverrideGraphics(TEXT("r.SecondaryScreenPercentage.GameViewport"),100);
        OverrideGraphics(TEXT("r.DynamicRes.OperationMode"),0);
        OverrideGraphics(TEXT("r.BloomQuality"),0);
        OverrideGraphics(TEXT("r.TranslucentLightingVolume"),0);
        OverrideGraphics(TEXT("r.SSR.Quality"),0);
        OverrideGraphics(TEXT("r.DistanceFieldAO"),0);
        if(World.WorldType==EWorldType::Game)
            if(auto* Res=IConsoleManager::Get().FindConsoleVariable(TEXT("r.SetRes")))
                Res->Set(TEXT("1920x1080w"),ECVF_SetByGameOverride,BatteryTag);
        OverrideGraphics(TEXT("r.ContactShadows"),0);
        OverrideGraphics(TEXT("r.LightMaxDrawDistanceScale"),LightScale);
        OverrideGraphics(TEXT("r.MinScreenRadiusForLights"),.22f);
        OverrideGraphics(TEXT("r.ViewDistanceScale"),.7f);
        // Leave frame pacing to the user's settings. A forced engine cap caused
        // longer frame times on the target GPU, including when running on AC.
        bApplied=true;
        UE_LOG(LogTemp,Display,TEXT("Battery60 enabled on %s"),*FPlatformMisc::GetPrimaryGPUBrand());
    }

    if(LightWorld.Get()!=&World)ConfigureLights(World);
    auto* View=World.GetGameViewport();
    if(View && View->Viewport)
    {
        const FIntPoint Size=View->Viewport->GetSizeXY();
        if(Size!=LastSize && Size.X>0 && Size.Y>0)
        {
            LastSize=Size;
            UE_LOG(LogTemp,Display,TEXT("Battery60 viewport %dx%d"),Size.X,Size.Y);
        }
    }
}

void UBatteryGraphics::Restore()
{
    if(!bApplied)return;
    for(const auto& Entry:HouseLights)
        if(auto* Light=Entry.Component.Get())
        {
            Light->MaxDistanceFadeRange=Entry.OriginalFade;
            Light->MaxDrawDistance=Entry.OriginalDistance;
            Light->MarkRenderStateDirty();
        }
    HouseLights.Reset();
    LightWorld.Reset();
    IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(BatteryTag,ECVF_SetByGameOverride);
    LastSize=FIntPoint::ZeroValue;
    bApplied=false;
}

void UBatteryGraphics::Deinitialize()
{
    Restore();
    Super::Deinitialize();
}
