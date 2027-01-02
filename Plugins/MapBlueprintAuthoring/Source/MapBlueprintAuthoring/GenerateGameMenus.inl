// Offline authoring only: the resulting menus use stock Actor/UserWidget Blueprints.
static UEdGraph* MenuFunction(UBlueprint* BP,const TCHAR* Name,UFunction* Signature=nullptr)
{
    for(UEdGraph* G:BP->FunctionGraphs)
    {
        if(G->GetFName()!=Name) continue;
        TArray<UEdGraphNode*> Old;
        for(UEdGraphNode* N:G->Nodes)
            if(!Cast<UK2Node_FunctionEntry>(N) && !Cast<UK2Node_FunctionResult>(N)) Old.Add(N);
        for(UEdGraphNode* N:Old) N->DestroyNode();
        return G;
    }
    return Function(BP,Name,Signature);
}

static UK2Node_FunctionResult* MenuKeyResult(FGraph& B)
{
    for(UEdGraphNode* N:B.Graph->Nodes)
        if(auto* R=Cast<UK2Node_FunctionResult>(N))
        {
            R->NodePosX=2200;
            auto* H=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("Handled"),1900,800);
            Wire(H,TEXT("ReturnValue"),R,TEXT("ReturnValue"));
            return R;
        }
    checkNoEntry(); return nullptr;
}

static UEdGraphPin* MenuIsKey(FGraph& B,UEdGraphPin* Key,const TCHAR* Name,int Y)
{
    auto* Eq=B.Call(UKismetInputLibrary::StaticClass(),TEXT("EqualEqual_KeyKey"),300,Y);
    Link(Key,Pin(Eq,TEXT("A"))); Value(Eq,TEXT("B"),Name); return Pin(Eq,TEXT("ReturnValue"));
}

static void MenuKeyGraph(UWidgetBlueprint* BP,UEdGraph* Graph,bool bMap)
{
    FGraph B{BP,Graph}; auto* Result=MenuKeyResult(B);
    auto* Key=B.Call(UKismetInputLibrary::StaticClass(),TEXT("GetKey"),0,400);
    Wire(B.Entry(),TEXT("InKeyEvent"),Key,TEXT("Input"));
    auto* Repeat=B.Call(UKismetInputLibrary::StaticClass(),TEXT("InputEvent_IsRepeat"),0,200);
    Wire(B.Entry(),TEXT("InKeyEvent"),Repeat,TEXT("Input"));
    auto* Once=B.Branch(300,0); Exec(B.Entry(),Once); Wire(Repeat,TEXT("ReturnValue"),Once,TEXT("Condition"));
    Wire(Once,TEXT("then"),Result,TEXT("execute"));
    auto* Keys=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),650,400);
    Link(MenuIsKey(B,Pin(Key,TEXT("ReturnValue")),TEXT("Escape"),400),Pin(Keys,TEXT("A")));
    Link(MenuIsKey(B,Pin(Key,TEXT("ReturnValue")),TEXT("Tilde"),580),Pin(Keys,TEXT("B")));
    auto* IsPause=B.Branch(900,0); Wire(Once,TEXT("else"),IsPause,TEXT("execute")); Wire(Keys,TEXT("ReturnValue"),IsPause,TEXT("Condition"));
    auto* Pause=B.SelfCall(bMap?TEXT("PauseFromMap"):TEXT("HandlePauseShortcut"),1200,0);
    Wire(IsPause,TEXT("then"),Pause,TEXT("execute")); Exec(Pause,Result);
    UEdGraphPin* PrimaryKey=MenuIsKey(B,Pin(Key,TEXT("ReturnValue")),bMap?TEXT("M"):TEXT("Enter"),800);
    if(!bMap)
    {
        auto* PrimaryKeys=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),650,800);
        Link(PrimaryKey,Pin(PrimaryKeys,TEXT("A")));
        Link(MenuIsKey(B,Pin(Key,TEXT("ReturnValue")),TEXT("SpaceBar"),1000),Pin(PrimaryKeys,TEXT("B")));
        PrimaryKey=Pin(PrimaryKeys,TEXT("ReturnValue"));
    }
    auto* IsPrimary=B.Branch(1200,350); Wire(IsPause,TEXT("else"),IsPrimary,TEXT("execute")); Link(PrimaryKey,Pin(IsPrimary,TEXT("Condition")));
    auto* Primary=B.SelfCall(bMap?TEXT("CloseMap"):TEXT("ResumeGame"),1500,350);
    Wire(IsPrimary,TEXT("then"),Primary,TEXT("execute")); Exec(Primary,Result);
    Wire(IsPrimary,TEXT("else"),Result,TEXT("execute"));
}

