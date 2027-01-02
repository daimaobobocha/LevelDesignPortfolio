// Stock UMG and Blueprint nodes for the powered study CRT. The safe uses its own keypad.
// Bake both 4:3 CRT backgrounds at authoring time. No game-side texture work.
static UTexture2D* StudyBackdrop(bool Desktop)
{
    constexpr int Width=960,Height=720;
    const FString Name=Desktop?TEXT("T_StudyDesktop"):TEXT("T_StudyWelcome");
    const FString Path=TEXT("/Game/Props/StudyPC/")+Name;
    auto* Tex=LoadObject<UTexture2D>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn);
    if(Tex && FParse::Param(FCommandLine::Get(),TEXT("ReuseStudyBackdrops")))return Tex;
    if(!Tex)
    {
        auto* P=CreatePackage(*Path);
        Tex=NewObject<UTexture2D>(P,*Name,RF_Public|RF_Standalone);
        FAssetRegistryModule::AssetCreated(Tex);
    }
    auto Blend=[](FColor A,FColor B,float T)
    {
        T=FMath::Clamp(T,0.f,1.f);
        return FColor(FMath::RoundToInt(A.R+(B.R-A.R)*T),FMath::RoundToInt(A.G+(B.G-A.G)*T),FMath::RoundToInt(A.B+(B.B-A.B)*T));
    };
    // The account picture is a miniature of the rolling hills on the desktop.
    auto Hills=[&](float U,float V)
    {
        FColor Sky=Blend({17,92,201},{142,219,255},V*1.7f);
        float Clouds=FMath::PerlinNoise2D(FVector2D(U*6,V*12))+.37f*FMath::PerlinNoise2D(FVector2D(U*20,V*33));
        Sky=Blend(Sky,FColor::White,(Clouds-.13f)*2.8f);
        if(V>.57f+.085f*FMath::Sin(5.f*U))Sky=Blend({110,161,45},{48,105,41},(V-.49f)*4.f);
        float Ridge=.64f-.115f*FMath::Cos(U*4.5f-.7f);
        if(V>Ridge)Sky=Blend({148,209,42},{29,99,10},(V-Ridge)*2.8f+Clouds*.07f);
        return Sky;
    };
    auto Welcome=[&](int X,int Y)
    {
        const FColor Navy(0,48,156);
        if(Y<82 || Y>=626)return Navy;
        if(Y<86 || Y>=622)return Blend(Navy,Y<86?FColor::White:FColor(255,170,65),1.f-FMath::Abs(X-400)/560.f);
        float U=(X-58)/620.f,V=(Y-80)/510.f;
        auto C=Blend({89,126,218},{169,200,255},1.f-FMath::Sqrt(U*U+V*V));
        if(X>=433 && X<=435)return Blend(C,FColor::White,1.f-FMath::Abs(Y-354)/240.f);
        if(X>=462 && X<=936 && Y>=202 && Y<511)
            C=Blend({14,54,158},C,(X-462)/465.f);
        if(X>=480 && X<578 && Y>=220 && Y<318)
        {
            if(X<485 || X>=573 || Y<225 || Y>=313)return FColor::White;
            return Hills((X-485)/88.f,(Y-225)/88.f);
        }
        // Four wave-shaped panes.
        float A=(X-192+.26f*(Y-239))/134.f;
        float B=(Y-182+12.f*FMath::Sin(A*6.28318f))/111.f;
        if(A>=0 && A<1 && B>=0 && B<1 && FMath::Abs(A-.5f)>.018f && FMath::Abs(B-.5f)>.022f)
        {
            FColor Pane=B<.5f?(A<.5f?FColor(243,65,15):FColor(121,190,0)):(A<.5f?FColor(0,140,238):FColor(255,194,0));
            return Blend(Pane,FColor::White,.46f*FMath::Square(FMath::Sin(A*6.28318f))*(1-B*.5f));
        }
        return C;
    };
    TArray<FColor> Pixels;
    Pixels.Reserve(Width*Height);
    for(int Y=0;Y<Height;Y++)
        for(int X=0;X<Width;X++)
            Pixels.Add(Desktop?Hills(X/960.f,Y/720.f):Welcome(X,Y));
    Tex->Source.Init(Width,Height,1,1,TSF_BGRA8,reinterpret_cast<const uint8*>(Pixels.GetData()));
    Tex->SRGB=true;Tex->LODGroup=TEXTUREGROUP_UI;Tex->CompressionSettings=TC_EditorIcon;
    Tex->MipGenSettings=TMGS_NoMipmaps;Tex->NeverStream=true;Tex->PostEditChange();
    bFailed|=!Save(Tex);
    return Tex;
}

static UTexture2D* StudyChatQR()
{
    // Version 1-M QR, plain text "CHAT:LOGIN-REQUIRED". No external login or URL.
    constexpr uint32 Rows[]={
        0x1fd17f,0x105041,0x17475d,0x17575d,0x174a5d,0x104c41,0x1fd57f,
        0x001600,0x16e04b,0x1fa176,0x02c436,0x039fb7,0x05f528,0x001004,
        0x1fd7ff,0x10519a,0x174d44,0x175c9a,0x175344,0x104210,0x1fdbd6};
    constexpr int Side=29; // Four white modules on each edge.
    FColor Pixels[Side*Side];
    for(int Y=0;Y<Side;++Y)
        for(int X=0;X<Side;++X)
            Pixels[Y*Side+X]=(Y>=4 && Y<25 && X>=4 && X<25 && (Rows[Y-4] & (1u<<(24-X))))
                ? FColor(12,29,48) : FColor::White;
    auto* Tex=LoadObject<UTexture2D>(nullptr,TEXT("/Game/Props/StudyPC/T_ChatQR.T_ChatQR"),nullptr,LOAD_NoWarn);
    if(Tex && FParse::Param(FCommandLine::Get(),TEXT("ReuseStudyBackdrops")))return Tex;
    if(!Tex)
    {
        Tex=NewObject<UTexture2D>(CreatePackage(TEXT("/Game/Props/StudyPC/T_ChatQR")),TEXT("T_ChatQR"),RF_Public|RF_Standalone);
        FAssetRegistryModule::AssetCreated(Tex);
    }
    Tex->Source.Init(Side,Side,1,1,TSF_BGRA8,reinterpret_cast<const uint8*>(Pixels));
    Tex->Filter=TF_Nearest;Tex->LODGroup=TEXTUREGROUP_UI;Tex->CompressionSettings=TC_EditorIcon;
    Tex->MipGenSettings=TMGS_NoMipmaps;Tex->NeverStream=true;Tex->PostEditChange();
    bFailed|=!Save(Tex);
    return Tex;
}

