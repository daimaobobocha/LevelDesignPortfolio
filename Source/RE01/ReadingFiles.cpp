#include "ReadingFiles.h"
#include "HouseInteractionSubsystem.h"
#include "StudyMagazine.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/ScaleBox.h"
#include "Components/TextBlock.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"

void UHouseInteractionSubsystem::RecordBirthdayMail()
{
    // Copy the actual letter (including this run's date), never the live login widget.
    if(auto* Screen=PasswordScreen.Get())
        for(FName Name : {FName("Sender"),FName("Address"),FName("Recipient"),FName("BirthdayDate"),
            FName("Greeting"),FName("BirthdayWish"),FName("WishEnd"),FName("Signature"),FName("AutoNotice")})
            if(auto* Text=Cast<UTextBlock>(Screen->GetWidgetFromName(Name)))
                BirthdayMail.Add(Name,Text->GetText());
}

namespace ReadingUI
{
    const FLinearColor Teal(.25,.76,.65), Ink(.016,.043,.061), Muted(.48,.62,.67);
    UCanvasPanelSlot* Place(UCanvasPanel* Parent,UWidget* Child,float X,float Y,float W,float H)
    {
        auto* Slot=Parent->AddChildToCanvas(Child);
        Slot->SetPosition({X,Y});
        Slot->SetSize({W,H});
        return Slot;
    }

    UTextBlock* Label(UWidgetTree* Tree,FString Value,int Size,FLinearColor Color,bool Bold=false)
    {
        auto* Text=Tree->ConstructWidget<UTextBlock>();
        Text->SetFont(FCoreStyle::GetDefaultFontStyle(Bold?"Bold":"Regular",Size));
        Text->SetColorAndOpacity(Color);
        Text->SetText(FText::FromString(Value));
        Text->SetVisibility(ESlateVisibility::HitTestInvisible);
        return Text;
    }
    UButton* Button(UWidgetTree* Tree,UCanvasPanel* Parent,FName Name,FString Value,
                    float X,float Y,float W,float H,int Size=21)
    {
        auto* B=Tree->ConstructWidget<UButton>(UButton::StaticClass(),Name);
        B->SetBackgroundColor(FLinearColor(.065,.20,.20));
        B->AddChild(Label(Tree,Value,Size,FLinearColor::White));
        Place(Parent,B,X,Y,W,H);
        return B;
    }
}

void UReadingFiles::Install(UUserWidget& Menu,UHouseInteractionSubsystem& House)
{
    auto* Start=FindFProperty<FBoolProperty>(Menu.GetClass(),TEXT("bStartMenu"));
    if(!Start || Start->GetPropertyValue_InContainer(&Menu) || Menu.GetWidgetFromName("FilesButton"))return;
    auto* Quit=Cast<UButton>(Menu.GetWidgetFromName("QuitButton"));
    auto* Layout=Quit?Cast<UCanvasPanel>(Quit->GetParent()):nullptr;
    auto* Hint=Menu.GetWidgetFromName("MenuHint");
    if(!Layout || !Hint)return;

    auto* Files=CreateWidget<UReadingFiles>(Menu.GetOwningPlayer());
    Files->OwnerMenu=&Menu;
    Files->Build(House);
    auto* QuitSlot=CastChecked<UCanvasPanelSlot>(Quit->Slot);
    const auto Pos=QuitSlot->GetPosition(),Size=QuitSlot->GetSize();
    QuitSlot->SetPosition(Pos+FVector2D(0,96));
    CastChecked<UCanvasPanelSlot>(Hint->Slot)->SetPosition({320,800});
    auto* Entry=ReadingUI::Button(Menu.WidgetTree,Layout,"FilesButton",TEXT("Files"),
                                Pos.X,Pos.Y,Size.X,Size.Y,24);
    Entry->SetStyle(Quit->GetStyle());
    Entry->OnClicked.AddDynamic(Files,&UReadingFiles::OpenFiles);
    Files->SetVisibility(ESlateVisibility::Collapsed);
    ReadingUI::Place(Layout,Files,0,0,1280,900)->SetZOrder(50);
}

