#include "HouseInteractionSubsystem.h"
#include "ReadingFiles.h"
#include "Components/Button.h"
#include "Blueprint/UserWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/WidgetSwitcher.h"
#include "GameFramework/Pawn.h"

namespace
{
    enum EGround : uint8 { Outside=1, Front=2, Passage=4, Rear=8 };
    constexpr double Fence=3420, FrontWall=2000, DriveEnd=9100;
    constexpr double GroundOffset=240;
    // Same axes and origin as the explored room tiles. Shorten only the
    // exterior runs in X so the entire driveway fits beside the house.
    double U(double X)
    {
        if(X<0)return 540-X*.18;
        if(X<=FrontWall)return (2250-X)*.24;
        if(X<=Fence)return 60-(X-FrontWall)*.175;
        return -188.5-(FMath::Min(X,DriveEnd)-Fence)*.059;
    }
    double V(double Y){return (1800-Y)*.24;}

    UCanvasPanelSlot* Place(UCanvasPanel* Panel,UWidget* Child,double X,double Y,double W,double H)
    {
        auto* Slot=Panel->AddChildToCanvas(Child);
        Slot->SetPosition({X,Y});
        Slot->SetSize({W,H});
        return Slot;
    }

    // One non-interactive layer per discovered area, behind all Blueprint
    // room tiles and door indicators. All rectangle bounds are world cm.
    struct FGroundPlan
    {
        UWidgetTree* Tree;
        UCanvasPanel* Layer;
        UCanvasPanel* Zone=nullptr;
        bool Begin(FName Name)
        {
            if(Tree->FindWidget(Name))return false;
            Zone=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),Name);
            Zone->SetVisibility(ESlateVisibility::HitTestInvisible);
            Place(Layer,Zone,0,0,696,780)->SetZOrder(-1);
            return true;
        }
        void Rect(double X0,double Y0,double X1,double Y1,FColor Tint)
        {
            auto* Fill=Tree->ConstructWidget<UBorder>();
            Fill->SetBrushColor(FLinearColor::FromSRGBColor(Tint));
            Place(Zone,Fill,U(X1),V(Y1),U(X0)-U(X1),V(Y0)-V(Y1));
        }
        void Label(const TCHAR* Name,double X,double Y)
        {
            auto* Label=Tree->ConstructWidget<UTextBlock>();
            Label->SetText(FText::FromString(Name));
            auto Font=Label->GetFont();
            Font.Size=16;
            Font.OutlineSettings.OutlineSize=2;
            Font.OutlineSettings.OutlineColor=FLinearColor::FromSRGBColor(FColor(25,38,42));
            Label->SetFont(Font);
            Label->SetJustification(ETextJustify::Center);
            Place(Zone,Label,U(X)-95,V(Y)-14,190,30);
        }
        void Draw(uint8 Visits,double StartX)
        {
            const FColor Edge(35,50,55), Lawn(126,148,126), Paving(171,175,166),
                Path(206,196,171), Timber(102,78,57), Steel(76,93,99), Glass(41,55,62);
            if((Visits&Outside) && Begin(TEXT("GroundOutside")))
            {
                Rect(Fence,-1250,DriveEnd,-175,Edge);
                Rect(Fence,-1222,DriveEnd-80,-203,FColor(96,118,99));
                Rect(Fence,-890,DriveEnd,-510,Path);
                Rect(Fence,-530,4070,240,Edge);
                Rect(Fence,-600,3980,210,Path);
                Rect(5900,-515,6580,-425,Path);
                Rect(6160,-900,6360,-503,Timber);
                for(int Y=-872;Y<-510;Y+=106)Rect(6110,Y,6410,Y+35,Edge);
                // Use each level's placed start, not the mutable retry anchor.
                Rect(StartX-350,-824,StartX+170,-718,Steel);
                Rect(StartX-236,-816,StartX-161,-726,Glass);
                Rect(StartX+42,-816,StartX+103,-726,Glass);
                Label(TEXT("OUTSIDE"),6450,-325);
            }
            if((Visits&Front) && Begin(TEXT("GroundFrontYard")))
            {
                Rect(FrontWall,-1390,Fence,1790,Edge);
                Rect(FrontWall,-1365,Fence-30,1765,Lawn);
                Rect(FrontWall,-1365,2300,1765,Paving);
                Rect(FrontWall,-1030,2490,-370,Path);
                Rect(2440,-890,Fence,-510,Path);
                Rect(2460,-520,2620,230,Path);
                Rect(2280,70,Fence-30,230,Path);
                Rect(FrontWall,20,2300,280,Steel);
                for(int X=2200;X<2400;X+=40)Rect(X,42,X+33,258,Path);
                Rect(2450,-891,2950,-650,Steel);
                Rect(2500,-874,2560,-667,Glass);
                Rect(2820,-874,2900,-667,Glass);
                Rect(FrontWall,1500,2020,1570,Edge);
                Rect(FrontWall,1710,2020,1790,Edge);
                Rect(2620,669,2820,801,Timber);
                for(int X:{2694,2790})Rect(X-31,610,X+31,666,Timber);
                for(int X:{2653,2747})Rect(X-31,805,X+31,861,Timber);
                Rect(2870,1215,3200,1325,Timber);
                for(int X:{2880,3188})Rect(X-18,1120,X+18,1420,Timber);
                Label(TEXT("FRONT YARD"),2750,1000);
            }
            if((Visits&Passage) && Begin(TEXT("GroundSidePassage")))
            {
                Rect(-200,1500,FrontWall,1790,Edge);
                Rect(-175,1526,FrontWall,1765,Paving);
                Rect(-152,1500,-34,1530,Paving);
                for(int X:{390,1410})Rect(X-26,1624,X+26,1676,Steel);
                Label(TEXT("SIDE PASSAGE"),900,1645);
            }
            if((Visits&Rear) && Begin(TEXT("GroundBackYard")))
            {
                Rect(-1320,-1200,0,1500,Edge);
                Rect(-1290,-1175,0,1475,Lawn);
                Rect(-200,-1175,0,1475,Paving);
                Rect(-152,1470,-34,1500,Paving);
                Rect(-1320,1040,-360,1190,Path);
                Rect(-505,175,-355,1100,Path);
                Rect(-430,175,-200,325,Path);
                Rect(-200,120,0,380,Steel);
                for(int X=-320;X<-200;X+=32)Rect(X,140,X+26,360,Path);
                Label(TEXT("BACK YARD"),-695,-410);
            }
        }
    };
}