static void StudyLoginLayout(UWidgetBlueprint* W)
{
    if(W->WidgetTree)W->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(W,TEXT("WidgetTree"),RF_Transactional);
    W->WidgetTree=Tree;
    W->WidgetVariableNameToGuidMap.Reset();
    auto* Scale=Tree->ConstructWidget<UScaleBox>(UScaleBox::StaticClass(),TEXT("MonitorScale"));
    Tree->RootWidget=Scale;
    Scale->SetStretch(EStretch::ScaleToFit);
    auto* Frame=Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass(),TEXT("Frame"));
    Frame->SetWidthOverride(1920);Frame->SetHeightOverride(1080);Scale->AddChild(Frame);
    auto* Outer=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("FrameCanvas"));
    Frame->AddChild(Outer);
    auto* CRT=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Screen"));
    Place(Outer,CRT,480,180,960,720);
    auto* C=CRT;
    const auto White=FLinearColor::White;
    const FLinearColor Ink(.005,.016,.068),Blue(.003,.055,.59),Gold(1,.82,.29);
    auto Picture=[&](const TCHAR* Name,bool Desktop)
    {
        auto* Image=Tree->ConstructWidget<UImage>(UImage::StaticClass(),Name);
        Image->SetBrushFromTexture(StudyBackdrop(Desktop));
        Image->SetVisibility(ESlateVisibility::HitTestInvisible);
        Place(C,Image,0,0,960,720);
    };
    auto Rect=[&](const TCHAR* Name,int X,int Y,int Width,int Height,FLinearColor Color)
    {
        auto* R=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),Name);
        R->SetBrushColor(Color);R->SetVisibility(ESlateVisibility::HitTestInvisible);
        Place(C,R,X,Y,Width,Height);
    };
    auto Label=[&](const TCHAR* Name,const TCHAR* Caption,int X,int Y,int Width,int Size,FLinearColor Color,const TCHAR* Face=TEXT("Regular"))
    {
        auto* T=Text(Tree,Name,Caption,Size,Color);
        auto Font=T->GetFont();Font.TypefaceFontName=Face;T->SetFont(Font);
        if(Color==White)
        {
            T->SetShadowColorAndOpacity(FLinearColor(.001,.013,.16,.77));
            T->SetShadowOffset(FVector2D(2,2));
        }
        T->bIsVariable=true;Place(C,T,X,Y,Width,Size*2);
        return T;
    };
    auto MakeButton=[&](const TCHAR* Name,int X,int Y,int Width,int Height,FLinearColor Color)
    {
        auto* Btn=Button(Tree,Name,TEXT(""));
        auto Style=Btn->GetStyle();
        Style.Normal=FSlateColorBrush(Color);Style.Hovered=FSlateColorBrush(Color*1.32f);
        Style.Pressed=FSlateColorBrush(Color*.67f);Btn->SetStyle(Style);
        Btn->SetBackgroundColor(White);Place(C,Btn,X,Y,Width,Height);return Btn;
    };
    Picture(TEXT("Welcome"),false);
    Label(TEXT("Brand"),TEXT("Microsoft"),94,310,220,19,White);
    Label(TEXT("SystemName"),TEXT("Windows"),90,329,298,49,White,TEXT("Bold"));
    Label(TEXT("Edition"),TEXT("xp"),364,321,70,29,FLinearColor(1,.21,.013),TEXT("Bold"));
    Label(TEXT("WelcomeText"),TEXT("To begin, log on to your PC"),30,436,390,21,White)->SetJustification(ETextJustify::Center);
    Label(TEXT("Title"),TEXT("User 01"),601,222,315,33,White);
    Label(TEXT("Password"),TEXT("Type your password"),602,280,330,20,White);
    Rect(TEXT("Inset"),480,335,360,66,Blue);
    Rect(TEXT("Field"),483,338,354,60,White);
    auto* Input=Label(TEXT("MoveDisplay"),TEXT("_ _ _ _"),500,341,320,32,Ink);
    auto Font=Input->GetFont();Font.LetterSpacing=140;Input->SetFont(Font);
    Rect(TEXT("GoEdge"),850,335,66,66,White);
    MakeButton(TEXT("VerifyButton"),854,339,58,58,FLinearColor(.09,.48,.03));
    Rect(TEXT("ArrowStem"),865,365,32,7,White);
    Rect(TEXT("ArrowTop"),879,358,23,7,White);
    Rect(TEXT("ArrowBottom"),879,372,23,7,White);
    Tree->FindWidget(TEXT("ArrowTop"))->SetRenderTransformAngle(45);
    Tree->FindWidget(TEXT("ArrowBottom"))->SetRenderTransformAngle(-45);
    Label(TEXT("Hint"),TEXT("Hint:\nFind the checkmating move."),480,423,445,21,White);
    Label(TEXT("Feedback"),TEXT(""),468,532,477,21,Gold);
    Label(TEXT("SubmitTip"),TEXT("Press Enter to log on"),628,653,320,21,White);

    C=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Desktop"));
    C->bIsVariable=true;C->SetVisibility(ESlateVisibility::Collapsed);
    Place(CRT,C,0,0,960,720);
    Picture(TEXT("Hills"),true);
    auto* Desktop=C;
    auto Layer=[&](const TCHAR* Name,int X,int Y,int Width,int Height,bool Visible=false)
    {
        auto* Panel=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),Name);
        Panel->bIsVariable=true;
        Panel->SetVisibility(Visible?ESlateVisibility::HitTestInvisible:ESlateVisibility::Collapsed);
        Place(C,Panel,X,Y,Width,Height);
        return Panel;
    };
    const FLinearColor Navy(.008,.048,.24),Red(.87,.038,.009),Paper(.86,.91,1);
    auto Shortcut=[&](const TCHAR* Name,const TCHAR* Caption,int Y)
    {
        auto* Btn=MakeButton(Name,28,Y,146,134,FLinearColor::Transparent);
        auto Style=Btn->GetStyle();
        Style.Hovered=FSlateColorBrush(FLinearColor(.12,.38,1,.53));
        Style.Pressed=FSlateColorBrush(FLinearColor(.01,.12,.6,.74));
        Btn->SetStyle(Style);
        Label(*(FString(Name)+TEXT("Caption")),Caption,28,Y+86,146,23,White,TEXT("Bold"))->SetJustification(ETextJustify::Center);
    };
    Shortcut(TEXT("MailButton"),TEXT("Mail"),28);
    Rect(TEXT("EnvelopeEdge"),56,50,90,60,Navy);
    Rect(TEXT("Envelope"),59,53,84,54,White);
    Rect(TEXT("LeftFold"),56,65,50,5,Blue);
    Rect(TEXT("RightFold"),96,65,50,5,Blue);
    Tree->FindWidget(TEXT("LeftFold"))->SetRenderTransformAngle(33);
    Tree->FindWidget(TEXT("RightFold"))->SetRenderTransformAngle(-33);
    C=Layer(TEXT("UnreadBadge"),122,33,36,36,true);
    Rect(TEXT("BadgeEdge"),0,0,36,36,White);
    Rect(TEXT("BadgeFill"),2,2,32,32,Red);
    Label(TEXT("BadgeNumber"),TEXT("1"),0,0,36,20,White,TEXT("Bold"))->SetJustification(ETextJustify::Center);
    C=Desktop;
    Shortcut(TEXT("ChatButton"),TEXT("Chat"),181);
    Rect(TEXT("BackBubble"),55,195,70,44,Navy);
    Rect(TEXT("BackBubbleFill"),58,198,64,38,White);
    Rect(TEXT("BackTail"),66,235,13,13,White);
    Tree->FindWidget(TEXT("BackTail"))->SetRenderTransformAngle(45);
    Rect(TEXT("FrontBubble"),80,216,68,44,Navy);
    Rect(TEXT("FrontBubbleFill"),83,219,62,38,FLinearColor(.13,.58,.055));
    Rect(TEXT("FrontTail"),121,249,14,14,FLinearColor(.13,.58,.055));
    Tree->FindWidget(TEXT("FrontTail"))->SetRenderTransformAngle(45);
    for(int i=0;i<3;++i)Rect(*FString::Printf(TEXT("ChatDot%d"),i),94+16*i,234,8,8,White);
    auto Window=[&](const TCHAR* Name,const TCHAR* Caption,const TCHAR* Close)
    {
        C=Desktop;
        C=Layer(Name,194,66,722,498);
        auto Part=[&](const TCHAR* Suffix){return FString(Name)+Suffix;};
        Rect(*Part(TEXT("Shadow")),8,10,722,498,FLinearColor(0,0,.03,.32));
        Rect(*Part(TEXT("Frame")),0,0,722,498,Blue);
        Rect(*Part(TEXT("Edge")),1,1,720,4,FLinearColor(.16,.42,1));
        Label(*Part(TEXT("Title")),Caption,22,10,570,24,White,TEXT("Bold"));
        Rect(*Part(TEXT("Page")),6,58,710,434,White);
        Rect(*Part(TEXT("Rim")),666,8,44,42,White);
        MakeButton(Close,668,10,40,38,Red);
        Label(*Part(TEXT("X")),TEXT("X"),668,10,40,22,White,TEXT("Bold"))->SetJustification(ETextJustify::Center);
    };
    Window(TEXT("ChatWindow"),TEXT("Chat"),TEXT("CloseChat"));
    Rect(TEXT("ChatHeader"),6,58,710,68,Paper);
    Label(TEXT("ChatStatus"),TEXT("Not signed in"),6,68,710,26,Ink,TEXT("Bold"))->SetJustification(ETextJustify::Center);
    auto* QR=Tree->ConstructWidget<UImage>(UImage::StaticClass(),TEXT("ChatLoginQR"));
    QR->bIsVariable=true;
    QR->SetBrushFromTexture(StudyChatQR());
    QR->SetVisibility(ESlateVisibility::HitTestInvisible);
    Place(C,QR,216,126,290,290);
    Label(TEXT("ChatPrompt"),TEXT("Scan the QR code with your phone to sign in."),6,421,710,21,Navy)->SetJustification(ETextJustify::Center);
    C=Desktop;
    C=Layer(TEXT("MailWindow"),162,28,782,568);
    auto* Mail=C;
    const FLinearColor Chrome(.86,.84,.76),Rule(.47,.51,.58),Muted(.095,.14,.22);
    Rect(TEXT("MailShadow"),7,8,782,568,FLinearColor(0,0,.02,.31));
    Rect(TEXT("MailFrame"),0,0,782,568,Blue);
    Rect(TEXT("MailHighlight"),2,2,778,4,FLinearColor(.14,.4,1));
    Rect(TEXT("MailRim"),727,9,44,41,White);
    MakeButton(TEXT("CloseMail"),729,11,40,37,Red);
    Label(TEXT("MailX"),TEXT("X"),729,10,40,22,White,TEXT("Bold"))->SetJustification(ETextJustify::Center);
    Label(TEXT("MailTitle"),TEXT("Mail Express  -  User 01"),19,10,670,23,White,TEXT("Bold"));
    Rect(TEXT("MailBase"),6,58,770,504,Chrome);
    Rect(TEXT("MailboxEdge"),12,64,758,457,Rule);
    Rect(TEXT("Folders"),14,66,168,453,FLinearColor(.94,.96,1));
    Rect(TEXT("FolderBar"),14,66,168,42,Paper);
    Label(TEXT("FolderTitle"),TEXT("Folders"),24,72,154,18,Navy,TEXT("Bold"));
    Rect(TEXT("ReadingPane"),185,66,583,453,White);
    Rect(TEXT("ColumnBar"),185,66,583,42,Chrome);
    Label(TEXT("FromHeader"),TEXT("From"),227,72,119,18,Ink);
    Rect(TEXT("ColumnSplit"),418,71,2,30,Rule);
    Label(TEXT("SubjectHeader"),TEXT("Subject"),435,72,319,18,Ink);
    const TCHAR* Folders[]={TEXT("Inbox"),TEXT("Drafts"),TEXT("Sent"),TEXT("Trash")};
    for(int i=0;i<4;++i)
    {
        const FString Name=Folders[i];
        int Y=110+i*48;
        auto* Btn=MakeButton(*(Name+TEXT("Folder")),15,Y,166,46,FLinearColor::Transparent);
        auto FolderStyle=Btn->GetStyle();
        FolderStyle.Hovered=FSlateColorBrush(FLinearColor(.41,.65,1,.5));
        Btn->SetStyle(FolderStyle);
        C=Layer(*(Name+TEXT("Selection")),15,Y,166,46,i==0);
        Rect(*(Name+TEXT("Tint")),0,0,166,46,FLinearColor(.49,.69,1));
        C=Mail;
        Rect(*(Name+TEXT("Tab")),26,Y+12,14,7,FLinearColor(.71,.36,.04));
        Rect(*(Name+TEXT("Outline")),26,Y+16,26,18,FLinearColor(.71,.36,.04));
        Rect(*(Name+TEXT("Icon")),28,Y+18,22,14,Gold);
        Label(*(Name+TEXT("Label")),Folders[i],61,Y+7,118,18,Ink,i?TEXT("Regular"):TEXT("Bold"));
    }
    Label(TEXT("MailStatus"),TEXT("Connected"),622,525,145,16,Muted)->SetJustification(ETextJustify::Right);
    Label(TEXT("EmptyFolder"),TEXT("This folder is empty."),196,244,560,19,Muted)->SetJustification(ETextJustify::Center);
    C=Layer(TEXT("InboxPane"),185,108,583,452);
    C->SetVisibility(ESlateVisibility::Visible);
    auto* Inbox=C;
    Rect(TEXT("InboxPaper"),0,0,583,411,White);
    Label(TEXT("MsgCount"),TEXT("1 message"),4,417,240,16,Muted);
    auto* Row=MakeButton(TEXT("BirthdayButton"),0,0,583,55,Paper);
    auto Style=Row->GetStyle();
    Style.Hovered=FSlateColorBrush(FLinearColor(.5,.74,1));
    Row->SetStyle(Style);
    Label(TEXT("Sender"),TEXT("Kiwi University"),42,12,190,18,Ink,TEXT("Bold"));
    Label(TEXT("Subject"),TEXT("Happy Birthday!"),250,6,320,25,Ink,TEXT("Bold"));
    Rect(TEXT("RowEdge"),0,55,583,2,Rule);
    C=Layer(TEXT("UnreadMark"),12,20,15,15,true);
    Rect(TEXT("UnreadDot"),0,0,15,15,Blue);
    C=Inbox;
    C=Layer(TEXT("BirthdayLetter"),0,60,583,351);
    Rect(TEXT("MessageHead"),0,0,583,92,FLinearColor(.92,.94,.98));
    Label(TEXT("MessageFrom"),TEXT("From:"),16,10,86,17,Muted);
    Label(TEXT("Address"),TEXT("no-reply@kiwi.edu"),94,9,330,17,Ink,TEXT("Bold"));
    Label(TEXT("MessageTo"),TEXT("To:"),16,49,85,17,Muted);
    Label(TEXT("Recipient"),TEXT("User 01 <user01@mail.com>"),94,49,420,17,Ink);
    Label(TEXT("BirthdayDate"),TEXT(""),419,9,149,18,Navy,TEXT("Bold"))->SetJustification(ETextJustify::Right);
    Label(TEXT("BirthdayDateFormat"),TEXT("mm/dd/yy"),419,43,149,16,Muted)->SetJustification(ETextJustify::Right);
    Rect(TEXT("LetterRule"),0,92,583,2,Rule);
    Label(TEXT("Greeting"),TEXT("Happy 18th Birthday!"),24,100,540,30,Ink,TEXT("Bold"));
    Label(TEXT("BirthdayWish"),TEXT("You're 18 today! We hope you get to"),24,161,540,18,Ink);
    Label(TEXT("WishEnd"),TEXT("celebrate with friends after class."),24,195,540,18,Ink);
    Label(TEXT("Signature"),TEXT("Kiwi University Student Services"),24,248,540,17,Navy,TEXT("Bold"));
    Rect(TEXT("NoticeRule"),24,294,535,2,Paper);
    Label(TEXT("AutoNotice"),TEXT("Automated message. Please do not reply."),24,305,540,15,Muted);
    C=Desktop;
    Rect(TEXT("Taskbar"),0,626,960,94,Blue);
    Rect(TEXT("TaskbarEdge"),0,626,960,5,FLinearColor(.13,.4,1));

    C=CRT;
    MakeButton(TEXT("ExitButton"),23,642,262,63,FLinearColor(.005,.042,.39));
    Rect(TEXT("PowerRim"),31,648,50,50,White);
    Rect(TEXT("PowerRed"),34,651,44,44,FLinearColor(.87,.044,.01));
    Label(TEXT("PowerSymbol"),TEXT("O"),42,653,40,25,White,TEXT("Bold"));
    Rect(TEXT("SwitchCut"),49,653,13,18,FLinearColor(.87,.044,.01));
    Rect(TEXT("SwitchLine"),53,654,5,15,White);
    Label(TEXT("Back"),TEXT("Back  (Esc)"),100,653,180,22,White);
    Tree->ForEachWidget([W](UWidget* Widget){W->WidgetVariableNameToGuidMap.FindOrAdd(Widget->GetFName(),FGuid::NewGuid());});
}

