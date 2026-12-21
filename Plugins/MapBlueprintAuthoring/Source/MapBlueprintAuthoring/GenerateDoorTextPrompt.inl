// Adds an in-world TextRender component to each existing door blueprint.
// The component is driven by the door actor's own distance check, so the
// prompt is attached to the door instead of being a screen-space widget.
static bool ConfigureDoorTextComponent(UBlueprint* BP)
{
    if(!BP || !BP->SimpleConstructionScript)
    {
        UE_LOG(LogTemp,Error,TEXT("DOOR_TEXT missing SimpleConstructionScript on %s"),BP?*BP->GetName():TEXT("<null>"));
        return false;
    }
    auto Configure=[&](const FName& Name, const FVector& Location, const FRotator& Rotation)
    {
        USCS_Node* Node=BP->SimpleConstructionScript->FindSCSNode(Name);
        if(!Node)
        {
            Node=BP->SimpleConstructionScript->CreateNode(UTextRenderComponent::StaticClass(),Name);
            if(!Node) return false;
            if(USCS_Node* Root=BP->SimpleConstructionScript->GetDefaultSceneRootNode()) Root->AddChildNode(Node);
            else BP->SimpleConstructionScript->AddNode(Node);
            FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
        }
        auto* Text=Cast<UTextRenderComponent>(Node->ComponentTemplate);
        if(!Text) return false;
        Text->SetText(FText::FromString(TEXT("press e to open")));
        Text->SetRelativeLocation(Location);
        Text->SetRelativeRotation(Rotation);
        Text->SetWorldSize(8.0f);
        Text->HorizontalAlignment=EHTA_Center;
        Text->VerticalAlignment=EVRTA_TextCenter;
        Text->TextRenderColor=FColor::White;
        if (auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText"))) Text->SetTextMaterial(Material);
        Text->SetVisibility(false);
        Text->SetHiddenInGame(false);
        Text->Modify();
        return true;
    };

    // TextRender is single-sided and mirrors from the back. Keep one small
    // label on each face, each rotated toward the side it serves.
    if (!Configure(FName(TEXT("DoorPromptText")), FVector(7,-70,135), FRotator::ZeroRotator)
        || !Configure(FName(TEXT("DoorPromptTextBack")), FVector(-14,0,0), FRotator(0,180,0))) return false;
    auto* Front=BP->SimpleConstructionScript->FindSCSNode(TEXT("DoorPromptText"));
    auto* Back=BP->SimpleConstructionScript->FindSCSNode(TEXT("DoorPromptTextBack"));
    // Make the reverse face inherit the existing prompt visibility changes.
    const auto ExistingNodes=BP->SimpleConstructionScript->GetAllNodes();
    for (auto* Parent:ExistingNodes)
        if (Parent!=Front && Parent->GetChildNodes().Contains(Back)) Parent->RemoveChildNode(Back);
    if (BP->SimpleConstructionScript->GetRootNodes().Contains(Back)) BP->SimpleConstructionScript->RemoveNode(Back);
    if (!Front->GetChildNodes().Contains(Back)) Front->AddChildNode(Back);
    for (UEdGraph* Graph:BP->UbergraphPages)
        for (UEdGraphNode* Node:Graph->Nodes)
            if (auto* Call=Cast<UK2Node_CallFunction>(Node))
                if (Call->FunctionReference.GetMemberName()==TEXT("SetVisibility"))
                    if (auto* Target=Call->FindPin(TEXT("self")))
                        for (auto* Source:Target->LinkedTo)
                            if (Source->PinName==TEXT("DoorPromptText")) Value(Call,TEXT("bPropagateToChildren"),TEXT("true"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return true;
}

static bool DoorTextTickAlreadyAdded(UBlueprint* BP)
{
    for(UEdGraph* Graph:BP->UbergraphPages)
        for(UEdGraphNode* Node:Graph->Nodes)
            if(Node && Node->NodeComment==TEXT("DoorTextPromptGenerated")) return true;
    return false;
}

static bool AddDoorTextTick(UBlueprint* BP)
{
    if(DoorTextTickAlreadyAdded(BP)) return true;
    if(BP->UbergraphPages.Num()==0) return false;
    FGraph B{BP,BP->UbergraphPages[0]};
    auto* Tick=B.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,1200);
    Tick->NodeComment=TEXT("DoorTextPromptGenerated");
    Tick->bCommentBubblePinned=true;
    auto* Begin=B.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,900);
    auto* EnableTick=B.Call(AActor::StaticClass(),TEXT("SetActorTickEnabled"),260,900);
    Exec(Begin,EnableTick); Value(EnableTick,TEXT("bEnabled"),TEXT("true"));
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),240,1400);
    auto* Dist=B.Call(AActor::StaticClass(),TEXT("GetDistanceTo"),500,1400);
    Link(Player->GetReturnValuePin(),Pin(Dist,TEXT("OtherActor")));
    auto* Range=B.Call(UKismetMathLibrary::StaticClass(),TEXT("LessEqual_DoubleDouble"),760,1400);
    Wire(Dist,TEXT("ReturnValue"),Range,TEXT("A")); Value(Range,TEXT("B"),TEXT("300.000000"));
    auto* Branch=B.Branch(1020,1200); Exec(Tick,Branch); Wire(Range,TEXT("ReturnValue"),Branch,TEXT("Condition"));
    auto* Text=B.Get(TEXT("DoorPromptText"),1240,1080);
    auto* TextBack=B.Get(TEXT("DoorPromptTextBack"),1240,1280);
    auto* Show=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1480,1120);
    Wire(Branch,TEXT("then"),Show,TEXT("execute")); Wire(Text,TEXT("DoorPromptText"),Show,TEXT("self")); Value(Show,TEXT("bNewVisibility"),TEXT("true")); Value(Show,TEXT("bPropagateToChildren"),TEXT("false"));
    auto* ShowBack=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1740,1120);
    Link(Pin(Show,TEXT("then")),Pin(ShowBack,TEXT("execute"))); Wire(TextBack,TEXT("DoorPromptTextBack"),ShowBack,TEXT("self")); Value(ShowBack,TEXT("bNewVisibility"),TEXT("true")); Value(ShowBack,TEXT("bPropagateToChildren"),TEXT("false"));
    auto* Hide=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1480,1450);
    Wire(Branch,TEXT("else"),Hide,TEXT("execute")); Wire(Text,TEXT("DoorPromptText"),Hide,TEXT("self")); Value(Hide,TEXT("bNewVisibility"),TEXT("false")); Value(Hide,TEXT("bPropagateToChildren"),TEXT("false"));
    auto* HideBack=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1740,1450);
    Link(Pin(Hide,TEXT("then")),Pin(HideBack,TEXT("execute"))); Wire(TextBack,TEXT("DoorPromptTextBack"),HideBack,TEXT("self")); Value(HideBack,TEXT("bNewVisibility"),TEXT("false")); Value(HideBack,TEXT("bPropagateToChildren"),TEXT("false"));
    return true;
}