void UReadingFiles::Build(UHouseInteractionSubsystem& House)
{
    using namespace ReadingUI;
    SetIsFocusable(true);
    auto* Root=WidgetTree->ConstructWidget<UCanvasPanel>();
    WidgetTree->RootWidget=Root;
    auto Rect=[&](UCanvasPanel* Parent,FLinearColor Color,float X,float Y,float W,float H)
    {
        auto* B=WidgetTree->ConstructWidget<UBorder>();
        B->SetBrushColor(Color);
        Place(Parent,B,X,Y,W,H);
    };
    Rect(Root,FLinearColor(.009,.015,.021),0,0,1280,900);
    auto Panel=[&]()
    {
        auto* P=WidgetTree->ConstructWidget<UCanvasPanel>();
        Place(Root,P,0,0,1280,900);
        P->SetVisibility(ESlateVisibility::Collapsed);
        return P;
    };
    Index=Panel();
    Place(Index,Label(WidgetTree,TEXT("RESIDENCE   /   EXPLORATION"),16,Teal,true),216,140,840,36);
    Place(Index,Label(WidgetTree,TEXT("Files"),52,FLinearColor::White,true),212,185,830,96);
    Rect(Index,Teal,216,292,848,2);
    int Y=342;
    auto FileRow=[&](FName Name,const FString& Title,const FString& Detail)
    {
        auto* Row=WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(),Name);
        Row->SetBackgroundColor(FLinearColor(.056,.15,.16));
        Place(Index,Row,216,Y,848,92);
        Place(Index,Label(WidgetTree,Title,23,FLinearColor::White),248,Y+26,580,54);
        auto* Meta=Label(WidgetTree,Detail,18,Teal);
        Meta->SetJustification(ETextJustify::Right);
        Place(Index,Meta,826,Y+31,206,46);
        Y+=112;
        return Row;
    };
    if(House.bReadMagazine)
    {
        for(TActorIterator<AStudyMagazine> It(GetWorld());It;++It)
        {
            Rules=It->RulesPage;
            Examples=It->GetExamplePage();
            break;
        }
    }
    if(Rules && Examples)
    {
        auto* Row=FileRow("ChessFile",TEXT("Chess Magazine   /   ENDGAME"),TEXT("2 pages"));
        Row->OnClicked.AddDynamic(this,&UReadingFiles::OpenBook);
        Book=Panel();
        auto* Fit=WidgetTree->ConstructWidget<UScaleBox>();
        Fit->SetStretch(EStretch::ScaleToFit);
        Place(Book,Fit,10,6,1260,790);
        Page=WidgetTree->ConstructWidget<UImage>();
        Fit->AddChild(Page);
        Prev=Button(WidgetTree,Book,"PrevPage",TEXT("<   Previous"),680,817,196,58,18);
        Next=Button(WidgetTree,Book,"NextPage",TEXT("Next   >"),1030,817,194,58,18);
        Prev->OnClicked.AddDynamic(this,&UReadingFiles::OpenBook);
        Next->OnClicked.AddDynamic(this,&UReadingFiles::SecondPage);
        Counter=Label(WidgetTree,TEXT(""),21,Teal,true);
        Counter->SetJustification(ETextJustify::Center);
        Place(Book,Counter,876,827,154,45);
        Place(Book,Label(WidgetTree,TEXT("A / D, arrows or mouse wheel"),16,Muted),266,831,396,42);
    }
    if(House.BirthdayMail.Contains("BirthdayDate"))
    {
        auto Field=[&](FName Key){return House.BirthdayMail.FindRef(Key).ToString();};
        auto* Row=FileRow("MailFile",TEXT("Birthday Email   /   ")+Field("Sender"),Field("BirthdayDate"));
        Row->OnClicked.AddDynamic(this,&UReadingFiles::OpenMail);
        Letter=Panel();
        Rect(Letter,FLinearColor(.89,.92,.91),148,114,984,610);
        Rect(Letter,Teal,148,114,984,8);
        Place(Letter,Label(WidgetTree,Field("Sender"),26,Ink,true),207,166,570,54);
        Place(Letter,Label(WidgetTree,Field("BirthdayDate"),22,Ink,true),910,170,190,50);
        Place(Letter,Label(WidgetTree,Field("Address")+TEXT("    /    To: ")+Field("Recipient"),17,Ink),207,225,860,40);
        Rect(Letter,Muted,207,294,866,2);
        Place(Letter,Label(WidgetTree,Field("Greeting"),34,Ink,true),207,343,862,78);
        Place(Letter,Label(WidgetTree,Field("BirthdayWish")+TEXT(" ")+Field("WishEnd"),18,Ink),207,444,880,62);
        Place(Letter,Label(WidgetTree,Field("Signature"),19,Ink,true),207,550,860,50);
        Place(Letter,Label(WidgetTree,Field("AutoNotice"),15,Ink),207,643,860,42);
    }
    if(Y==342)
        Place(Index,Label(WidgetTree,TEXT("Documents you read will appear here."),23,Muted),216,Y,850,62);
    auto* Exit=Button(WidgetTree,Root,"FilesBack",TEXT("<   Back   /   Esc"),56,817,190,58,17);
    Exit->OnClicked.AddDynamic(this,&UReadingFiles::Back);
}