static void GameMenuLayout(UWidgetBlueprint* BP)
{
    if(BP->WidgetTree) BP->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(BP,TEXT("WidgetTree"),RF_Transactional); BP->WidgetTree=Tree;
    auto* Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Root")); Tree->RootWidget=Root;
    auto* Back=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("Backdrop")); Back->SetBrushColor(FLinearColor(.009,.015,.021,1));
    auto* BackSlot=Place(Root,Back,0,0,0,0); BackSlot->SetAnchors(FAnchors(0,0,1,1)); BackSlot->SetOffsets(FMargin(0));
    auto* Scale=Tree->ConstructWidget<UScaleBox>(UScaleBox::StaticClass(),TEXT("ResponsiveScale")); Scale->SetStretch(EStretch::ScaleToFit);
    auto* ScaleSlot=Place(Root,Scale,0,0,0,0); ScaleSlot->SetAnchors(FAnchors(0,0,1,1)); ScaleSlot->SetOffsets(FMargin(0));
    auto* Frame=Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass(),TEXT("Frame")); Frame->SetWidthOverride(1280); Frame->SetHeightOverride(900); Scale->AddChild(Frame);
    auto* Canvas=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Layout")); Frame->AddChild(Canvas);
    auto Center=[&](const TCHAR* Name,const TCHAR* Label,int Size,float Y,float H,FLinearColor Color)
    {
        auto* T=Text(Tree,Name,Label,Size,Color); T->SetJustification(ETextJustify::Center); T->bIsVariable=true;
        Place(Canvas,T,320,Y,640,H); return T;
    };
    Center(TEXT("Eyebrow"),TEXT("RESIDENCE / EXPLORATION"),16,190,30,FLinearColor(.25,.66,.6,1));
    Center(TEXT("MenuTitle"),TEXT("RE01"),68,242,112,FLinearColor(.88,.93,.94,1));
    Center(TEXT("MenuSubtitle"),TEXT("Explore the house."),21,365,44,FLinearColor(.5,.64,.68,1));
    auto* Rule=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("Accent")); Rule->SetBrushColor(FLinearColor(.1,.6,.48,1)); Place(Canvas,Rule,608,435,64,3);
    auto* Primary=Button(Tree,TEXT("PrimaryButton"),TEXT("Start Game")); Primary->SetBackgroundColor(FLinearColor(.09,.35,.29,1));
    auto* PrimaryLabel=CastChecked<UTextBlock>(Primary->GetChildAt(0)); PrimaryLabel->bIsVariable=true;
    PrimaryLabel->SetFont(FSlateFontInfo(LoadObject<UObject>(nullptr,TEXT("/Engine/EngineFonts/Roboto.Roboto")),26,TEXT("Regular")));
    Place(Canvas,Primary,420,480,440,76);
    auto* Quit=Button(Tree,TEXT("QuitButton"),TEXT("Quit Game"));
    CastChecked<UTextBlock>(Quit->GetChildAt(0))->SetFont(FSlateFontInfo(LoadObject<UObject>(nullptr,TEXT("/Engine/EngineFonts/Roboto.Roboto")),24,TEXT("Regular")));
    Place(Canvas,Quit,420,576,440,76);
    Center(TEXT("MenuHint"),TEXT("Enter to start   ·   M for map   ·   Esc / ` to pause"),16,710,42,FLinearColor(.43,.55,.6,1));
    Tree->ForEachWidget([BP](UWidget* W) { if(!BP->WidgetVariableNameToGuidMap.Contains(W->GetFName())) BP->WidgetVariableNameToGuidMap.Add(W->GetFName(),FGuid::NewGuid()); });
}