static UWidgetBlueprint* StudyLoginWidget()
{
    auto* Safe=LoadClass<AActor>(nullptr,TEXT("/Game/Gameplay/CodeSafe/BP_CodeSafe.BP_CodeSafe_C"));
    auto* Library=LoadClass<UObject>(nullptr,TEXT("/Script/RE01.StudyBirthday"));
    if(!Safe || !Library)return nullptr;
    auto* W=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_StudyLogin"),UUserWidget::StaticClass(),true,TEXT("/Game/Props/StudyPC/")));
    StudyLoginLayout(W);
    Var(W,TEXT("MoveInput"),UEdGraphSchema_K2::PC_String,TEXT(""));
    Var(W,TEXT("MateMove"),UEdGraphSchema_K2::PC_String,TEXT("e1f1"));
    Var(W,TEXT("bAuthenticated"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    auto* Edit=Function(W,TEXT("TypeMove"));
    FEdGraphPinType String;String.PinCategory=UEdGraphSchema_K2::PC_String;
    FGraph{W,Edit}.Entry()->CreateUserDefinedPin(TEXT("Letter"),String,EGPD_Output);
    auto* Show=Function(W,TEXT("RefreshMove"));
    auto* Back=Function(W,TEXT("EraseCharacter"));
    auto* Submit=Function(W,TEXT("VerifyMove"));
    auto* Quit=Function(W,TEXT("LeaveScreen"));
    auto* EventsGraph=Events(W);
    if(!Compile(W))return nullptr;
    auto* Keys=Function(W,TEXT("OnKeyDown"),UUserWidget::StaticClass()->FindFunctionByName(TEXT("OnKeyDown")));
    // Once solved the same widget stays unlocked when the player returns.
    auto Start=[](FGraph& B)
    {
        auto* Gate=B.Branch(370,0);Exec(B.Entry(),Gate);
        Wire(B.Get(TEXT("bAuthenticated"),40,190),TEXT("bAuthenticated"),Gate,TEXT("Condition"));
        return Pin(Gate,TEXT("else"));
    };
    {
        FGraph B{W,Show};
        auto* Code=B.Get(TEXT("MoveInput"),280,310);
        auto* Empty=B.Call(UKismetStringLibrary::StaticClass(),TEXT("EqualEqual_StrStr"),580,280);
        Wire(Code,TEXT("MoveInput"),Empty,TEXT("A"));
        auto* Gate=B.Branch(890,0);Exec(B.Entry(),Gate);Wire(Empty,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        SafeWidgetText(B,TEXT("MoveDisplay"),TEXT("_ _ _ _"),Pin(Gate,TEXT("then")),1240,0);
        auto* Label=SafeWidgetText(B,TEXT("MoveDisplay"),TEXT(""),Pin(Gate,TEXT("else")),1240,430);
        auto* TextValue=B.Call(UKismetTextLibrary::StaticClass(),TEXT("Conv_StringToText"),870,670);
        Wire(Code,TEXT("MoveInput"),TextValue,TEXT("InString"));Wire(TextValue,TEXT("ReturnValue"),Label,TEXT("InText"));
    }
    for(bool Erase:{false,true})
    {
        FGraph B{W,Erase?Back:Edit};
        auto* From=Start(B);
        auto* Code=B.Get(TEXT("MoveInput"),400,450);
        auto* Len=B.Call(UKismetStringLibrary::StaticClass(),TEXT("Len"),640,280);
        Wire(Code,TEXT("MoveInput"),Len,TEXT("S"));
        auto* Allowed=B.Call(UKismetMathLibrary::StaticClass(),Erase?TEXT("Greater_IntInt"):TEXT("Less_IntInt"),920,280);
        Wire(Len,TEXT("ReturnValue"),Allowed,TEXT("A"));Value(Allowed,TEXT("B"),Erase?TEXT("0"):TEXT("4"));
        auto* Gate=B.Branch(1210,0);Link(From,Pin(Gate,TEXT("execute")));Wire(Allowed,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        auto* NewCode=B.Call(UKismetStringLibrary::StaticClass(),Erase?TEXT("LeftChop"):TEXT("Concat_StrStr"),1400,440);
        Wire(Code,TEXT("MoveInput"),NewCode,Erase?TEXT("SourceString"):TEXT("A"));
        if(Erase)Value(NewCode,TEXT("Count"),TEXT("1"));
        else Wire(B.Entry(),TEXT("Letter"),NewCode,TEXT("B"));
        auto* Set=B.Set(TEXT("MoveInput"),1700,0);Exec(Gate,Set);Wire(NewCode,TEXT("ReturnValue"),Set,TEXT("MoveInput"));
        auto* Update=B.SelfCall(TEXT("RefreshMove"),1980,0);Exec(Set,Update);
        SafeWidgetText(B,TEXT("Feedback"),TEXT(""),Pin(Update,TEXT("then")),2260,0);
    }
    {
        FGraph B{W,Submit};
        auto* Match=B.Call(UKismetStringLibrary::StaticClass(),TEXT("EqualEqual_StriStri"),720,300);
        Wire(B.Get(TEXT("MoveInput"),400,330),TEXT("MoveInput"),Match,TEXT("A"));
        Wire(B.Get(TEXT("MateMove"),400,515),TEXT("MateMove"),Match,TEXT("B"));
        auto* Gate=B.Branch(1000,0);Link(Start(B),Pin(Gate,TEXT("execute")));Wire(Match,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        auto* Unlock=B.Set(TEXT("bAuthenticated"),1280,0);Exec(Gate,Unlock);Value(Unlock,TEXT("bAuthenticated"),TEXT("true"));
        // The placed safe owns the session code. Reopening the PC never rolls a new one.
        auto* Find=B.Call(UGameplayStatics::StaticClass(),TEXT("GetActorOfClass"),1610,0);Exec(Unlock,Find);
        Schema()->TrySetDefaultObject(*Pin(Find,TEXT("ActorClass")),Safe);Find->PinDefaultValueChanged(Pin(Find,TEXT("ActorClass")));
        auto* Ref=PureCast(B,Safe,Pin(Find,TEXT("ReturnValue")),1920,380);
        auto* Read=B.Get(TEXT("CorrectCode"),2240,380,Safe);Link(Ref->GetCastResultPin(),Pin(Read,TEXT("self")));
        auto* Display=B.Call(Library,TEXT("BirthdayStamp"),2530,380);
        Wire(Read,TEXT("CorrectCode"),Display,TEXT("Code"));
        auto* Write=SafeWidgetText(B,TEXT("BirthdayDate"),TEXT(""),Pin(Find,TEXT("then")),2810,0);
        Wire(Display,TEXT("ReturnValue"),Write,TEXT("InText"));
        auto* Reveal=B.Call(UWidget::StaticClass(),TEXT("SetVisibility"),3150,0);Exec(Write,Reveal);
        Wire(B.Get(TEXT("Desktop"),3120,230),TEXT("Desktop"),Reveal,TEXT("self"));
        Value(Reveal,TEXT("InVisibility"),TEXT("Visible"));
        auto* Clear=B.Set(TEXT("MoveInput"),1280,620);Wire(Gate,TEXT("else"),Clear,TEXT("execute"));Value(Clear,TEXT("MoveInput"),TEXT(""));
        auto* Update=B.SelfCall(TEXT("RefreshMove"),1590,620);Exec(Clear,Update);
        SafeWidgetText(B,TEXT("Feedback"),TEXT("Incorrect password. Try again."),Pin(Update,TEXT("then")),1900,620);
    }
    {
        FGraph B{W,Quit};
        auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),450,450);
        auto* Cursor=B.Set(TEXT("bShowMouseCursor"),450,0,APlayerController::StaticClass());Exec(B.Entry(),Cursor);
        Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self"));Value(Cursor,TEXT("bShowMouseCursor"),TEXT("false"));
        auto* Mode=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_GameOnly"),740,0);Exec(Cursor,Mode);
        Wire(PC,TEXT("ReturnValue"),Mode,TEXT("PlayerController"));Value(Mode,TEXT("bFlushInput"),TEXT("true"));
        auto* Resume=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),1050,0);Exec(Mode,Resume);Value(Resume,TEXT("bPaused"),TEXT("false"));
        Exec(Resume,B.Call(UWidget::StaticClass(),TEXT("RemoveFromParent"),1350,0));
    }
    {
        FGraph E{W,EventsGraph};
        int EventY=0;
        auto Clicked=[&](const TCHAR* Name)
        {
            EventY+=320;
            auto* Click=E.Add<UK2Node_ComponentBoundEvent>(0,EventY);
            Click->InitializeComponentBoundEventParams(FindFProperty<FObjectProperty>(W->SkeletonGeneratedClass,Name),
                FindFProperty<FMulticastDelegateProperty>(UButton::StaticClass(),TEXT("OnClicked")));
            Click->AllocateDefaultPins();
            return Click;
        };
        auto SetVisible=[&](UEdGraphNode* From,const TCHAR* Name,const TCHAR* State)
        {
            int X=From->NodePosX+400;
            auto* Change=E.Call(UWidget::StaticClass(),TEXT("SetVisibility"),X,EventY);
            Exec(From,Change);
            Wire(E.Get(Name,X,EventY+190),Name,Change,TEXT("self"));
            Value(Change,TEXT("InVisibility"),State);
            return Change;
        };
        auto* Verify=Clicked(TEXT("VerifyButton"));
        Exec(Verify,E.SelfCall(TEXT("VerifyMove"),420,EventY));
        auto* Leave=Clicked(TEXT("ExitButton"));
        Exec(Leave,E.SelfCall(TEXT("LeaveScreen"),420,EventY));
        auto* Mail=SetVisible(Clicked(TEXT("MailButton")),TEXT("ChatWindow"),TEXT("Collapsed"));
        SetVisible(Mail,TEXT("MailWindow"),TEXT("Visible"));
        auto* Chat=SetVisible(Clicked(TEXT("ChatButton")),TEXT("MailWindow"),TEXT("Collapsed"));
        SetVisible(Chat,TEXT("ChatWindow"),TEXT("Visible"));
        SetVisible(Clicked(TEXT("CloseMail")),TEXT("MailWindow"),TEXT("Collapsed"));
        SetVisible(Clicked(TEXT("CloseChat")),TEXT("ChatWindow"),TEXT("Collapsed"));
        for(const TCHAR* Folder:{TEXT("Inbox"),TEXT("Drafts"),TEXT("Sent"),TEXT("Trash")})
        {
            const FString Name=Folder;
            UEdGraphNode* Tail=SetVisible(Clicked(*(Name+TEXT("Folder"))),TEXT("InboxPane"),
                Name==TEXT("Inbox")?TEXT("Visible"):TEXT("Collapsed"));
            for(const TCHAR* Item:{TEXT("Inbox"),TEXT("Drafts"),TEXT("Sent"),TEXT("Trash")})
                Tail=SetVisible(Tail,*(FString(Item)+TEXT("Selection")),Name==Item?TEXT("HitTestInvisible"):TEXT("Collapsed"));
        }
        auto* Read=SetVisible(Clicked(TEXT("BirthdayButton")),TEXT("UnreadBadge"),TEXT("Collapsed"));
        auto* Mark=SetVisible(Read,TEXT("UnreadMark"),TEXT("Collapsed"));
        SetVisible(Mark,TEXT("BirthdayLetter"),TEXT("HitTestInvisible"));
        FGraph B{W,Keys};
        auto* Result=MenuKeyResult(B);
        auto* Key=B.Call(UKismetInputLibrary::StaticClass(),TEXT("GetKey"),0,600);
        Wire(B.Entry(),TEXT("InKeyEvent"),Key,TEXT("Input"));
        auto* Repeat=B.Call(UKismetInputLibrary::StaticClass(),TEXT("InputEvent_IsRepeat"),0,200);
        Wire(B.Entry(),TEXT("InKeyEvent"),Repeat,TEXT("Input"));
        auto* Once=B.Branch(400,0);Exec(B.Entry(),Once);Wire(Repeat,TEXT("ReturnValue"),Once,TEXT("Condition"));Exec(Once,Result);
        UEdGraphPin* Tail=Pin(Once,TEXT("else"));int Y=350;
        auto Bind=[&](FString Name,const TCHAR* Action,FString Letter=TEXT(""),FString Alias=TEXT(""))
        {
            auto* Match=MenuIsKey(B,Pin(Key,TEXT("ReturnValue")),*Name,Y);
            if(!Alias.IsEmpty())
            {
                auto* Or=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),660,Y);
                Link(Match,Pin(Or,TEXT("A")));
                Link(MenuIsKey(B,Pin(Key,TEXT("ReturnValue")),*Alias,Y+150),Pin(Or,TEXT("B")));
                Match=Pin(Or,TEXT("ReturnValue"));
            }
            auto* Gate=B.Branch(980,Y);Link(Tail,Pin(Gate,TEXT("execute")));Link(Match,Pin(Gate,TEXT("Condition")));
            auto* ActionNode=B.SelfCall(Action,1330,Y);Exec(Gate,ActionNode);
            if(!Letter.IsEmpty())Value(ActionNode,TEXT("Letter"),Letter);
            Exec(ActionNode,Result);Tail=Pin(Gate,TEXT("else"));Y+=350;
        };
        Bind(TEXT("Escape"),TEXT("LeaveScreen"),TEXT(""),TEXT("Tilde"));
        Bind(TEXT("Enter"),TEXT("VerifyMove"));
        Bind(TEXT("BackSpace"),TEXT("EraseCharacter"));
        const TCHAR* Numbers[]={TEXT("One"),TEXT("Two"),TEXT("Three"),TEXT("Four"),TEXT("Five"),TEXT("Six"),TEXT("Seven"),TEXT("Eight")};
        for(int i=0;i<8;i++)
        {
            FString File=FString::Chr('A'+i);
            Bind(File,TEXT("TypeMove"),File.ToLower());
            Bind(Numbers[i],TEXT("TypeMove"),FString::FromInt(i+1),FString(TEXT("NumPad"))+Numbers[i]);
        }
        Link(Tail,Pin(Result,TEXT("execute")));
    }
    if(!BindEnterFeedback(W,true))return nullptr;
    W->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true);
    return W;
}

