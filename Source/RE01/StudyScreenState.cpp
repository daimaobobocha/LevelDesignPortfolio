#include "StudyScreenState.h"
#include "PasswordFeedback.h"
#include "Blueprint/UserWidget.h"
#include "Components/TextBlock.h"
#include "Components/WidgetComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

namespace
{
    FObjectProperty* LoginProperty(AActor& Computer)
    {
        return FindFProperty<FObjectProperty>(Computer.GetClass(), TEXT("LoginScreen"));
    }

    UWidgetComponent* Monitor(AActor& Computer)
    {
        TInlineComponentArray<UWidgetComponent*> Displays(&Computer);
        for (auto* Display : Displays)
            if (Display->GetFName() == TEXT("PoweredScreen")) return Display;
        return nullptr;
    }
}

UUserWidget* FStudyScreenState::InteractiveWidget(AActor& Computer)
{
    auto* Login = LoginProperty(Computer);
    return Login ? Cast<UUserWidget>(Login->GetObjectPropertyValue_InContainer(&Computer)) : nullptr;
}

FStudyScreenState::FStudyScreenState(UUserWidget& Screen)
{
    if (auto* Input = FindFProperty<FStrProperty>(Screen.GetClass(), TEXT("MoveInput")))
        Move = Input->GetPropertyValue_InContainer(&Screen);
    if(auto* Attempt=FindFProperty<FStrProperty>(Screen.GetClass(),TEXT("EnterAttempt")))
        EnterAttempt=Attempt->GetPropertyValue_InContainer(&Screen);
    if (auto* Auth = FindFProperty<FBoolProperty>(Screen.GetClass(), TEXT("bAuthenticated")))
        bAuthenticated = Auth->GetPropertyValue_InContainer(&Screen);

    // Retain the local visibility of children even while their window is closed.
    static const FName Layers[] = {
        TEXT("Desktop"), TEXT("MailWindow"), TEXT("ChatWindow"), TEXT("InboxPane"),
        TEXT("InboxSelection"), TEXT("DraftsSelection"), TEXT("SentSelection"), TEXT("TrashSelection"),
        TEXT("UnreadBadge"), TEXT("UnreadMark"), TEXT("BirthdayLetter")
    };
    for (FName Name : Layers)
        if (auto* Layer = Screen.GetWidgetFromName(Name))
            Visibility.Add(Name, Layer->GetVisibility());
    for (FName Name : {FName(TEXT("MoveDisplay")), FName(TEXT("Feedback")), FName(TEXT("BirthdayDate"))})
        if (auto* Label = Cast<UTextBlock>(Screen.GetWidgetFromName(Name)))
            Text.Add(Name, Label->GetText());
}

void FStudyScreenState::Apply(UUserWidget& Screen) const
{
    if (auto* Input = FindFProperty<FStrProperty>(Screen.GetClass(), TEXT("MoveInput")))
        Input->SetPropertyValue_InContainer(&Screen, Move);
    if(auto* Attempt=FindFProperty<FStrProperty>(Screen.GetClass(),TEXT("EnterAttempt")))
        Attempt->SetPropertyValue_InContainer(&Screen,EnterAttempt);
    if (auto* Auth = FindFProperty<FBoolProperty>(Screen.GetClass(), TEXT("bAuthenticated")))
        Auth->SetPropertyValue_InContainer(&Screen, bAuthenticated);
    for (const auto& Pair : Visibility)
        if (auto* Layer = Screen.GetWidgetFromName(Pair.Key))
            Layer->SetVisibility(Pair.Value);
    for (const auto& Pair : Text)
        if (auto* Label = Cast<UTextBlock>(Screen.GetWidgetFromName(Pair.Key)))
            Label->SetText(Pair.Value);
    UpdatePasswordFeedback(Screen);
}

void FStudyScreenState::DrawMonitor(AActor& Computer) const
{
    auto* Display = Monitor(Computer);
    if (!Display || !Display->IsVisible()) return;
    Display->InitWidget();
    if (auto* Screen = Display->GetWidget())
    {
        Apply(*Screen);
        Display->RequestRenderUpdate();
    }
}

void FStudyScreenState::Restore(AActor& Computer) const
{
    auto* Display = Monitor(Computer);
    auto* Login = LoginProperty(Computer);
    auto* PC = Computer.GetWorld()->GetFirstPlayerController();
    if (!Display || !Display->IsVisible() || !Login || !PC) return;
    // Repopulate the cached interactive widget without opening the UI or pausing.
    auto* Screen = InteractiveWidget(Computer);
    if (!Screen)
    {
        Screen = CreateWidget<UUserWidget>(PC, Display->GetWidgetClass());
        if (!Screen) return;
        Login->SetObjectPropertyValue_InContainer(&Computer, Screen);
    }
    Apply(*Screen);
    DrawMonitor(Computer);
}
