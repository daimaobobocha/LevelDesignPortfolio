#include "MenuValidationLibrary.h"
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/InputKeyDelegateBinding.h"
#include "Framework/Commands/UICommandInfo.h"
#include "Kismet2/DebuggerCommands.h"
#include "Slate/WidgetRenderer.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/BufferArchive.h"
#include "RenderingThread.h"
#include "UObject/StructOnScope.h"
#include "UObject/UnrealType.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SViewport.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"

bool UMenuValidationLibrary::DispatchDeskInput(APlayerController* Controller,bool bEscape)
{
    if(!Controller || !Controller->GetWorld()->IsPlayInEditor())return false;
    auto& Slate=FSlateApplication::Get();
    if(bEscape)
        return Slate.ProcessKeyDownEvent(FKeyEvent(EKeys::Escape,FModifierKeysState(),0,false,0,0));
    auto* Client=Controller->GetWorld()->GetGameViewport();
    auto View=Client?Client->GetGameViewportWidget():nullptr;
    if(!View)return false;
    const auto& Geo=View->GetCachedGeometry();
    const FVector2D Pos=Geo.LocalToAbsolute(Geo.GetLocalSize()*.5);
    const FPointerEvent Click(0,Pos,Pos,TSet<FKey>{EKeys::LeftMouseButton},EKeys::LeftMouseButton,0.f,FModifierKeysState());
    return Slate.ProcessMouseButtonDownEvent(nullptr,Click);
}

bool UMenuValidationLibrary::SetPlayerKey(APlayerController* Controller,FName KeyName,bool bPressed)
{
    return Controller && Controller->InputKey(FInputKeyParams(FKey(KeyName),bPressed?IE_Pressed:IE_Released,bPressed?1.0:0.0,false));
}

bool UMenuValidationLibrary::ClickWidgetButton(UUserWidget* Widget,FName ButtonName)
{
    auto* Button=Widget&&Widget->WidgetTree?Cast<UButton>(Widget->WidgetTree->FindWidget(ButtonName)):nullptr;
    if(!Button||!Button->GetIsEnabled()) return false;
    Button->OnClicked.Broadcast();return true;
}

bool UMenuValidationLibrary::DispatchActorKey(AActor* Actor,FName KeyName)
{
    if (!Actor || !Actor->InputComponent) return false;
    auto* BP=Cast<UBlueprintGeneratedClass>(Actor->GetClass());
    if (!BP) return false;
    for (UDynamicBlueprintBinding* Binding:BP->DynamicBindingObjects)
        if (auto* Keys=Cast<UInputKeyDelegateBinding>(Binding))
            for (const auto& Entry:Keys->InputKeyDelegateBindings)
                if (Entry.InputKeyEvent==IE_Pressed && Entry.InputChord.Key==FKey(KeyName))
                    if (auto* Function=Actor->FindFunction(Entry.FunctionNameToBind))
                    {
                        FStructOnScope Params(Function);
                        for (TFieldIterator<FStructProperty> P(Function);P;++P)
                            if (P->Struct==TBaseStructure<FKey>::Get())
                            { FKey Key(KeyName); P->CopyCompleteValue(P->ContainerPtrToValuePtr<void>(Params.GetStructMemory()),&Key); }
                        Actor->ProcessEvent(Function,Params.GetStructMemory()); return true;
                    }
    return false;
}

bool UMenuValidationLibrary::DispatchWidgetKey(UUserWidget* Widget,FName KeyName,bool bRepeat)
{
    if(!Widget) return false;
    // Invoke the compiled Blueprint event, without sending OS keyboard input.
    const FKeyEvent Event(FKey(KeyName),FModifierKeysState(),0,bRepeat,0,0);
    return Widget->OnKeyDown(Widget->GetCachedGeometry(),Event).NativeReply.IsEventHandled();
}

FString UMenuValidationLibrary::GetPIEStopShortcut()
{
    const auto& Command=FPlayWorldCommands::Get().StopPlaySession;
    return Command->GetActiveChord(EMultipleKeyBindingIndex::Primary)->GetInputText().ToString();
}

bool UMenuValidationLibrary::HasPauseKeyBindings(UClass* MenuClass)
{
    auto* BP=Cast<UBlueprintGeneratedClass>(MenuClass); if(!BP) return false;
    bool Escape=false,Tilde=false;
    for(UDynamicBlueprintBinding* Binding:BP->DynamicBindingObjects)
        if(auto* Keys=Cast<UInputKeyDelegateBinding>(Binding))
            for(const auto& Key:Keys->InputKeyDelegateBindings)
                if(Key.InputKeyEvent==IE_Pressed && Key.bExecuteWhenPaused && Key.bConsumeInput && !Key.FunctionNameToBind.IsNone())
                {
                    Escape|=Key.InputChord.Key==EKeys::Escape;
                    Tilde|=Key.InputChord.Key==EKeys::Tilde;
                }
    return Escape && Tilde;
}

bool UMenuValidationLibrary::RenderMenu(UUserWidget* Widget,const FString& OutputPath)
{
    if(!Widget) return false;
    FWidgetRenderer Renderer(true);
    auto* Target=Renderer.DrawWidget(Widget->TakeWidget(),FVector2D(1280,900));
    FlushRenderingCommands();
    FBufferArchive PNG;
    if(!Target || !FImageUtils::ExportRenderTarget2DAsPNG(Target,PNG)) return false;
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(OutputPath),true);
    return FFileHelper::SaveArrayToFile(PNG,*OutputPath);
}

bool UMenuValidationLibrary::CaptureGameplayFrame(UObject* WorldContextObject,const FString& OutputPath)
{
    UWorld* World=GEngine->GetWorldFromContextObject(WorldContextObject,EGetWorldErrorMode::ReturnNull);
    UGameViewportClient* Client=World?World->GetGameViewport():nullptr;
    auto Viewport=Client?Client->GetGameViewportWidget():nullptr;
    if(!Viewport.IsValid()) return false;
    TArray<FColor> Pixels; FIntVector Size;
    if(!FSlateApplication::Get().TakeScreenshot(Viewport.ToSharedRef(),Pixels,Size)) return false;
    for(FColor& Pixel:Pixels) Pixel.A=255;
    TArray64<uint8> PNG;
    FImageUtils::PNGCompressImageArray(Size.X,Size.Y,Pixels,PNG);
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(OutputPath),true);
    return FFileHelper::SaveArrayToFile(PNG,*OutputPath);
}
