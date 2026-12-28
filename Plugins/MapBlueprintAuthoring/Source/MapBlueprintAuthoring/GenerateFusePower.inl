// Editor-only upgrade. The two shared props own the whole puzzle in stock Blueprint nodes.
static UWidgetBlueprint* FuseNoticeWidget()
{
    auto* W=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_FuseNotice"),UUserWidget::StaticClass(),true,TEXT("/Game/Props/ElectricalBox/")));
    if(W->WidgetTree)W->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(W,TEXT("WidgetTree"),RF_Transactional);
    W->WidgetTree=Tree;
    auto* Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Root"));
    Tree->RootWidget=Root;
    auto* Label=Text(Tree,TEXT("Message"),TEXT("Fuse acquired"),28,FLinearColor::White);
    Label->bIsVariable=true;
    Label->SetJustification(ETextJustify::Center);
    auto Font=Label->GetFont();Font.OutlineSettings.OutlineSize=2;
    Label->SetFont(Font);Label->SetShadowOffset(FVector2D(1,2));Label->SetShadowColorAndOpacity(FLinearColor(0,0,0,.8));
    Place(Root,Label,-450,-32,900,64)->SetAnchors(FAnchors(.5,.76));
    if(!Compile(W))return nullptr;
    auto* CDO=W->GeneratedClass->GetDefaultObject<UUserWidget>();
    CDO->SetVisibility(ESlateVisibility::HitTestInvisible);CDO->SetIsFocusable(false);
    return W;
}

// The creating event is one-shot. Delay uses game time and pauses with the game.
static UK2Node_CallFunction* FuseNotice(FGraph& B,UEdGraphPin* In,UClass* Widget,const TCHAR* Caption,int X,int Y)
{
    // A fast turn from the toolbox to an already open cabinet can overlap the two messages.
    auto* Find=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("GetAllWidgetsOfClass"),X,Y);
    Schema()->TrySetDefaultObject(*Pin(Find,TEXT("WidgetClass")),Widget);
    Find->PinDefaultValueChanged(Pin(Find,TEXT("WidgetClass")));
    Value(Find,TEXT("TopLevelOnly"),TEXT("true"));Link(In,Pin(Find,TEXT("execute")));
    auto* EachNotice=Each(B,X+340,Y);
    Wire(Find,TEXT("then"),EachNotice,TEXT("Exec"));Wire(Find,TEXT("FoundWidgets"),EachNotice,TEXT("Array"));
    auto* Dismiss=B.Call(UWidget::StaticClass(),TEXT("RemoveFromParent"),X+660,Y-250);
    Wire(EachNotice,TEXT("LoopBody"),Dismiss,TEXT("execute"));Wire(EachNotice,TEXT("Array Element"),Dismiss,TEXT("self"));
    In=Pin(EachNotice,TEXT("Completed"));X+=980;
    auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),X,Y+420);
    auto* Notice=B.Add<UK2Node_CreateWidget>(X,Y);Notice->AllocateDefaultPins();
    Schema()->TrySetDefaultObject(*Notice->GetClassPin(),Widget);Notice->PinDefaultValueChanged(Notice->GetClassPin());
    Link(Pin(PC,TEXT("ReturnValue")),Notice->GetOwningPlayerPin());Link(In,Pin(Notice,TEXT("execute")));
    auto* Message=B.Get(TEXT("Message"),X+340,Y+350,Widget);Link(Notice->GetResultPin(),Pin(Message,TEXT("self")));
    auto* Set=B.Call(UTextBlock::StaticClass(),TEXT("SetText"),X+640,Y);
    Exec(Notice,Set);Wire(Message,TEXT("Message"),Set,TEXT("self"));
    Pin(Set,TEXT("InText"))->DefaultTextValue=FText::FromString(Caption);
    auto* Show=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),X+960,Y);
    Exec(Set,Show);Link(Notice->GetResultPin(),Pin(Show,TEXT("self")));Value(Show,TEXT("ZOrder"),TEXT("30"));
    auto* Delay=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),X+1280,Y);
    Exec(Show,Delay);Value(Delay,TEXT("Duration"),TEXT("1.8"));
    auto* Remove=B.Call(UWidget::StaticClass(),TEXT("RemoveFromParent"),X+1610,Y);
    Exec(Delay,Remove);Link(Notice->GetResultPin(),Pin(Remove,TEXT("self")));
    return Remove;
}

