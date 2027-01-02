#include "PasswordFeedback.h"
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"

void UpdatePasswordFeedback(UUserWidget& Screen, TOptional<FString>* Previous)
{
    const bool bStudy = Screen.GetClass()->GetFName() == TEXT("WBP_StudyLogin_C");
    auto* Input = FindFProperty<FStrProperty>(Screen.GetClass(), bStudy ? TEXT("MoveInput") : TEXT("EnteredCode"));
    if (!Input) return;
    const auto* Auth = bStudy ? FindFProperty<FBoolProperty>(Screen.GetClass(), TEXT("bAuthenticated")) : nullptr;
    const bool bDesktop = Auth && Auth->GetPropertyValue_InContainer(&Screen);
    // A login can succeed without changing the last four characters.
    auto* Attempt = FindFProperty<FStrProperty>(Screen.GetClass(), TEXT("EnterAttempt"));
    const FString Submitted = Attempt ? Attempt->GetPropertyValue_InContainer(&Screen) : FString();
    const bool bReveal = !Submitted.IsEmpty() && !bDesktop;
    const FString Typed = bDesktop ? TEXT("Desktop") : bReveal ? Submitted : Input->GetPropertyValue_InContainer(&Screen);
    const FString State = (bReveal ? TEXT("result:") : TEXT("input:")) + Typed;
    if (Previous && Previous->IsSet() && Previous->GetValue().Equals(State, ESearchCase::CaseSensitive))
        return;

    UObject* Owner = &Screen;
    if (!bStudy)
    {
        auto* Ref = FindFProperty<FObjectProperty>(Screen.GetClass(), TEXT("SafeRef"));
        Owner = Ref ? Ref->GetObjectPropertyValue_InContainer(&Screen) : nullptr;
        if (!IsValid(Owner)) return;
    }
    auto* Answer = FindFProperty<FStrProperty>(Owner->GetClass(), bStudy ? TEXT("MateMove") : TEXT("CorrectCode"));
    if (!Answer) return;
    const FString& Expected = Answer->GetPropertyValue_InContainer(Owner);
    const int32 Count = bStudy ? 4 : 6;
    if (Expected.Len() != Count) return;

    // Leave the Blueprint's original text and input bindings intact. The cells share
    // its canvas so they scale with the screen and never intercept mouse clicks.
    auto* Display = Cast<UTextBlock>(Screen.GetWidgetFromName(bStudy ? TEXT("MoveDisplay") : TEXT("CodeDisplay")));
    auto* Layout = Display ? Cast<UCanvasPanelSlot>(Display->Slot) : nullptr;
    auto* Canvas = Display ? Cast<UCanvasPanel>(Display->GetParent()) : nullptr;
    if (!Canvas || !Layout) return;
    Display->SetRenderOpacity(0.f);
    const FLinearColor Correct = bStudy ? FLinearColor(.005f,.28f,.065f) : FLinearColor(.11f,1.f,.38f);
    const FLinearColor Wrong = bStudy ? FLinearColor(.69f,.01f,.025f) : FLinearColor(1.f,.09f,.08f);
    const FLinearColor Neutral = bStudy ? FLinearColor::Black : FLinearColor::White;
    constexpr float CellWidth = 48.f;
    const float Start = bStudy ? 0.f : (Layout->GetSize().X - Count * CellWidth) * .5f;
    for (int32 Index = 0; Index < Count; ++Index)
    {
        const FName Name(*FString::Printf(TEXT("PasswordCell%d"),Index));
        auto* Cell = Cast<UTextBlock>(Screen.GetWidgetFromName(Name));
        if (!Cell)
        {
            Cell = Screen.WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
            auto Font = Display->GetFont();
            Font.LetterSpacing = 0;
            Cell->SetFont(Font);
            Cell->SetJustification(ETextJustify::Center);
            auto* Slot = Canvas->AddChildToCanvas(Cell);
            Slot->SetPosition(Layout->GetPosition() + FVector2D(Start + Index * CellWidth, 0));
            Slot->SetSize(FVector2D(CellWidth, Layout->GetSize().Y));
        }
        Cell->SetVisibility(bDesktop ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
        if (bDesktop) continue;
        const bool bFilled = Typed.IsValidIndex(Index);
        const bool bMatch = bReveal && bFilled && FChar::ToUpper(Typed[Index]) == FChar::ToUpper(Expected[Index]);
        Cell->SetText(FText::FromString(bFilled ? Typed.Mid(Index,1) : TEXT("—")));
        Cell->SetColorAndOpacity(FSlateColor(!bReveal || !bFilled ? Neutral : bMatch ? Correct : Wrong));
    }
    if (Previous) *Previous = State;
}