void UReadingFiles::ShowPanel(UCanvasPanel* Panel)
{
    for(auto* P : {Index.Get(),Book.Get(),Letter.Get()})
        if(P)P->SetVisibility(P==Panel?ESlateVisibility::SelfHitTestInvisible:ESlateVisibility::Collapsed);
    SetKeyboardFocus();
}

void UReadingFiles::OpenFiles()
{
    // Tab navigation must not reach Resume or Quit behind the reader.
    if(auto* Parent=GetParent())
        for(auto* Child:Parent->GetAllChildren())
            if(Child->IsA<UButton>())Child->SetIsEnabled(false);
    SetVisibility(ESlateVisibility::Visible);
    ShowPanel(Index);
}

void UReadingFiles::OpenMail(){ ShowPanel(Letter); }

void UReadingFiles::OpenBook()
{
    ShowPanel(Book);
    Page->SetBrushFromTexture(Rules,true);
    Counter->SetText(FText::FromString(TEXT("1 / 2")));
    Prev->SetIsEnabled(false);
    Next->SetIsEnabled(true);
}

void UReadingFiles::SecondPage()
{
    Page->SetBrushFromTexture(Examples,true);
    Counter->SetText(FText::FromString(TEXT("2 / 2")));
    Prev->SetIsEnabled(true);
    Next->SetIsEnabled(false);
    SetKeyboardFocus();
}

void UReadingFiles::Back()
{
    if(!Index->IsVisible()){ ShowPanel(Index); return; }
    SetVisibility(ESlateVisibility::Collapsed);
    if(auto* Parent=GetParent())
        for(auto* Child:Parent->GetAllChildren())
            if(Child->IsA<UButton>())Child->SetIsEnabled(true);
    if(OwnerMenu.IsValid())OwnerMenu->SetKeyboardFocus();
}

FReply UReadingFiles::NativeOnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event)
{
    const auto Key=Event.GetKey();
    if(Key==EKeys::Enter && HasKeyboardFocus())return FReply::Handled();
    if(Key==EKeys::Escape || Key==EKeys::BackSpace || Key==EKeys::Tilde)
    {
        if(!Event.IsRepeat())Back();
        return FReply::Handled();
    }
    if(Book && Book->IsVisible())
    {
        if(Key==EKeys::Left || Key==EKeys::A){ OpenBook(); return FReply::Handled(); }
        if(Key==EKeys::Right || Key==EKeys::D){ SecondPage(); return FReply::Handled(); }
    }
    return Super::NativeOnPreviewKeyDown(Geometry,Event);
}

FReply UReadingFiles::NativeOnMouseWheel(const FGeometry&,const FPointerEvent& Event)
{
    if(Book && Book->IsVisible())
    {
        if(Event.GetWheelDelta()>0)OpenBook();
        else SecondPage();
    }
    return FReply::Handled();
}

FReply UReadingFiles::NativeOnMouseButtonDown(const FGeometry&,const FPointerEvent&)
{
    return FReply::Handled().SetUserFocus(TakeWidget());
}