static bool DoorTextOverlapAlreadyAdded(UBlueprint* BP)
{
    for(UEdGraph* Graph:BP->UbergraphPages)
        for(UEdGraphNode* Node:Graph->Nodes)
            if(Node && Node->NodeComment==TEXT("DoorTextOverlapGenerated")) return true;
    return false;
}

static bool AddDoorTextOverlap(UBlueprint* BP)
{
    if(DoorTextOverlapAlreadyAdded(BP) || BP->UbergraphPages.Num()==0) return true;
    UEdGraph* Graph=BP->UbergraphPages[0];
    UK2Node_Event* Begin=nullptr; UK2Node_Event* End=nullptr;
    for(UEdGraphNode* Node:Graph->Nodes)
    {
        auto* Event=Cast<UK2Node_Event>(Node);
        if(!Event) continue;
        if(Event->EventReference.GetMemberName()==TEXT("ReceiveActorBeginOverlap")) Begin=Event;
        if(Event->EventReference.GetMemberName()==TEXT("ReceiveActorEndOverlap")) End=Event;
    }
    if(!Begin || !End) return false;
    auto FindCastAfter=[](UK2Node_Event* Event)->UK2Node_DynamicCast*
    {
        UEdGraphPin* Out=Event->FindPin(TEXT("then"));
        if(!Out || Out->LinkedTo.Num()==0) return nullptr;
        return Cast<UK2Node_DynamicCast>(Out->LinkedTo[0]->GetOwningNode());
    };
    auto* BeginCast=FindCastAfter(Begin); auto* EndCast=FindCastAfter(End);
    if(!BeginCast || !EndCast) return false;
    FGraph B{BP,Graph};
    auto Insert=[&](UK2Node_DynamicCast* Cast,bool bVisible,int X,int Y)
    {
        UEdGraphPin* Out=Cast->FindPin(TEXT("then"));
        if(!Out || Out->LinkedTo.Num()==0) return false;
        UEdGraphPin* OldInput=Out->LinkedTo[0];
        Schema()->BreakSinglePinLink(Out,OldInput);
        auto* Text=B.Get(TEXT("DoorPromptText"),X,Y-220);
        auto* TextBack=B.Get(TEXT("DoorPromptTextBack"),X,Y-40);
        auto* Set=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),X+240,Y);
        Link(Out,Pin(Set,TEXT("execute"))); Wire(Text,TEXT("DoorPromptText"),Set,TEXT("self"));
        Value(Set,TEXT("bNewVisibility"),bVisible?TEXT("true"):TEXT("false")); Value(Set,TEXT("bPropagateToChildren"),TEXT("false"));
        auto* SetBack=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),X+500,Y);
        Link(Pin(Set,TEXT("then")),Pin(SetBack,TEXT("execute"))); Wire(TextBack,TEXT("DoorPromptTextBack"),SetBack,TEXT("self"));
        Value(SetBack,TEXT("bNewVisibility"),bVisible?TEXT("true"):TEXT("false")); Value(SetBack,TEXT("bPropagateToChildren"),TEXT("false"));
        Link(Pin(SetBack,TEXT("then")),OldInput);
        Set->NodeComment=TEXT("DoorTextOverlapGenerated");
        return true;
    };
    return Insert(BeginCast,true,1800,1800) && Insert(EndCast,false,1800,2050);
}