static UWidgetBlueprint* MenuWidgetBlueprint()
{
    auto* BP=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_GameMenu"),UUserWidget::StaticClass(),true,TEXT("/Game/UI/Menu/")));
    GameMenuLayout(BP); Var(BP,TEXT("bStartMenu"),UEdGraphSchema_K2::PC_Boolean,TEXT("true"));
    auto* Resume=Function(BP,TEXT("ResumeGame")); auto* Shortcut=Function(BP,TEXT("HandlePauseShortcut")); auto* Quit=Function(BP,TEXT("QuitGame"));
    auto* Key=Function(BP,TEXT("OnKeyDown"),UUserWidget::StaticClass()->FindFunctionByName(TEXT("OnKeyDown"))); auto* Graph=Events(BP);
    if(!Compile(BP)) return BP;
    CloseFunction(BP,Resume);
    FGraph S{BP,Shortcut}; auto* Start=S.Get(TEXT("bStartMenu"),0,200); auto* Branch=S.Branch(300,0);
    Exec(S.Entry(),Branch); Wire(Start,TEXT("bStartMenu"),Branch,TEXT("Condition"));
    auto* Continue=S.SelfCall(TEXT("ResumeGame"),600,0); Wire(Branch,TEXT("else"),Continue,TEXT("execute"));
    FGraph Q{BP,Quit}; auto* PC=Q.Call(UUserWidget::StaticClass(),TEXT("GetOwningPlayer"),0,200);
    auto* Exit=Q.Call(UKismetSystemLibrary::StaticClass(),TEXT("QuitGame"),300,0); Exec(Q.Entry(),Exit);
    Wire(PC,TEXT("ReturnValue"),Exit,TEXT("SpecificPlayer")); Value(Exit,TEXT("QuitPreference"),TEXT("Quit"));
    FGraph E{BP,Graph}; auto* Construct=E.Event(UUserWidget::StaticClass(),TEXT("Construct"),0,0);
    auto* IsStart=E.Get(TEXT("bStartMenu"),0,180); auto* Choose=E.Branch(260,0); Exec(Construct,Choose); Wire(IsStart,TEXT("bStartMenu"),Choose,TEXT("Condition"));
    const TCHAR* Names[]={TEXT("MenuTitle"),TEXT("MenuSubtitle"),TEXT("PrimaryButton_Label"),TEXT("MenuHint")};
    const TCHAR* StartText[]={TEXT("RE01"),TEXT("Explore the house."),TEXT("Start Game"),TEXT("Enter to start   ·   M for map   ·   Esc / ` to pause")};
    const TCHAR* PauseText[]={TEXT("Paused"),TEXT("Resume when you're ready."),TEXT("Resume"),TEXT("Esc / ` or Enter to resume")};
    for(int Mode=0;Mode<2;++Mode)
    {
        UEdGraphPin* ExecPin=Pin(Choose,Mode==0?TEXT("then"):TEXT("else"));
        for(int i=0;i<4;++i)
        {
            auto* Target=E.Get(Names[i],560+i*400,Mode*400+180);
            auto* Set=E.Call(UTextBlock::StaticClass(),TEXT("SetText"),560+i*400,Mode*400);
            Link(ExecPin,Pin(Set,TEXT("execute"))); Wire(Target,Names[i],Set,TEXT("self"));
            Pin(Set,TEXT("InText"))->DefaultTextValue=FText::FromString(Mode==0?StartText[i]:PauseText[i]); ExecPin=Pin(Set,TEXT("then"));
        }
    }
    const TCHAR* Buttons[]={TEXT("PrimaryButton"),TEXT("QuitButton")}; const TCHAR* Actions[]={TEXT("ResumeGame"),TEXT("QuitGame")};
    for(int i=0;i<2;++i)
    {
        auto* Event=E.Add<UK2Node_ComponentBoundEvent>(0,1000+i*250);
        Event->InitializeComponentBoundEventParams(FindFProperty<FObjectProperty>(BP->SkeletonGeneratedClass,Buttons[i]),FindFProperty<FMulticastDelegateProperty>(UButton::StaticClass(),TEXT("OnClicked")));
        Event->AllocateDefaultPins(); auto* Call=E.SelfCall(Actions[i],350,1000+i*250); Exec(Event,Call);
    }
    MenuKeyGraph(BP,Key,false); Compile(BP); BP->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true);
    return BP;
}