static void PowerFloors(FGraph& B,UClass* Computer)
{
    // One installation pass. Some fixtures have several independently placed point lights.
    UEdGraphPin* Tail=Pin(B.Entry(),TEXT("then"));
    int Y=0;
    for(const TCHAR* Path:{
        TEXT("/Game/Actors/Build/BP_Lamp.BP_Lamp_C"),TEXT("/Game/Actors/Build/BP_Light.BP_Light_C"),
        TEXT("/Game/Actors/Build/BP_Light1.BP_Light1_C"),TEXT("/Game/Actors/Build/BP_Light2.BP_Light2_C"),
        TEXT("/Game/Actors/BP_DarkArea.BP_DarkArea_C")})
    {
        auto* Type=LoadClass<AActor>(nullptr,Path);
        if(!Type){bFailed=true;return;}
        const bool Dark=Type->GetName()==TEXT("BP_DarkArea_C");
        UClass* Component=Dark?UBoxComponent::StaticClass():UPointLightComponent::StaticClass();
        auto* Find=AllActors(B,Type,280,Y);Link(Tail,Pin(Find,TEXT("execute")));
        auto* Actors=Each(B,610,Y);Wire(Find,TEXT("then"),Actors,TEXT("Exec"));Wire(Find,TEXT("OutActors"),Actors,TEXT("Array"));
        auto* Get=B.Call(AActor::StaticClass(),TEXT("K2_GetComponentsByClass"),910,Y+330);
        Wire(Actors,TEXT("Array Element"),Get,TEXT("self"));
        Schema()->TrySetDefaultObject(*Pin(Get,TEXT("ComponentClass")),Component);Get->PinDefaultValueChanged(Pin(Get,TEXT("ComponentClass")));
        auto* Parts=Each(B,1270,Y);Wire(Get,TEXT("ReturnValue"),Parts,TEXT("Array"));
        if(auto* In=Get->FindPin(TEXT("execute")))
        {
            Link(Pin(Actors,TEXT("LoopBody")),In);Wire(Get,TEXT("then"),Parts,TEXT("Exec"));
        }
        else Wire(Actors,TEXT("LoopBody"),Parts,TEXT("Exec"));
        auto* Item=Pin(Parts,TEXT("Array Element"));
        if(!Item->PinType.PinSubCategoryObject.IsValid() || !CastChecked<UClass>(Item->PinType.PinSubCategoryObject.Get())->IsChildOf(Component))
            Item=PureCast(B,Component,Item,1570,Y+260)->GetCastResultPin();
        auto* Loc=B.Call(USceneComponent::StaticClass(),TEXT("K2_GetComponentLocation"),1800,Y+380);Link(Item,Pin(Loc,TEXT("self")));
        auto* XYZ=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BreakVector"),2100,Y+380);Wire(Loc,TEXT("ReturnValue"),XYZ,TEXT("InVec"));
        auto* Above=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),2390,Y+365);
        Wire(XYZ,TEXT("Z"),Above,TEXT("A"));Value(Above,TEXT("B"),TEXT("499.99"));
        auto* Gate=B.Branch(2680,Y);Wire(Parts,TEXT("LoopBody"),Gate,TEXT("execute"));Wire(Above,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        if(Dark)
        {
            // The existing flashlight controller checks query-enabled boxes and handles the exit delay.
            auto* Off=B.Call(UPrimitiveComponent::StaticClass(),TEXT("SetCollisionEnabled"),3000,Y);
            Exec(Gate,Off);Link(Item,Pin(Off,TEXT("self")));Value(Off,TEXT("NewType"),TEXT("NoCollision"));
        }
        else
        {
            auto* Unhide=B.Call(USceneComponent::StaticClass(),TEXT("SetHiddenInGame"),3000,Y);
            Exec(Gate,Unhide);Link(Item,Pin(Unhide,TEXT("self")));Value(Unhide,TEXT("NewHidden"),TEXT("false"));
            auto* On=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),3340,Y);
            Exec(Unhide,On);Link(Item,Pin(On,TEXT("self")));Value(On,TEXT("bNewVisibility"),TEXT("true"));
        }
        Tail=Pin(Actors,TEXT("Completed"));Y+=820;
    }
    auto* PCs=AllActors(B,Computer,280,Y);Link(Tail,Pin(PCs,TEXT("execute")));
    auto* EachPC=Each(B,600,Y);Wire(PCs,TEXT("then"),EachPC,TEXT("Exec"));Wire(PCs,TEXT("OutActors"),EachPC,TEXT("Array"));
    auto* Ref=PureCast(B,Computer,Pin(EachPC,TEXT("Array Element")),940,Y+300);
    auto* Power=B.Set(TEXT("bPowerRestored"),1220,Y,Computer);
    Wire(EachPC,TEXT("LoopBody"),Power,TEXT("execute"));Link(Ref->GetCastResultPin(),Pin(Power,TEXT("self")));
    Value(Power,TEXT("bPowerRestored"),TEXT("true"));
}