static bool AddDoorDeniedFeedback(UBlueprint* BP)
{
    const bool OneSide=BP->GetName()==TEXT("BP_Door_OneSide");
    if (!OneSide && BP->GetName()!=TEXT("BP_Door_WithKey")) return true;
    UEdGraph* Graph=BP->UbergraphPages[0];
    for (UEdGraphNode* N:Graph->Nodes) if (N->NodeComment==TEXT("DoorDeniedFeedbackV1")) return true;
    UK2Node_InputKey* Key=nullptr;
    for (UEdGraphNode* N:Graph->Nodes)
        if (auto* K=Cast<UK2Node_InputKey>(N)) if (K->InputKey==EKeys::E) Key=K;
    if (!Key || Pin(Key,TEXT("Pressed"))->LinkedTo.Num()!=1) return false;
    FGraph B{BP,Graph};
    UK2Node_IfThenElse* Gate=nullptr;
    if (OneSide)
    {
        // Previously the blocked side never enabled input. Enable E there too,
        // but gate the original opening chain with the existing permission flag.
        for (UEdGraphNode* N:Graph->Nodes)
            if (auto* Branch=Cast<UK2Node_IfThenElse>(N))
                for (UEdGraphPin* P:Pin(Branch,TEXT("Condition"))->LinkedTo)
                    if (P->PinName==TEXT("othersideopened?") && Pin(Branch,TEXT("then"))->LinkedTo.Num())
                        Link(Pin(Branch,TEXT("else")),Pin(Branch,TEXT("then"))->LinkedTo[0]);
        auto* Old=Pin(Key,TEXT("Pressed"))->LinkedTo[0];
        Schema()->BreakSinglePinLink(Pin(Key,TEXT("Pressed")),Old);
        Gate=B.Branch(2200,2700);
        auto* Allowed=B.Get(TEXT("othersideopened?"),2000,2900);
        Wire(Allowed,TEXT("othersideopened?"),Gate,TEXT("Condition"));
        Link(Pin(Key,TEXT("Pressed")),Pin(Gate,TEXT("execute")));
        Link(Pin(Gate,TEXT("then")),Old);
    }
    else Gate=Cast<UK2Node_IfThenElse>(Pin(Key,TEXT("Pressed"))->LinkedTo[0]->GetOwningNode());
    if (!Gate || Pin(Gate,TEXT("else"))->LinkedTo.Num()) return false;
    auto SetLabels=[&](UEdGraphPin* Start,const TCHAR* Message,float Size,int Y)->UEdGraphPin*
    {
        UEdGraphPin* Tail=Start;
        int X=2600;
        for (const TCHAR* Name:{TEXT("DoorPromptText"),TEXT("DoorPromptTextBack")})
        {
            auto* Ref=B.Get(Name,X,Y-160);
            auto* Set=B.Call(UTextRenderComponent::StaticClass(),TEXT("K2_SetText"),X,Y);
            Link(Tail,Pin(Set,TEXT("execute"))); Wire(Ref,Name,Set,TEXT("self"));
            auto* Literal=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("MakeLiteralText"),X,Y-300);
            Pin(Literal,TEXT("Value"))->DefaultTextValue=FText::FromString(Message);
            Wire(Literal,TEXT("ReturnValue"),Set,TEXT("Value"));
            auto* Scale=B.Call(UTextRenderComponent::StaticClass(),TEXT("SetWorldSize"),X+260,Y);
            Exec(Set,Scale); Wire(Ref,Name,Scale,TEXT("self")); Value(Scale,TEXT("Value"),FString::SanitizeFloat(Size));
            Tail=Pin(Scale,TEXT("then")); X+=600;
        }
        return Tail;
    };
    auto* Tail=SetLabels(Pin(Gate,TEXT("else")),OneSide?TEXT("Cannot open from this side"):TEXT("Key required"),OneSide?5.0f:8.0f,3200);
    auto* Delay=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("RetriggerableDelay"),3900,3200);
    Delay->NodeComment=TEXT("DoorDeniedFeedbackV1");
    Link(Tail,Pin(Delay,TEXT("execute"))); Value(Delay,TEXT("Duration"),TEXT("1.5"));
    SetLabels(Pin(Delay,TEXT("then")),TEXT("press e to open"),8.0f,3700);
    // Opening successfully clears any still-running denial message immediately.
    auto* Success=Pin(Gate,TEXT("then"));
    auto OldSuccess=Success->LinkedTo;
    Success->BreakAllPinLinks();
    auto* Restore=SetLabels(Success,TEXT("press e to open"),8.0f,4200);
    for (auto* Old:OldSuccess) Link(Restore,Old);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return !bFailed;
}