void UHouseInteractionSubsystem::DiscoverGrounds(const APawn& Player)
{
    const FVector P=Player.GetActorLocation();
    if(P.Z<70 || P.Z>440)return;
    if(P.X>=Fence && P.X<=DriveEnd+250 && P.Y>=-1250 && P.Y<=240)OutdoorVisits|=Outside;
    else if(P.X>=1990 && P.X<Fence && P.Y>=-1390 && P.Y<=1790)OutdoorVisits|=Front;
    else if(P.X>=-200 && P.X<1990 && P.Y>=1522 && P.Y<=1790)OutdoorVisits|=Passage;
    else if(P.X>=-1320 && P.X<=0 && P.Y>=-1200 && P.Y<1522)OutdoorVisits|=Rear;
}

void UHouseInteractionSubsystem::OnScreenAdded(UWidget* Widget,ULocalPlayer*)
{
    if(!Widget || Widget->GetWorld()!=GetWorld())return;
    if(OpeningMenu.IsValid())HideOpeningOverlay(Widget);
    const FName Type=Widget->GetClass()->GetFName();
    if(Type==TEXT("WBP_GameMenu_C"))
    {
        auto& Menu=*CastChecked<UUserWidget>(Widget);
        ShowOpeningShot(Menu);
        UReadingFiles::Install(Menu,*this);
    }
    if(Type==TEXT("WBP_CodeSafe_C") || Type==TEXT("WBP_StudyLogin_C"))
    {
        PasswordScreen=Cast<UUserWidget>(Widget);
        if(auto* Read=Cast<UButton>(PasswordScreen->GetWidgetFromName(TEXT("BirthdayButton"))))
            Read->OnClicked.AddUniqueDynamic(this,&UHouseInteractionSubsystem::RecordBirthdayMail);
        LastPasswordInput.Reset();
    }
    // Let ToggleMap finish its Blueprint projection and floor selection first.
    if(Type==TEXT("WBP_FullMap_C"))
    {
        PendingMap=Cast<UUserWidget>(Widget);
        if(bGateTried)
        {
            GateLockedUntil=MapHintUntil=0;
            SetViewportHint(GateHint,false,nullptr);
            SetViewportHint(MapHint,false,nullptr);
        }
    }
}

void UHouseInteractionSubsystem::UpdateGroundMap(UUserWidget& Map,const APawn& Player)
{
    auto* Switch=Cast<UWidgetSwitcher>(Map.GetWidgetFromName(TEXT("FloorSwitcher")));
    auto* Floor=Switch?Cast<UCanvasPanel>(Switch->GetWidgetAtIndex(0)):nullptr;
    auto* Marker=Map.GetWidgetFromName(TEXT("PlayerMarker"));
    auto* Close=Map.GetWidgetFromName(TEXT("CloseButton"));
    if(!Floor || !Marker || !Close)return;
    Floor->SetRenderTranslation({GroundOffset,0});
    if(auto* Slot=Cast<UCanvasPanelSlot>(Close->Slot))
    {
        Slot->SetPosition({70,548});
        Slot->SetSize({260,60});
    }
    FGroundPlan Plan{Map.WidgetTree,Floor};
    Plan.Draw(OutdoorVisits,DriveStartX);
    // Marker is a sibling of the switcher. Keep the original upstairs transform.
    if(Switch->GetActiveWidgetIndex()==0)
    {
        const FVector P=Player.GetActorLocation();
        Marker->SetRenderTranslation({GroundOffset+U(P.X),V(P.Y)});
    }
}