static bool PoweredComputer(UBlueprint* BP,UClass* W)
{
    Var(BP,TEXT("bPowerRestored"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    if(!Compile(BP))return false;
    FGraph B{BP,BP->UbergraphPages[0].Get()};
    UK2Node_CreateWidget* Existing=nullptr;
    for(UEdGraphNode* N:B.Graph->Nodes)
        if(auto* C=Cast<UK2Node_CreateWidget>(N);C && C->GetClassPin()->DefaultObject && C->GetClassPin()->DefaultObject->GetName()==TEXT("WBP_NoPower_C"))Existing=C;
    if(!Existing)return false;
    auto* Input=Pin(Existing,TEXT("execute"));
    if(Input->LinkedTo.Num()!=1)return false;
    auto* Before=Input->LinkedTo[0];Before->BreakLinkTo(Input);
    const int X=Existing->NodePosX,Y=Existing->NodePosY;
    auto* Gate=B.Branch(X-100,Y-720);Link(Before,Pin(Gate,TEXT("execute")));
    Wire(B.Get(TEXT("bPowerRestored"),X-420,Y-600),TEXT("bPowerRestored"),Gate,TEXT("Condition"));
    Link(Pin(Gate,TEXT("else")),Input);
    auto* Done=FuseNotice(B,Pin(Gate,TEXT("then")),W,TEXT("Power on"),X+250,Y-800);
    auto* Reset=B.Set(TEXT("bCheckingPower"),X+3180,Y-800);
    Exec(Done,Reset);Value(Reset,TEXT("bCheckingPower"),TEXT("false"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP);
}

static bool FusePanel(UBlueprint* BP,UClass* W,UClass* Computer)
{
    USimpleConstructionScript* S=BP->SimpleConstructionScript;
    auto* Root=S->GetDefaultSceneRootNode();
    // Empty holder below the breaker banks. Its ceramic cartridge appears only after E.
    auto* Black=ElectricalMaterial(TEXT("M_RubberBlack"),FLinearColor(.012,.015,.014));
    auto* Steel=ElectricalMaterial(TEXT("M_Galvanized"),FLinearColor(.31,.34,.35),.8f);
    auto* Ivory=ElectricalMaterial(TEXT("M_LabelIvory"),FLinearColor(.72,.72,.64));
    SafeCube(BP,Root,TEXT("FuseHolder"),FVector(7,11,-25),FVector(5,19,10),Black,false);
    for(int I=0;I<2;++I)
        SafeCube(BP,Root,I?TEXT("FuseClipA"):TEXT("FuseClipB"),FVector(11,11+(I?6:-6),-25),FVector(5,3,6),Steel,false);
    auto* Fuse=CastChecked<UStaticMeshComponent>(SafeCube(BP,Root,TEXT("FuseCartridge"),FVector(11,11,-25),FVector(4,4,12),Ivory,false)->ComponentTemplate);
    Fuse->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
    Fuse->SetRelativeRotation(FRotator(0,0,90));Fuse->SetVisibility(false);
    auto* LightNode=S->CreateNode(UPointLightComponent::StaticClass(),TEXT("ServiceLight"));
    Root->AddChildNode(LightNode);
    auto* Light=CastChecked<UPointLightComponent>(LightNode->ComponentTemplate);
    Light->SetMobility(EComponentMobility::Movable);
    Light->SetRelativeLocation(FVector(29,0,-3));
    Light->SetIntensityUnits(ELightUnits::Candelas);Light->SetIntensity(2.4f);
    Light->SetAttenuationRadius(46);Light->SetSourceRadius(5);
    Light->SetLightColor(FLinearColor(1,.86f,.62f));Light->SetCastShadows(false);
    Light->SetVisibility(false);
    SafeTextComponent(BP,Root,TEXT("FusePrompt"),TEXT("Fuse required"),FVector(14,0,26),4.1);
    auto* Prompt=CastChecked<UTextRenderComponent>(S->FindSCSNode(TEXT("FusePrompt"))->ComponentTemplate);
    Prompt->SetVisibility(false);Prompt->SetCastShadow(false);
    Var(BP,TEXT("bHasFuse"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("bFuseInstalled"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    auto* Give=Function(BP,TEXT("ReceiveFuse"));
    auto* Focus=Function(BP,TEXT("RefreshFuseFocus"));
    auto* Restore=Function(BP,TEXT("RestoreUpstairsPower"));
    if(!Compile(BP))return false;
    SafeFocusGraph(BP,Focus,TEXT("bFuseInstalled"),TEXT("200"),TEXT("FusePrompt"));
    // Only the successful F branch of the existing open function enables the local fill.
    UEdGraph* TryOpen=nullptr;
    for(UEdGraph* G:BP->FunctionGraphs)if(G->GetFName()==TEXT("TryOpenPanel"))TryOpen=G;
    if(!TryOpen)return false;
    FGraph Cover{BP,TryOpen};
    UK2Node_CallFunction* AfterOpen=nullptr;
    for(UEdGraphNode* N:TryOpen->Nodes)
        if(auto* C=Cast<UK2Node_CallFunction>(N);C && C->FunctionReference.GetMemberName()==TEXT("RefreshInteraction") &&
           Pin(C,TEXT("then"))->LinkedTo.IsEmpty())AfterOpen=C;
    if(!AfterOpen)return false;
    auto* Fill=Cover.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),2140,0);Exec(AfterOpen,Fill);
    Wire(Cover.Get(TEXT("ServiceLight"),2110,320),TEXT("ServiceLight"),Fill,TEXT("self"));
    Value(Fill,TEXT("bNewVisibility"),TEXT("true"));
    FGraph Lights{BP,Restore};PowerFloors(Lights,Computer);
    {
        FGraph G{BP,Give};
        auto* Gate=G.Branch(300,0);Exec(G.Entry(),Gate);
        Wire(G.Get(TEXT("bFuseInstalled"),240,280),TEXT("bFuseInstalled"),Gate,TEXT("Condition"));
        auto* Set=G.Set(TEXT("bHasFuse"),650,0);Wire(Gate,TEXT("else"),Set,TEXT("execute"));Value(Set,TEXT("bHasFuse"),TEXT("true"));
        auto* Msg=G.Call(UTextRenderComponent::StaticClass(),TEXT("K2_SetText"),1120,0);Exec(Set,Msg);
        Wire(G.Get(TEXT("FusePrompt"),890,220),TEXT("FusePrompt"),Msg,TEXT("self"));
        auto* Caption=G.Call(UKismetSystemLibrary::StaticClass(),TEXT("MakeLiteralText"),740,390);
        Pin(Caption,TEXT("Value"))->DefaultTextValue=FText::FromString(TEXT("Fuse required\nPress E to install"));
        Wire(Caption,TEXT("ReturnValue"),Msg,TEXT("Value"));
    }
    FGraph E{BP,BP->UbergraphPages[0].Get()};
    UK2Node_Event* Tick=nullptr;
    for(UEdGraphNode* N:E.Graph->Nodes)
        if(auto* T=Cast<UK2Node_Event>(N);T && T->EventReference.GetMemberName()==TEXT("ReceiveTick"))Tick=T;
    if(!Tick || Pin(Tick,TEXT("then"))->LinkedTo.Num()!=1)return false;
    auto* Start=Pin(Tick,TEXT("then"));
    auto* Original=Start->LinkedTo[0];Start->BreakLinkTo(Original);
    Tick->NodePosX=-1090;
    auto* Ready=E.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),-830,400);
    Wire(E.Get(TEXT("OpenAngle"),-1130,420),TEXT("OpenAngle"),Ready,TEXT("A"));Value(Ready,TEXT("B"),TEXT("104.99"));
    auto* Phase=E.Branch(-470,0);Exec(Tick,Phase);Wire(Ready,TEXT("ReturnValue"),Phase,TEXT("Condition"));
    Link(Pin(Phase,TEXT("else")),Original);
    Exec(Phase,E.SelfCall(TEXT("RefreshFuseFocus"),-80,-440));

    // Use the cabinet's original E event. A press can enter only one phase.
    UK2Node_InputKey* Input=nullptr;
    for(UEdGraphNode* N:E.Graph->Nodes)
        if(auto* K=Cast<UK2Node_InputKey>(N); K && K->InputKey==EKeys::E)Input=K;
    if(!Input || Pin(Input,TEXT("Pressed"))->LinkedTo.Num()!=1)return false;
    auto* OpenCabinet=Pin(Input,TEXT("Pressed"))->LinkedTo[0];
    Pin(Input,TEXT("Pressed"))->BreakLinkTo(OpenCabinet);
    Input->NodePosX=-1030;Input->NodePosY=1620;
    auto* Open=E.Branch(-460,1620);Wire(Input,TEXT("Pressed"),Open,TEXT("execute"));Wire(Ready,TEXT("ReturnValue"),Open,TEXT("Condition"));
    Link(Pin(Open,TEXT("else")),OpenCabinet);
    auto* Refresh=E.SelfCall(TEXT("RefreshFuseFocus"),-180,1620);Exec(Open,Refresh);
    auto* Check=E.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),200,1900);
    Wire(E.Get(TEXT("bFocused"),-70,1920),TEXT("bFocused"),Check,TEXT("A"));
    Wire(E.Get(TEXT("bHasFuse"),-70,2070),TEXT("bHasFuse"),Check,TEXT("B"));
    auto* Gate=E.Branch(480,1620);Exec(Refresh,Gate);Wire(Check,TEXT("ReturnValue"),Gate,TEXT("Condition"));
    auto* Consume=E.Set(TEXT("bHasFuse"),740,1620);Exec(Gate,Consume);Value(Consume,TEXT("bHasFuse"),TEXT("false"));
    auto* Set=E.Set(TEXT("bFuseInstalled"),1010,1620);Exec(Consume,Set);Value(Set,TEXT("bFuseInstalled"),TEXT("true"));
    auto* Show=E.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1310,1620);Exec(Set,Show);
    Wire(E.Get(TEXT("FuseCartridge"),1240,1990),TEXT("FuseCartridge"),Show,TEXT("self"));Value(Show,TEXT("bNewVisibility"),TEXT("true"));
    auto* Hide=E.SelfCall(TEXT("RefreshFuseFocus"),1640,1620);Exec(Show,Hide);
    auto* On=E.SelfCall(TEXT("RestoreUpstairsPower"),1980,1620);Exec(Hide,On);
    auto* Sleep=E.Call(AActor::StaticClass(),TEXT("SetActorTickEnabled"),2310,1620);Exec(On,Sleep);Value(Sleep,TEXT("bEnabled"),TEXT("false"));
    FuseNotice(E,Pin(Sleep,TEXT("then")),W,TEXT("Fuse installed  -  Upstairs power restored"),2660,1620);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP);
}