static void ShowGameMenu(UBlueprint* BP,UEdGraph* Graph,UWidgetBlueprint* Widget,bool bStart)
{
    FGraph B{BP,Graph}; auto* Paused=B.Call(UGameplayStatics::StaticClass(),TEXT("IsGamePaused"),0,180);
    auto* Guard=B.Branch(250,0); Exec(B.Entry(),Guard); Wire(Paused,TEXT("ReturnValue"),Guard,TEXT("Condition"));
    auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),300,350);
    auto* Create=B.Add<UK2Node_CreateWidget>(550,0); Create->AllocateDefaultPins(); Schema()->TrySetDefaultObject(*Create->GetClassPin(),Widget->GeneratedClass); Create->PinDefaultValueChanged(Create->GetClassPin());
    Wire(Guard,TEXT("else"),Create,TEXT("execute")); Link(Pin(PC,TEXT("ReturnValue")),Create->GetOwningPlayerPin());
    auto* Ref=B.Set(TEXT("MenuWidget"),900,0); Exec(Create,Ref); Link(Create->GetResultPin(),Pin(Ref,TEXT("MenuWidget")));
    auto* Mode=B.Set(TEXT("bStartMenu"),1200,0,Widget->GeneratedClass); Exec(Ref,Mode); Link(Create->GetResultPin(),Pin(Mode,TEXT("self"))); Value(Mode,TEXT("bStartMenu"),bStart?TEXT("true"):TEXT("false"));
    auto* Add=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),1500,0); Exec(Mode,Add); Link(Create->GetResultPin(),Pin(Add,TEXT("self"))); Value(Add,TEXT("ZOrder"),TEXT("200"));
    auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),1800,0); Exec(Add,Pause); Value(Pause,TEXT("bPaused"),TEXT("true"));
    auto* Input=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_UIOnlyEx"),2100,0); Exec(Pause,Input); Wire(PC,TEXT("ReturnValue"),Input,TEXT("PlayerController")); Link(Create->GetResultPin(),Pin(Input,TEXT("InWidgetToFocus"))); Value(Input,TEXT("bFlushInput"),TEXT("true"));
    auto* Cursor=B.Set(TEXT("bShowMouseCursor"),2450,0,APlayerController::StaticClass()); Exec(Input,Cursor); Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self")); Value(Cursor,TEXT("bShowMouseCursor"),TEXT("true"));
}

static UBlueprint* MenuInputBlueprint(UWidgetBlueprint* Widget)
{
    auto* BP=Blueprint(TEXT("BP_MenuInput"),AActor::StaticClass(),false,TEXT("/Game/UI/Menu/"));
    Var(BP,TEXT("MenuWidget"),UEdGraphSchema_K2::PC_Object,TEXT(""),Widget->GeneratedClass);
    auto* Start=Function(BP,TEXT("ShowStartMenu")); auto* Pause=Function(BP,TEXT("OpenPauseMenu")); auto* Toggle=Function(BP,TEXT("TogglePause")); auto* Graph=Events(BP);
    if(!Compile(BP)) return BP;
    ShowGameMenu(BP,Start,Widget,true); ShowGameMenu(BP,Pause,Widget,false);
    FGraph E{BP,Graph}; auto* Begin=E.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,0);
    auto* PC=E.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),0,200);
    auto* Enable=E.Call(AActor::StaticClass(),TEXT("EnableInput"),300,0); Exec(Begin,Enable); Wire(PC,TEXT("ReturnValue"),Enable,TEXT("PlayerController"));
    auto* Show=E.SelfCall(TEXT("ShowStartMenu"),600,0); Exec(Enable,Show);
    const FKey Keys[]={EKeys::Escape,EKeys::Tilde};
    for(int i=0;i<2;++i)
    {
        auto* Input=E.Add<UK2Node_InputKey>(0,500+i*300); Input->InputKey=Keys[i]; Input->bExecuteWhenPaused=true; Input->bConsumeInput=true; Input->AllocateDefaultPins();
        auto* Call=E.SelfCall(TEXT("TogglePause"),350,500+i*300); Link(Input->GetPressedPin(),Pin(Call,TEXT("execute")));
    }
    FGraph B{BP,Toggle}; auto* Ref=B.Get(TEXT("MenuWidget"),0,200);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),250,200); Wire(Ref,TEXT("MenuWidget"),Valid,TEXT("Object"));
    auto* Check=B.Branch(250,0); Exec(B.Entry(),Check); Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    auto* InView=B.Call(UUserWidget::StaticClass(),TEXT("IsInViewport"),550,200); Wire(Ref,TEXT("MenuWidget"),InView,TEXT("self"));
    auto* Showing=B.Branch(800,0); Wire(Check,TEXT("then"),Showing,TEXT("execute")); Wire(InView,TEXT("ReturnValue"),Showing,TEXT("Condition"));
    auto* Resume=B.Call(Widget->GeneratedClass,TEXT("HandlePauseShortcut"),1100,0); Wire(Showing,TEXT("then"),Resume,TEXT("execute")); Wire(Ref,TEXT("MenuWidget"),Resume,TEXT("self"));
    auto* Open=B.SelfCall(TEXT("OpenPauseMenu"),1100,350); Wire(Check,TEXT("else"),Open,TEXT("execute")); Wire(Showing,TEXT("else"),Open,TEXT("execute"));
    Compile(BP); return BP;
}

