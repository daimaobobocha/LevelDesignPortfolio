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
        Btn->SetBackgroundColor(White);Place(C,Btn,X,Y,Width,Height);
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
    Rect(TEXT("Shadow"),177,183,634,350,FLinearColor(0,0,.035,.23));
    Rect(TEXT("Document"),164,169,632,350,Blue);
    Rect(TEXT("Highlight"),165,169,630,5,FLinearColor(.17,.46,1));
    Label(TEXT("Filename"),TEXT("Safe code - Notepad"),187,178,590,24,White,TEXT("Bold"));
    Rect(TEXT("MenuBar"),171,229,618,49,FLinearColor(.87,.85,.75));
    Label(TEXT("Menus"),TEXT("File     Edit     Format     View     Help"),193,236,586,20,Ink);
    Rect(TEXT("Page"),171,278,618,234,White);
    auto* Code=Label(TEXT("SafeCode"),TEXT(""),184,327,592,79,Ink,TEXT("Bold"));
    Code->SetJustification(ETextJustify::Center);
    Rect(TEXT("Taskbar"),0,626,960,94,Blue);
    Rect(TEXT("TaskbarEdge"),0,626,960,5,FLinearColor(.13,.4,1));
    Label(TEXT("RunningApp"),TEXT("Safe code - Notepad"),620,653,321,21,White);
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
    if(!Safe)return nullptr;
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
        auto* Display=B.Call(UKismetTextLibrary::StaticClass(),TEXT("Conv_StringToText"),2530,380);
        Wire(Read,TEXT("CorrectCode"),Display,TEXT("InString"));
        auto* Write=SafeWidgetText(B,TEXT("SafeCode"),TEXT(""),Pin(Find,TEXT("then")),2810,0);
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
        for(int i=0;i<2;++i)
        {
            auto* Click=E.Add<UK2Node_ComponentBoundEvent>(0,i*280);
            Click->InitializeComponentBoundEventParams(FindFProperty<FObjectProperty>(W->SkeletonGeneratedClass,i?TEXT("ExitButton"):TEXT("VerifyButton")),
                FindFProperty<FMulticastDelegateProperty>(UButton::StaticClass(),TEXT("OnClicked")));
            Click->AllocateDefaultPins();
            Exec(Click,E.SelfCall(i?TEXT("LeaveScreen"):TEXT("VerifyMove"),420,i*280));
        }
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
    if(!Compile(W))return nullptr;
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