static void StudyOpenLogin(FGraph& B,UClass* Widget)
{
    auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),530,830);
    auto* Ref=B.Get(TEXT("LoginScreen"),100,270);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),390,270);
    Wire(Ref,TEXT("LoginScreen"),Valid,TEXT("Object"));
    auto* Gate=B.Branch(670,0);Exec(B.Entry(),Gate);Wire(Valid,TEXT("ReturnValue"),Gate,TEXT("Condition"));
    auto* Create=B.Add<UK2Node_CreateWidget>(950,380);Create->AllocateDefaultPins();
    Schema()->TrySetDefaultObject(*Create->GetClassPin(),Widget);Create->PinDefaultValueChanged(Create->GetClassPin());
    Wire(Gate,TEXT("else"),Create,TEXT("execute"));Link(Pin(PC,TEXT("ReturnValue")),Create->GetOwningPlayerPin());
    auto* Set=B.Set(TEXT("LoginScreen"),1340,380);Exec(Create,Set);Link(Create->GetResultPin(),Pin(Set,TEXT("LoginScreen")));
    auto* Add=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),1620,0);Exec(Gate,Add);Exec(Set,Add);
    auto* Screen=B.Get(TEXT("LoginScreen"),1650,420);Wire(Screen,TEXT("LoginScreen"),Add,TEXT("self"));Value(Add,TEXT("ZOrder"),TEXT("250"));
    auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),1930,0);Exec(Add,Pause);Value(Pause,TEXT("bPaused"),TEXT("true"));
    auto* Mode=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_UIOnlyEx"),2250,0);Exec(Pause,Mode);
    Wire(PC,TEXT("ReturnValue"),Mode,TEXT("PlayerController"));Wire(Screen,TEXT("LoginScreen"),Mode,TEXT("InWidgetToFocus"));Value(Mode,TEXT("bFlushInput"),TEXT("true"));
    auto* Cursor=B.Set(TEXT("bShowMouseCursor"),2590,0,APlayerController::StaticClass());Exec(Mode,Cursor);
    Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self"));Value(Cursor,TEXT("bShowMouseCursor"),TEXT("true"));
}