static bool FuseToolbox(UBlueprint* BP,UClass* W,UClass* Panel)
{
    FGraph E{BP,BP->UbergraphPages[0].Get()};
    UK2Node_CallFunction* End=nullptr;
    for(UEdGraphNode* N:E.Graph->Nodes)
        if(auto* C=Cast<UK2Node_CallFunction>(N);C && C->FunctionReference.GetMemberName()==TEXT("SetActorTickEnabled"))End=C;
    if(!End || !Pin(End,TEXT("then"))->LinkedTo.IsEmpty())return false;
    auto* Find=E.Call(UGameplayStatics::StaticClass(),TEXT("GetActorOfClass"),2580,0);Exec(End,Find);
    Schema()->TrySetDefaultObject(*Pin(Find,TEXT("ActorClass")),Panel);Find->PinDefaultValueChanged(Pin(Find,TEXT("ActorClass")));
    auto* Ref=PureCast(E,Panel,Pin(Find,TEXT("ReturnValue")),2950,360);
    auto* Valid=E.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),3280,400);Link(Ref->GetCastResultPin(),Pin(Valid,TEXT("Object")));
    auto* Check=E.Branch(3540,0);Exec(Find,Check);Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    auto* Grant=E.Call(Panel,TEXT("ReceiveFuse"),3820,0);Exec(Check,Grant);Link(Ref->GetCastResultPin(),Pin(Grant,TEXT("self")));
    FuseNotice(E,Pin(Grant,TEXT("then")),W,TEXT("Fuse acquired"),4180,0);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP);
}

static int32 BuildFusePower()
{
    bFailed=false;
    auto* Panel=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/ElectricalBox/BP_ElectricalBox.BP_ElectricalBox"));
    auto* Box=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/Toolbox/BP_Toolbox.BP_Toolbox"));
    auto* PC=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/StudyPC/BP_StudyComputer.BP_StudyComputer"));
    if(!Panel||!Box||!PC)return 1;
    if(Panel->SimpleConstructionScript->FindSCSNode(TEXT("FuseCartridge")))
        return Compile(Panel)&&Compile(Box)&&Compile(PC)?0:2;
    auto* W=FuseNoticeWidget();
    if(!W||!PoweredComputer(PC,W->GeneratedClass))return 3;
    if(!FusePanel(Panel,W->GeneratedClass,PC->GeneratedClass))return 4;
    if(!FuseToolbox(Box,W->GeneratedClass,Panel->GeneratedClass))return 5;
    return !bFailed&&Save(W)&&Save(PC)&&Save(Panel)&&Save(Box)?0:6;
}
