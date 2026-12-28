// Editor authoring only. The safe and keypad run entirely through Blueprint/UMG.
static UMaterial* SafeMaterial(const TCHAR* Name,FLinearColor Color,bool Glow=false)
{
    FString Path=FString(TEXT("/Game/Gameplay/CodeSafe/"))+Name;
    if(auto* Existing=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn)) return Existing;
    auto* M=NewObject<UMaterial>(CreatePackage(*Path),Name,RF_Public|RF_Standalone);
    auto C=[&](FLinearColor V){auto* N=NewObject<UMaterialExpressionConstant3Vector>(M);N->Constant=V;M->GetExpressionCollection().AddExpression(N);return N;};
    auto S=[&](float V){auto* N=NewObject<UMaterialExpressionConstant>(M);N->R=V;M->GetExpressionCollection().AddExpression(N);return N;};
    M->GetEditorOnlyData()->BaseColor.Expression=C(Color);M->GetEditorOnlyData()->Metallic.Expression=S(.65);M->GetEditorOnlyData()->Roughness.Expression=S(.4);
    M->GetEditorOnlyData()->EmissiveColor.Expression=C(Color*(Glow?1.f:.15f));
    if(Glow) M->SetShadingModel(MSM_Unlit);
    M->PostEditChange();FAssetRegistryModule::AssetCreated(M);bFailed|=!Save(M);return M;
}
static USCS_Node* SafeCube(UBlueprint* BP,USCS_Node* Parent,const TCHAR* Name,FVector Pos,FVector Size,UMaterial* Mat,bool Collision=true)
{
    auto* N=BP->SimpleConstructionScript->CreateNode(UStaticMeshComponent::StaticClass(),Name);Parent->AddChildNode(N);
    auto* C=CastChecked<UStaticMeshComponent>(N->ComponentTemplate);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
    C->SetRelativeLocation(Pos);C->SetRelativeScale3D(Size/100.f);C->SetMaterial(0,Mat);C->SetMobility(EComponentMobility::Movable);
    C->SetCollisionProfileName(Collision?TEXT("BlockAll"):TEXT("NoCollision"));C->SetCanEverAffectNavigation(false);return N;
}
static void SafeTextComponent(UBlueprint* BP,USCS_Node* Parent,const TCHAR* Name,const TCHAR* Label,FVector Pos,float Size)
{
    auto* N=BP->SimpleConstructionScript->CreateNode(UTextRenderComponent::StaticClass(),Name);Parent->AddChildNode(N);
    auto* T=CastChecked<UTextRenderComponent>(N->ComponentTemplate);T->SetRelativeLocation(Pos);T->SetText(FText::FromString(Label));T->SetWorldSize(Size);T->HorizontalAlignment=EHTA_Center;T->VerticalAlignment=EVRTA_TextCenter;
    T->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));
}
static UK2Node_CallFunction* SafeWidgetText(FGraph& B,const TCHAR* Name,const TCHAR* Value,UEdGraphPin* Start,int X,int Y)
{
    auto* Ref=B.Get(Name,X,Y+180);auto* Set=B.Call(UTextBlock::StaticClass(),TEXT("SetText"),X,Y);Wire(Ref,Name,Set,TEXT("self"));Pin(Set,TEXT("InText"))->DefaultTextValue=FText::FromString(Value);Link(Start,Pin(Set,TEXT("execute")));return Set;
}
static void SafeFocusGraph(UBlueprint* BP,UEdGraph* G,const TCHAR* CompletedVariable=TEXT("bUnlocked"),const TCHAR* Range=TEXT("200"),const TCHAR* PromptName=TEXT("InteractionText"))
{
    FGraph B{BP,G};auto* Camera=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCameraManager"),0,300);
    auto* Loc=B.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraLocation"),250,250);auto* Rot=B.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraRotation"),250,500);
    Wire(Camera,TEXT("ReturnValue"),Loc,TEXT("self"));Wire(Camera,TEXT("ReturnValue"),Rot,TEXT("self"));
    auto* Forward=B.Call(UKismetMathLibrary::StaticClass(),TEXT("GetForwardVector"),500,500);Wire(Rot,TEXT("ReturnValue"),Forward,TEXT("InRot"));
    auto* Length=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Multiply_VectorFloat"),750,500);Wire(Forward,TEXT("ReturnValue"),Length,TEXT("A"));Value(Length,TEXT("B"),Range);
    auto* End=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Add_VectorVector"),1000,400);Wire(Loc,TEXT("ReturnValue"),End,TEXT("A"));Wire(Length,TEXT("ReturnValue"),End,TEXT("B"));
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),500,800);auto* Ignore=B.Add<UK2Node_MakeArray>(750,800);Ignore->AllocateDefaultPins();Wire(Player,TEXT("ReturnValue"),Ignore,TEXT("[0]"));
    auto* Trace=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("LineTraceSingle"),1250,0);Exec(B.Entry(),Trace);Wire(Loc,TEXT("ReturnValue"),Trace,TEXT("Start"));Wire(End,TEXT("ReturnValue"),Trace,TEXT("End"));Wire(Ignore,TEXT("Array"),Trace,TEXT("ActorsToIgnore"));Value(Trace,TEXT("bIgnoreSelf"),TEXT("false"));Value(Trace,TEXT("TraceChannel"),TEXT("TraceTypeQuery1"));
    auto* Hit=B.Call(UGameplayStatics::StaticClass(),TEXT("BreakHitResult"),1500,400);Wire(Trace,TEXT("OutHit"),Hit,TEXT("Hit"));
    auto* Self=B.Add<UK2Node_Self>(1500,800);Self->AllocateDefaultPins();auto* Eq=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),1750,400);Wire(Hit,TEXT("HitActor"),Eq,TEXT("A"));Wire(Self,TEXT("self"),Eq,TEXT("B"));
    auto* Unlocked=B.Get(CompletedVariable,1750,700);auto* Not=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Not_PreBool"),2000,700);Wire(Unlocked,CompletedVariable,Not,TEXT("A"));auto* And=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),2250,400);Wire(Eq,TEXT("ReturnValue"),And,TEXT("A"));Wire(Not,TEXT("ReturnValue"),And,TEXT("B"));
    auto* Set=B.Set(TEXT("bFocused"),2500,0);Exec(Trace,Set);Wire(And,TEXT("ReturnValue"),Set,TEXT("bFocused"));
    auto* Text=B.Get(PromptName,2500,700);auto* Show=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),2750,0);Exec(Set,Show);Wire(Text,PromptName,Show,TEXT("self"));Wire(Set,TEXT("Output_Get"),Show,TEXT("bNewVisibility"));
    auto* Gate=B.Branch(3000,0);Exec(Show,Gate);Wire(Set,TEXT("Output_Get"),Gate,TEXT("Condition"));auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),3000,650);
    for(int I=0;I<2;++I){auto* Input=B.Call(AActor::StaticClass(),I==0?TEXT("EnableInput"):TEXT("DisableInput"),3250,I*300);Wire(Gate,I==0?TEXT("then"):TEXT("else"),Input,TEXT("execute"));Wire(PC,TEXT("ReturnValue"),Input,TEXT("PlayerController"));}
}
static void SafeWidgetLayout(UWidgetBlueprint* BP)
{
    if(BP->WidgetTree) BP->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(BP,TEXT("WidgetTree"),RF_Transactional);BP->WidgetTree=Tree;
    auto* Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Root"));Tree->RootWidget=Root;
    auto* Shade=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("Backdrop"));Shade->SetBrushColor(FLinearColor(.004,.007,.011,.9));auto* BS=Place(Root,Shade,0,0,0,0);BS->SetAnchors(FAnchors(0,0,1,1));BS->SetOffsets(FMargin(0));
    auto* Scale=Tree->ConstructWidget<UScaleBox>(UScaleBox::StaticClass(),TEXT("Scale"));Scale->SetStretch(EStretch::ScaleToFit);auto* SS=Place(Root,Scale,0,0,0,0);SS->SetAnchors(FAnchors(0,0,1,1));SS->SetOffsets(FMargin(0));
    auto* Frame=Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass(),TEXT("Frame"));Frame->SetWidthOverride(1280);Frame->SetHeightOverride(900);Scale->AddChild(Frame);
    auto* Canvas=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Layout"));Frame->AddChild(Canvas);
    auto* Panel=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("Panel"));Panel->SetBrushColor(FLinearColor(.025,.037,.043,1));Place(Canvas,Panel,400,85,480,740);
    auto Label=[&](const TCHAR* Name,const TCHAR* Caption,int Size,float Y,float H,FLinearColor Color){auto* T=Text(Tree,Name,Caption,Size,Color);T->SetJustification(ETextJustify::Center);T->bIsVariable=true;Place(Canvas,T,440,Y,400,H);};
    Label(TEXT("Eyebrow"),TEXT("LOCKED / PERSONAL SAFE"),15,115,30,FLinearColor(.27,.7,.62,1));Label(TEXT("Title"),TEXT("Enter Code"),38,155,65,FLinearColor(.9,.94,.94,1));
    auto* Screen=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("DisplayFrame"));Screen->SetBrushColor(FLinearColor(.008,.015,.018,1));Place(Canvas,Screen,460,235,360,70);
    Label(TEXT("CodeDisplay"),TEXT("— — — — — —"),32,242,60,FLinearColor(.6,.93,.82,1));Label(TEXT("StatusText"),TEXT("Enter the 6-digit code"),18,322,35,FLinearColor(.88,.6,.42,1));
    for(int I=0;I<12;++I)
    {
        int Digit=(I+1)%10;FString Name=I<9?FString::Printf(TEXT("Digit%d"),I+1):(I==9?TEXT("ClearButton"):(I==10?TEXT("Digit0"):TEXT("BackButton")));
        FString Caption=I<9?FString::FromInt(Digit):(I==9?TEXT("Clear"):(I==10?TEXT("0"):TEXT("Delete")));
        auto* Btn=Button(Tree,*Name,*Caption);Btn->SetBackgroundColor(FLinearColor(.085,.13,.15,1));CastChecked<UTextBlock>(Btn->GetChildAt(0))->SetFont(FSlateFontInfo(LoadObject<UObject>(nullptr,TEXT("/Engine/EngineFonts/Roboto.Roboto")),I<9||I==10?28:18,TEXT("Regular")));Place(Canvas,Btn,460+(I%3)*120,375+(I/3)*78,108,65);
    }
    auto* Submit=Button(Tree,TEXT("SubmitButton"),TEXT("Unlock"));Submit->SetBackgroundColor(FLinearColor(.08,.37,.29,1));Place(Canvas,Submit,460,708,228,60);
    auto* Cancel=Button(Tree,TEXT("CancelButton"),TEXT("Back"));Place(Canvas,Cancel,700,708,120,60);
    Label(TEXT("Hint"),TEXT("0–9  Type   ·   Enter  Unlock   ·   Esc  Back"),14,784,26,FLinearColor(.46,.57,.6,1));
    Tree->ForEachWidget([BP](UWidget* W){BP->WidgetVariableNameToGuidMap.FindOrAdd(W->GetFName(),FGuid::NewGuid());});
}
static int32 GenerateCodeSafe()
{
    bFailed=false;
    if(LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/CodeSafe/BP_CodeSafe.BP_CodeSafe"),nullptr,LOAD_NoWarn))
    {
        auto* Existing=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/CodeSafe/WBP_CodeSafe.WBP_CodeSafe"));
        if(!Existing) return 1;
        const TCHAR* Names[]={TEXT("Zero"),TEXT("One"),TEXT("Two"),TEXT("Three"),TEXT("Four"),TEXT("Five"),TEXT("Six"),TEXT("Seven"),TEXT("Eight"),TEXT("Nine")};
        TArray<UEdGraph*> Graphs;Existing->GetAllGraphs(Graphs);int32 Fixed=0;
        for(auto* Graph:Graphs) for(UEdGraphNode* Node:Graph->Nodes) if(auto* Call=Cast<UK2Node_CallFunction>(Node))
            if(Call->GetFunctionName()==TEXT("EqualEqual_KeyKey")) if(auto* Key=Call->FindPin(TEXT("B")))
                for(int32 I=0;I<10;++I) if(Key->DefaultValue.Contains(FString::Printf(TEXT("NumPad%d"),I)))
                {Key->DefaultValue=Key->DefaultValue.Replace(*FString::Printf(TEXT("NumPad%d"),I),*(FString(TEXT("NumPad"))+Names[I]));++Fixed;}
        UE_LOG(LogTemp,Display,TEXT("CODE_SAFE corrected %d numpad bindings"),Fixed);
        auto SetLabel = [Existing](const TCHAR* Name, const TCHAR* Caption)
        {
            CastChecked<UTextBlock>(Existing->WidgetTree->FindWidget(FName(Name)))->SetText(FText::FromString(Caption));
        };
        auto* Display=CastChecked<UTextBlock>(Existing->WidgetTree->FindWidget(TEXT("CodeDisplay")));
        auto Font=Display->GetFont();Font.Size=32;Display->SetFont(Font);
        const auto Empty=FText::FromString(TEXT("— — — — — —"));
        Display->SetText(Empty);
        bool UpdatedLimit=false;
        for(auto* Graph:Graphs)for(UEdGraphNode* Node:Graph->Nodes)
        {
            auto* Call=Cast<UK2Node_CallFunction>(Node);
            if(!Call)continue;
            if(Graph->GetFName()==TEXT("AppendDigit") && Call->GetFunctionName()==TEXT("Less_IntInt"))
            {
                Value(Call,TEXT("B"),TEXT("6"));
                UpdatedLimit=true;
            }
            if(Graph->GetFName()==TEXT("RefreshDisplay"))
                if(auto* Caption=Call->FindPin(TEXT("InText")); Caption && Caption->LinkedTo.IsEmpty())
                    Caption->DefaultTextValue=Empty;
        }
        if(!UpdatedLimit)return 2;
        SetLabel(TEXT("Title"), TEXT("Enter Code"));
        SetLabel(TEXT("StatusText"), TEXT("Enter the 6-digit code"));
        SetLabel(TEXT("ClearButton_Label"), TEXT("Clear"));
        SetLabel(TEXT("BackButton_Label"), TEXT("Delete"));
        SetLabel(TEXT("SubmitButton_Label"), TEXT("Unlock"));
        SetLabel(TEXT("CancelButton_Label"), TEXT("Back"));
        SetLabel(TEXT("Hint"), TEXT("0–9  Type   ·   Enter  Unlock   ·   Esc  Back"));
        for (auto* Graph : Graphs) for (UEdGraphNode* Node : Graph->Nodes)
            for (auto* Input : Node->Pins)
                if (Input && Input->DefaultTextValue.ToString().Contains(TEXT("密码错误")))
                    Input->DefaultTextValue = FText::FromString(TEXT("Incorrect code. Try again."));
        FBlueprintEditorUtils::MarkBlueprintAsModified(Existing);
        return Compile(Existing)&&Save(Existing)?0:1;
    }
    auto* Safe=Blueprint(TEXT("BP_CodeSafe"),AActor::StaticClass(),false,TEXT("/Game/Gameplay/CodeSafe/"));
    auto* Root=Safe->SimpleConstructionScript->GetDefaultSceneRootNode();
    auto* Metal=SafeMaterial(TEXT("M_SafeMetal"),FLinearColor(.1,.13,.15));auto* Trim=SafeMaterial(TEXT("M_SafeTrim"),FLinearColor(.32,.36,.38));auto* Black=SafeMaterial(TEXT("M_SafeInset"),FLinearColor(.014,.02,.025));auto* Green=SafeMaterial(TEXT("M_SafeScreen"),FLinearColor(.02,.35,.22),true);
    SafeCube(Safe,Root,TEXT("BackPanel"),FVector(-23,0,23),FVector(4,64,46),Metal);SafeCube(Safe,Root,TEXT("LeftSide"),FVector(0,-30,23),FVector(46,4,46),Metal);SafeCube(Safe,Root,TEXT("RightSide"),FVector(0,30,23),FVector(46,4,46),Metal);SafeCube(Safe,Root,TEXT("TopPanel"),FVector(0,0,44),FVector(46,64,4),Metal);SafeCube(Safe,Root,TEXT("BottomPanel"),FVector(0,0,2),FVector(46,64,4),Metal);
    auto* Hinge=Safe->SimpleConstructionScript->CreateNode(USceneComponent::StaticClass(),TEXT("DoorHinge"));Root->AddChildNode(Hinge);CastChecked<USceneComponent>(Hinge->ComponentTemplate)->SetRelativeLocation(FVector(23,-28,23));
    SafeCube(Safe,Hinge,TEXT("SafeDoor"),FVector(0,28,0),FVector(4,56,38),Trim);SafeCube(Safe,Hinge,TEXT("KeypadPlate"),FVector(2.5,17,0),FVector(2,14,22),Black,false);SafeCube(Safe,Hinge,TEXT("KeypadScreen"),FVector(3.7,17,7),FVector(.6,11,4),Green,false);
    for(int I=0;I<12;++I) SafeCube(Safe,Hinge,*FString::Printf(TEXT("KeypadButton%d"),I),FVector(3.8,13+(I%3)*4,2-(I/3)*3),FVector(1,2.8,2),Trim,false);
    SafeCube(Safe,Hinge,TEXT("Handle"),FVector(5,38,0),FVector(6,4,15),Black,false);
    SafeTextComponent(Safe,Hinge,TEXT("LockStatus"),TEXT("LOCKED"),FVector(4,34,12),2.5);SafeTextComponent(Safe,Root,TEXT("InteractionText"),TEXT("press E"),FVector(26,0,56),4.5);
    Var(Safe,TEXT("CorrectCode"),UEdGraphSchema_K2::PC_String,TEXT("0000"));Var(Safe,TEXT("bUnlocked"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));Var(Safe,TEXT("bFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));Var(Safe,TEXT("bKeypadOpen"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));Var(Safe,TEXT("KeypadWidget"),UEdGraphSchema_K2::PC_Object,TEXT(""),UUserWidget::StaticClass());
    auto* Focus=Function(Safe,TEXT("RefreshInteraction"));auto* Open=Function(Safe,TEXT("OpenKeypad"));auto* Close=Function(Safe,TEXT("CloseKeypad"));auto* Unlock=Function(Safe,TEXT("UnlockSafe"));auto* SG=Events(Safe);if(!Compile(Safe)) return 1;
    auto* W=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_CodeSafe"),UUserWidget::StaticClass(),true,TEXT("/Game/UI/CodeSafe/")));SafeWidgetLayout(W);
    Var(W,TEXT("SafeRef"),UEdGraphSchema_K2::PC_Object,TEXT(""),Safe->GeneratedClass);Var(W,TEXT("EnteredCode"),UEdGraphSchema_K2::PC_String,TEXT(""));
    auto* Append=Function(W,TEXT("AppendDigit"));FEdGraphPinType StringType;StringType.PinCategory=UEdGraphSchema_K2::PC_String;FGraph{W,Append}.Entry()->CreateUserDefinedPin(TEXT("Digit"),StringType,EGPD_Output);
    auto* Display=Function(W,TEXT("RefreshDisplay"));auto* Reset=Function(W,TEXT("ClearCode"));auto* Back=Function(W,TEXT("BackspaceCode"));auto* Submit=Function(W,TEXT("SubmitCode"));auto* Cancel=Function(W,TEXT("CancelInput"));auto* Keys=Function(W,TEXT("OnKeyDown"),UUserWidget::StaticClass()->FindFunctionByName(TEXT("OnKeyDown")));auto* WG=Events(W);
    TArray<UEdGraph*> Digits;for(int I=0;I<10;++I) Digits.Add(Function(W,*FString::Printf(TEXT("InputDigit%d"),I)));
    if(!Compile(W)) return 2;
    {
        FGraph B{W,Display};auto* Code=B.Get(TEXT("EnteredCode"),0,250);auto* Len=B.Call(UKismetStringLibrary::StaticClass(),TEXT("Len"),250,250);Wire(Code,TEXT("EnteredCode"),Len,TEXT("S"));auto* Empty=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_IntInt"),500,250);Wire(Len,TEXT("ReturnValue"),Empty,TEXT("A"));auto* Branch=B.Branch(750,0);Exec(B.Entry(),Branch);Wire(Empty,TEXT("ReturnValue"),Branch,TEXT("Condition"));SafeWidgetText(B,TEXT("CodeDisplay"),TEXT("— — — — — —"),Pin(Branch,TEXT("then")),1000,0);auto* Show=SafeWidgetText(B,TEXT("CodeDisplay"),TEXT(""),Pin(Branch,TEXT("else")),1000,400);auto* Convert=B.Call(UKismetTextLibrary::StaticClass(),TEXT("Conv_StringToText"),750,700);Wire(Code,TEXT("EnteredCode"),Convert,TEXT("InString"));Wire(Convert,TEXT("ReturnValue"),Show,TEXT("InText"));
    }
    {
        FGraph B{W,Append};auto* Code=B.Get(TEXT("EnteredCode"),0,250);auto* Len=B.Call(UKismetStringLibrary::StaticClass(),TEXT("Len"),250,250);Wire(Code,TEXT("EnteredCode"),Len,TEXT("S"));auto* Less=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Less_IntInt"),500,250);Wire(Len,TEXT("ReturnValue"),Less,TEXT("A"));Value(Less,TEXT("B"),TEXT("6"));auto* Gate=B.Branch(750,0);Exec(B.Entry(),Gate);Wire(Less,TEXT("ReturnValue"),Gate,TEXT("Condition"));auto* Join=B.Call(UKismetStringLibrary::StaticClass(),TEXT("Concat_StrStr"),750,500);Wire(Code,TEXT("EnteredCode"),Join,TEXT("A"));Wire(B.Entry(),TEXT("Digit"),Join,TEXT("B"));auto* Set=B.Set(TEXT("EnteredCode"),1000,0);Wire(Gate,TEXT("then"),Set,TEXT("execute"));Wire(Join,TEXT("ReturnValue"),Set,TEXT("EnteredCode"));auto* Show=B.SelfCall(TEXT("RefreshDisplay"),1250,0);Exec(Set,Show);SafeWidgetText(B,TEXT("StatusText"),TEXT(""),Pin(Show,TEXT("then")),1500,0);
    }
    for(int I=0;I<10;++I){FGraph B{W,Digits[I]};auto* Call=B.SelfCall(TEXT("AppendDigit"),300,0);Exec(B.Entry(),Call);Value(Call,TEXT("Digit"),FString::FromInt(I));}
    {
        FGraph B{W,Reset};auto* Set=B.Set(TEXT("EnteredCode"),250,0);Exec(B.Entry(),Set);Value(Set,TEXT("EnteredCode"),TEXT(""));auto* Show=B.SelfCall(TEXT("RefreshDisplay"),500,0);Exec(Set,Show);
        FGraph C{W,Back};auto* Code=C.Get(TEXT("EnteredCode"),0,250);auto* Len=C.Call(UKismetStringLibrary::StaticClass(),TEXT("Len"),250,250);Wire(Code,TEXT("EnteredCode"),Len,TEXT("S"));auto* Minus=C.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_IntInt"),500,250);Wire(Len,TEXT("ReturnValue"),Minus,TEXT("A"));Value(Minus,TEXT("B"),TEXT("1"));auto* Left=C.Call(UKismetStringLibrary::StaticClass(),TEXT("Left"),750,250);Wire(Code,TEXT("EnteredCode"),Left,TEXT("SourceString"));Wire(Minus,TEXT("ReturnValue"),Left,TEXT("Count"));auto* Update=C.Set(TEXT("EnteredCode"),1000,0);Exec(C.Entry(),Update);Wire(Left,TEXT("ReturnValue"),Update,TEXT("EnteredCode"));auto* Refresh=C.SelfCall(TEXT("RefreshDisplay"),1250,0);Exec(Update,Refresh);
    }
    {
        FGraph B{W,Submit};auto* Ref=B.Get(TEXT("SafeRef"),0,300);auto* Expected=B.Get(TEXT("CorrectCode"),250,300,Safe->GeneratedClass);Wire(Ref,TEXT("SafeRef"),Expected,TEXT("self"));auto* Code=B.Get(TEXT("EnteredCode"),250,550);auto* Eq=B.Call(UKismetStringLibrary::StaticClass(),TEXT("EqualEqual_StrStr"),500,300);Wire(Code,TEXT("EnteredCode"),Eq,TEXT("A"));Wire(Expected,TEXT("CorrectCode"),Eq,TEXT("B"));auto* Branch=B.Branch(750,0);Exec(B.Entry(),Branch);Wire(Eq,TEXT("ReturnValue"),Branch,TEXT("Condition"));auto* Success=B.Call(Safe->GeneratedClass,TEXT("UnlockSafe"),1000,0);Wire(Branch,TEXT("then"),Success,TEXT("execute"));Wire(Ref,TEXT("SafeRef"),Success,TEXT("self"));auto* Clear=B.SelfCall(TEXT("ClearCode"),1000,400);Wire(Branch,TEXT("else"),Clear,TEXT("execute"));SafeWidgetText(B,TEXT("StatusText"),TEXT("Incorrect code. Try again."),Pin(Clear,TEXT("then")),1250,400);
        FGraph C{W,Cancel};auto* Owner=C.Get(TEXT("SafeRef"),0,250);auto* Call=C.Call(Safe->GeneratedClass,TEXT("CloseKeypad"),300,0);Exec(C.Entry(),Call);Wire(Owner,TEXT("SafeRef"),Call,TEXT("self"));
    }
    {
        FGraph E{W,WG};TArray<FString> Buttons,Calls;for(int I=0;I<10;++I){Buttons.Add(FString::Printf(TEXT("Digit%d"),I));Calls.Add(FString::Printf(TEXT("InputDigit%d"),I));}Buttons.Append({TEXT("ClearButton"),TEXT("BackButton"),TEXT("SubmitButton"),TEXT("CancelButton")});Calls.Append({TEXT("ClearCode"),TEXT("BackspaceCode"),TEXT("SubmitCode"),TEXT("CancelInput")});
        for(int I=0;I<Buttons.Num();++I){auto* Event=E.Add<UK2Node_ComponentBoundEvent>(0,I*250);Event->InitializeComponentBoundEventParams(FindFProperty<FObjectProperty>(W->SkeletonGeneratedClass,*Buttons[I]),FindFProperty<FMulticastDelegateProperty>(UButton::StaticClass(),TEXT("OnClicked")));Event->AllocateDefaultPins();auto* Call=E.SelfCall(*Calls[I],350,I*250);Exec(Event,Call);}
        FGraph B{W,Keys};auto* Result=MenuKeyResult(B);auto* Get=B.Call(UKismetInputLibrary::StaticClass(),TEXT("GetKey"),0,400);Wire(B.Entry(),TEXT("InKeyEvent"),Get,TEXT("Input"));UEdGraphPin* Tail=Pin(B.Entry(),TEXT("then"));int Row=0;
        auto Bind=[&](const TCHAR* KeyName,const TCHAR* Action,const TCHAR* Alias=nullptr){int Y=Row++*320;auto* Match=MenuIsKey(B,Pin(Get,TEXT("ReturnValue")),KeyName,Y+160);if(Alias){auto* Or=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),650,Y+160);Link(Match,Pin(Or,TEXT("A")));Link(MenuIsKey(B,Pin(Get,TEXT("ReturnValue")),Alias,Y+230),Pin(Or,TEXT("B")));Match=Pin(Or,TEXT("ReturnValue"));}auto* Branch=B.Branch(900,Y);Link(Tail,Pin(Branch,TEXT("execute")));Link(Match,Pin(Branch,TEXT("Condition")));auto* Call=B.SelfCall(Action,1200,Y);Wire(Branch,TEXT("then"),Call,TEXT("execute"));Exec(Call,Result);Tail=Pin(Branch,TEXT("else"));};
        Bind(TEXT("Escape"),TEXT("CancelInput"),TEXT("E"));Bind(TEXT("Tilde"),TEXT("CancelInput"));Bind(TEXT("Enter"),TEXT("SubmitCode"));Bind(TEXT("BackSpace"),TEXT("BackspaceCode"));Bind(TEXT("Delete"),TEXT("ClearCode"));const TCHAR* NumberKeys[]={TEXT("Zero"),TEXT("One"),TEXT("Two"),TEXT("Three"),TEXT("Four"),TEXT("Five"),TEXT("Six"),TEXT("Seven"),TEXT("Eight"),TEXT("Nine")};for(int I=0;I<10;++I) Bind(NumberKeys[I],*FString::Printf(TEXT("InputDigit%d"),I),*(FString(TEXT("NumPad"))+NumberKeys[I]));Link(Tail,Pin(Result,TEXT("execute")));
    }
    if(!Compile(W)) return 3;W->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true);
    SafeFocusGraph(Safe,Focus);
    {
        FGraph B{Safe,Close};auto* Opened=B.Get(TEXT("bKeypadOpen"),0,250);auto* Gate=B.Branch(250,0);Exec(B.Entry(),Gate);Wire(Opened,TEXT("bKeypadOpen"),Gate,TEXT("Condition"));auto* Set=B.Set(TEXT("bKeypadOpen"),500,0);Wire(Gate,TEXT("then"),Set,TEXT("execute"));Value(Set,TEXT("bKeypadOpen"),TEXT("false"));auto* Ref=B.Get(TEXT("KeypadWidget"),500,400);auto* Remove=B.Call(UWidget::StaticClass(),TEXT("RemoveFromParent"),750,0);Exec(Set,Remove);Wire(Ref,TEXT("KeypadWidget"),Remove,TEXT("self"));auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),1000,0);Exec(Remove,Pause);Value(Pause,TEXT("bPaused"),TEXT("false"));auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),1000,400);auto* Mode=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_GameOnly"),1250,0);Exec(Pause,Mode);Wire(PC,TEXT("ReturnValue"),Mode,TEXT("PlayerController"));Value(Mode,TEXT("bFlushInput"),TEXT("true"));auto* Cursor=B.Set(TEXT("bShowMouseCursor"),1500,0,APlayerController::StaticClass());Exec(Mode,Cursor);Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self"));Value(Cursor,TEXT("bShowMouseCursor"),TEXT("false"));
    }
    {
        FGraph B{Safe,Unlock};auto* Set=B.Set(TEXT("bUnlocked"),250,0);Exec(B.Entry(),Set);Value(Set,TEXT("bUnlocked"),TEXT("true"));auto* H=B.Get(TEXT("DoorHinge"),250,300);auto* Rotate=B.Call(USceneComponent::StaticClass(),TEXT("K2_SetRelativeRotation"),500,0);Exec(Set,Rotate);Wire(H,TEXT("DoorHinge"),Rotate,TEXT("self"));Value(Rotate,TEXT("NewRotation"),TEXT("0,-105,0"));auto* Status=B.Get(TEXT("LockStatus"),500,300);auto* Label=B.Call(UTextRenderComponent::StaticClass(),TEXT("K2_SetText"),750,0);Exec(Rotate,Label);Wire(Status,TEXT("LockStatus"),Label,TEXT("self"));auto* Literal=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("MakeLiteralText"),750,600);Pin(Literal,TEXT("Value"))->DefaultTextValue=FText::FromString(TEXT("OPEN"));Wire(Literal,TEXT("ReturnValue"),Label,TEXT("Value"));auto* Refresh=B.SelfCall(TEXT("RefreshInteraction"),1000,0);Exec(Label,Refresh);auto* End=B.SelfCall(TEXT("CloseKeypad"),1250,0);Exec(Refresh,End);
    }
    {
        FGraph B{Safe,Open};auto* Refresh=B.SelfCall(TEXT("RefreshInteraction"),250,0);Exec(B.Entry(),Refresh);auto* Focused=B.Get(TEXT("bFocused"),250,250);auto* Gate=B.Branch(500,0);Exec(Refresh,Gate);Wire(Focused,TEXT("bFocused"),Gate,TEXT("Condition"));auto* Paused=B.Call(UGameplayStatics::StaticClass(),TEXT("IsGamePaused"),500,450);auto* PauseGate=B.Branch(750,0);Wire(Gate,TEXT("then"),PauseGate,TEXT("execute"));Wire(Paused,TEXT("ReturnValue"),PauseGate,TEXT("Condition"));auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),750,450);
        auto* Create=B.Add<UK2Node_CreateWidget>(1000,0);Create->AllocateDefaultPins();Schema()->TrySetDefaultObject(*Create->GetClassPin(),W->GeneratedClass);Create->PinDefaultValueChanged(Create->GetClassPin());Wire(PauseGate,TEXT("else"),Create,TEXT("execute"));Link(Pin(PC,TEXT("ReturnValue")),Create->GetOwningPlayerPin());auto* Store=B.Set(TEXT("KeypadWidget"),1300,0);Exec(Create,Store);Link(Create->GetResultPin(),Pin(Store,TEXT("KeypadWidget")));auto* Owner=B.Set(TEXT("SafeRef"),1550,0,W->GeneratedClass);Exec(Store,Owner);Link(Create->GetResultPin(),Pin(Owner,TEXT("self")));auto* Self=B.Add<UK2Node_Self>(1300,450);Self->AllocateDefaultPins();Wire(Self,TEXT("self"),Owner,TEXT("SafeRef"));auto* State=B.Set(TEXT("bKeypadOpen"),1800,0);Exec(Owner,State);Value(State,TEXT("bKeypadOpen"),TEXT("true"));auto* Add=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),2050,0);Exec(State,Add);Link(Create->GetResultPin(),Pin(Add,TEXT("self")));Value(Add,TEXT("ZOrder"),TEXT("250"));auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),2300,0);Exec(Add,Pause);Value(Pause,TEXT("bPaused"),TEXT("true"));auto* Mode=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_UIOnlyEx"),2550,0);Exec(Pause,Mode);Wire(PC,TEXT("ReturnValue"),Mode,TEXT("PlayerController"));Link(Create->GetResultPin(),Pin(Mode,TEXT("InWidgetToFocus")));Value(Mode,TEXT("bFlushInput"),TEXT("true"));auto* Cursor=B.Set(TEXT("bShowMouseCursor"),2800,0,APlayerController::StaticClass());Exec(Mode,Cursor);Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self"));Value(Cursor,TEXT("bShowMouseCursor"),TEXT("true"));
    }
    {
        FGraph E{Safe,SG};auto* Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,0);auto* Update=E.SelfCall(TEXT("RefreshInteraction"),300,0);Exec(Tick,Update);auto* Input=E.Add<UK2Node_InputKey>(0,400);Input->InputKey=EKeys::E;Input->bConsumeInput=true;Input->AllocateDefaultPins();auto* Show=E.SelfCall(TEXT("OpenKeypad"),300,400);Wire(Input,TEXT("Pressed"),Show,TEXT("execute"));
    }
    if(!Compile(Safe)) return 4;auto* CDO=Safe->GeneratedClass->GetDefaultObject<AActor>();CDO->PrimaryActorTick.bCanEverTick=true;CDO->PrimaryActorTick.bStartWithTickEnabled=true;CDO->PrimaryActorTick.TickInterval=.05f;FindFProperty<FIntProperty>(AActor::StaticClass(),TEXT("InputPriority"))->SetPropertyValue_InContainer(CDO,10);
    return Save(Safe)&&Save(W)&&!bFailed?0:5;
}