static int32 BuildStudyLogin()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/StudyPC/BP_StudyComputer.BP_StudyComputer"));
    if(!BP || FBlueprintEditorUtils::FindNewVariableIndex(BP,TEXT("bPowerRestored"))==INDEX_NONE)return 1;
    auto* W=StudyLoginWidget();if(!W)return 2;
    if(FBlueprintEditorUtils::FindNewVariableIndex(BP,TEXT("LoginScreen"))!=INDEX_NONE)
        return Compile(BP)&&Save(W)?0:3;
    Var(BP,TEXT("LoginScreen"),UEdGraphSchema_K2::PC_Object,TEXT(""),UUserWidget::StaticClass());
    auto* Open=Function(BP,TEXT("ShowStudyLogin"));
    if(!Compile(BP))return 4;
    FGraph Login{BP,Open};StudyOpenLogin(Login,W->GeneratedClass);
    FGraph B{BP,BP->UbergraphPages[0].Get()};
    UK2Node_CreateWidget* Notice=nullptr;
    UK2Node_CallFunction* Wait=nullptr;
    for(UEdGraphNode* N:B.Graph->Nodes)
    {
        if(auto* C=Cast<UK2Node_CreateWidget>(N);C && C->GetClassPin()->DefaultObject && C->GetClassPin()->DefaultObject->GetName()==TEXT("WBP_NoPower_C"))Notice=C;
        if(auto* D=Cast<UK2Node_CallFunction>(N);D && D->FunctionReference.GetMemberName()==TEXT("Delay") &&
           FMath::IsNearlyEqual(FCString::Atof(*Pin(D,TEXT("Duration"))->DefaultValue),2.55f))Wait=D;
    }
    if(!Notice || !Wait || Pin(Notice,TEXT("execute"))->LinkedTo.Num()!=1)return 5;
    // Retire only the isolated "Power on" toast, leaving the unpowered camera and HUD path intact.
    auto* Power=Cast<UK2Node_IfThenElse>(Pin(Notice,TEXT("execute"))->LinkedTo[0]->GetOwningNode());
    if(!Power || Pin(Power,TEXT("then"))->LinkedTo.Num()!=1)return 6;
    TSet<UEdGraphNode*> Toast;
    TArray<UEdGraphNode*> Pending{Pin(Power,TEXT("then"))->LinkedTo[0]->GetOwningNode()};
    bool FoundToast=false;
    while(!Pending.IsEmpty())
    {
        auto* N=Pending.Pop();
        if(N==Power || Toast.Contains(N))continue;
        if(!N->NodeComment.IsEmpty() || Toast.Num()>24)return 7;
        Toast.Add(N);
        for(auto* P:N->Pins)
        {
            FoundToast|=P->DefaultTextValue.ToString()==TEXT("Power on");
            for(auto* Other:P->LinkedTo)Pending.Add(Other->GetOwningNode());
        }
    }
    if(!FoundToast)return 8;
    for(auto* N:Toast)N->DestroyNode();
    auto* Reset=B.Set(TEXT("bCheckingPower"),Power->NodePosX+350,Power->NodePosY);Exec(Power,Reset);Value(Reset,TEXT("bCheckingPower"),TEXT("false"));

    auto* Input=Pin(Wait,TEXT("execute"));
    if(Input->LinkedTo.Num()!=1 || Pin(Wait,TEXT("then"))->LinkedTo.Num()!=1)return 9;
    auto* Push=Input->LinkedTo[0];auto* Pull=Pin(Wait,TEXT("then"))->LinkedTo[0];Push->BreakLinkTo(Input);
    int X=Wait->NodePosX,Y=Wait->NodePosY+1000;
    auto* Gate=B.Branch(X-350,Y);Link(Push,Pin(Gate,TEXT("execute")));Link(Pin(Gate,TEXT("else")),Input);
    Wire(B.Get(TEXT("bPowerRestored"),X-680,Y+200),TEXT("bPowerRestored"),Gate,TEXT("Condition"));
    auto* Arrival=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),X,Y);Exec(Gate,Arrival);Value(Arrival,TEXT("Duration"),TEXT("0.58"));
    auto* Show=B.SelfCall(TEXT("ShowStudyLogin"),X+340,Y);Exec(Arrival,Show);
    // Game time is frozen inside ShowStudyLogin until LeaveScreen returns control.
    auto* Resume=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),X+680,Y);Exec(Show,Resume);Value(Resume,TEXT("Duration"),TEXT("0.10"));
    Link(Pin(Resume,TEXT("then")),Pull);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP)&&Save(W)&&Save(BP)?0:10;
}