static int32 GenerateDoorTextPrompts()
{
    bFailed=false;
    const TCHAR* Names[]={TEXT("BP_Door"),TEXT("BP_Door1"),TEXT("BP_Door2"),TEXT("BP_Door_OneSide"),TEXT("BP_Door_WithKey")};
    int32 Count=0;
    for(const TCHAR* Name:Names)
    {
        const FString Path=FString::Printf(TEXT("/Game/Actors/%s.%s"),Name,Name);
        auto* BP=LoadObject<UBlueprint>(nullptr,*Path);
        if(!BP)
        {
            UE_LOG(LogTemp,Warning,TEXT("DOOR_TEXT asset not found: %s"),*Path);
            continue;
        }
        if(!ConfigureDoorTextComponent(BP)) return 1;
        if(!Compile(BP)) return 2;
        if(!AddDoorTextTick(BP)) return 3;
        if(!AddDoorTextOverlap(BP)) return 4;
        if(!AddDoorDeniedFeedback(BP)) return 6;
        auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>();
        CDO->PrimaryActorTick.bCanEverTick=true;
        CDO->PrimaryActorTick.bStartWithTickEnabled=true;
        CDO->PrimaryActorTick.TickInterval=0.05f;
        if(!Compile(BP) || !Save(BP)) return 5;
        ++Count;
    }
    UE_LOG(LogTemp,Display,TEXT("DOOR_TEXT_GENERATED: %d door blueprints now own DoorPromptText TextRender components"),Count);
    return Count==0?5:0;
}
