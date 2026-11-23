#include "MenuValidationLibrary.h"
#include "Blueprint/UserWidget.h"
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