static bool ConnectMapToMenus(UBlueprint* Menus)
{
    auto* BP=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/Map/WBP_FullMap.WBP_FullMap")); if(!BP) return false;
    auto* Pause=MenuFunction(BP,TEXT("PauseFromMap"));
    auto* Key=MenuFunction(BP,TEXT("OnKeyDown"),UUserWidget::StaticClass()->FindFunctionByName(TEXT("OnKeyDown")));
    if(!Compile(BP)) return false;
    FGraph B{BP,Pause}; auto* Close=B.SelfCall(TEXT("CloseMap"),300,0); Exec(B.Entry(),Close);
    auto* Find=B.Call(UGameplayStatics::StaticClass(),TEXT("GetActorOfClass"),300,250);
    Schema()->TrySetDefaultObject(*Pin(Find,TEXT("ActorClass")),Menus->GeneratedClass); Find->PinDefaultValueChanged(Pin(Find,TEXT("ActorClass")));
    auto* CastMenu=PureCast(B,Menus->GeneratedClass,Pin(Find,TEXT("ReturnValue")),600,250);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),900,250); Link(CastMenu->GetCastResultPin(),Pin(Valid,TEXT("Object")));
    auto* Check=B.Branch(900,0); Exec(Close,Find); Exec(Find,Check); Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    auto* Open=B.Call(Menus->GeneratedClass,TEXT("OpenPauseMenu"),1200,0); Wire(Check,TEXT("then"),Open,TEXT("execute")); Link(CastMenu->GetCastResultPin(),Pin(Open,TEXT("self")));
    MenuKeyGraph(BP,Key,true);
    CastChecked<UTextBlock>(BP->WidgetTree->FindWidget(TEXT("MapNotes")))->SetText(FText::FromString(TEXT("M: CLOSE MAP\nESC / `: PAUSE\n\nSelect 1F or 2F\nto change floors.")));
    if(!Compile(BP)) return false;
    BP->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true); return Save(BP);
}

static int32 GenerateMenus()
{
    auto* Widget=MenuWidgetBlueprint(); if(bFailed) return 1;
    auto* Input=MenuInputBlueprint(Widget); if(bFailed) return 2;
    if(!Save(Widget) || !Save(Input) || !ConnectMapToMenus(Input)) return 3;
    auto* World=UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/LVL_LevelBuild")); if(!World) return 4;
    bool Found=false;
    for(AActor* Actor:World->PersistentLevel->Actors) if(Actor && Actor->IsA(Input->GeneratedClass)) Found=true;
    if(!Found)
    {
        FActorSpawnParameters Params; Params.Name=TEXT("GameMenus"); Params.OverrideLevel=World->PersistentLevel;
        auto* Actor=World->SpawnActor<AActor>(Input->GeneratedClass,FVector(0,0,1400),FRotator::ZeroRotator,Params); if(!Actor) return 5;
        Actor->SetActorLabel(TEXT("Start Menu + Pause - Esc / `"));
        World->MarkPackageDirty(); if(!UEditorLoadingAndSavingUtils::SaveMap(World,TEXT("/Game/LVL_LevelBuild"))) return 6;
    }
    if(!Save(Input)) return 7;
    UE_LOG(LogTemp,Display,TEXT("GAME_MENUS_GENERATED: pure Blueprint start/pause menu, Escape + Tilde, map integration; door text prompts are authored on door blueprints"));
    return 0;
}
