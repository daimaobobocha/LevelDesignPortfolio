// Add display-only Blueprint logic. Unknown IDs retain the existing generic prompts.
static bool AddKeyNames(UBlueprint* BP, bool Door)
{
    const TCHAR* Fn=TEXT("RefreshNamedKeyPrompt");
    for (UEdGraph* G:BP->FunctionGraphs) if (G->GetFName()==Fn) return true;
    auto* Graph=Function(BP,Fn);
    if (!Compile(BP)) return false;
    FGraph B{BP,Graph};
    const TCHAR* Index=Door?TEXT("DoorIndex"):TEXT("KeyIndex");
    auto* Id=B.Get(Index,0,320);
    auto Match=[&](int Number,int Y)
    {
        auto* Eq=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_IntInt"),220,Y);
        Wire(Id,Index,Eq,TEXT("A")); Value(Eq,TEXT("B"),FString::FromInt(Number));
        return Eq;
    };
    auto* Storage=Match(1,240);
    auto* Garage=Match(2,430);
    auto* Known=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),490,220);
    Wire(Storage,TEXT("ReturnValue"),Known,TEXT("A"));
    Wire(Garage,TEXT("ReturnValue"),Known,TEXT("B"));
    auto* Gate=B.Branch(730,0); Exec(B.Entry(),Gate);
    Wire(Known,TEXT("ReturnValue"),Gate,TEXT("Condition"));
    auto* Label=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectText"),740,480);
    Wire(Storage,TEXT("ReturnValue"),Label,TEXT("bPickA"));
    Pin(Label,TEXT("A"))->DefaultTextValue=FText::FromString(Door?TEXT("Requires Storage Room Key"):TEXT("Storage Room Key\nPress E"));
    Pin(Label,TEXT("B"))->DefaultTextValue=FText::FromString(Door?TEXT("Requires Garage Key"):TEXT("Garage Key\nPress E"));
    if (Door)
    {
        auto* Open=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectText"),1100,440);
        auto* State=B.Get(TEXT("Unlocked?"),780,770);
        Wire(State,TEXT("Unlocked?"),Open,TEXT("bPickA"));
        Pin(Open,TEXT("A"))->DefaultTextValue=FText::FromString(TEXT("press e to open"));
        Wire(Label,TEXT("ReturnValue"),Open,TEXT("B")); Label=Open;
    }
    UEdGraphNode* Tail=Gate;
    auto Write=[&](const TCHAR* Component,int X)
    {
        auto* Ref=B.Get(Component,X,220);
        auto* Set=B.Call(UTextRenderComponent::StaticClass(),TEXT("K2_SetText"),X,0);
        Exec(Tail,Set); Wire(Ref,Component,Set,TEXT("self"));
        Wire(Label,TEXT("ReturnValue"),Set,TEXT("Value")); Tail=Set;
    };
    if (Door) { Write(TEXT("DoorPromptText"),1450); Write(TEXT("DoorPromptTextBack"),1800); }
    else Write(TEXT("KeyPromptText"),1150);

    // Reapply after the original denied message and its delayed reset, including
    // the case where the player acquired the key while that delay was active.
    TArray<UEdGraphNode*> Hooks;
    bool Begin=false;
    int Unlocks=0, Feedback=0;
    TArray<UEdGraph*> Graphs;
    BP->GetAllGraphs(Graphs);
    for (auto* G:Graphs) for (UEdGraphNode* N:G->Nodes)
    {
        if (auto* E=Cast<UK2Node_Event>(N))
            if (E->EventReference.GetMemberName()==TEXT("ReceiveBeginPlay")) { Hooks.Add(E); Begin=true; }
        if (!Door) continue;
        if (auto* V=Cast<UK2Node_VariableSet>(N))
            if (V->VariableReference.GetMemberName()==TEXT("Unlocked?")) { Hooks.Add(V); ++Unlocks; }
        auto* Call=Cast<UK2Node_CallFunction>(N);
        if (!Call || Call->FunctionReference.GetMemberName()!=TEXT("SetWorldSize")) continue;
        for (auto* P:Pin(Call,TEXT("self"))->LinkedTo)
            if (P->PinName==TEXT("DoorPromptTextBack")) { Hooks.Add(Call); ++Feedback; }
    }
    UE_LOG(LogTemp,Display,TEXT("NAMED_PROMPTS %s unlocks=%d feedback=%d"),*BP->GetName(),Unlocks,Feedback);
    if (Door && (!Unlocks || Feedback!=3)) return false;
    if (!Begin)
    {
        FGraph EventsGraph{BP,BP->UbergraphPages[0]};
        Hooks.Add(EventsGraph.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,6500));
    }
    for (auto* Hook:Hooks)
    {
        auto* Out=Pin(Hook,TEXT("then"));
        auto Old=Out->LinkedTo;
        Out->BreakAllPinLinks();
        FGraph Host{BP,Hook->GetGraph()};
        auto* Refresh=Host.SelfCall(Fn,Hook->NodePosX+260,Hook->NodePosY-160);
        Link(Out,Pin(Refresh,TEXT("execute")));
        for (auto* Next:Old) Link(Pin(Refresh,TEXT("then")),Next);
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP);
}

static int32 BuildKeyNames()
{
    auto* Key=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Key.BP_Key"));
    auto* Door=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Door_WithKey.BP_Door_WithKey"));
    if (!Key || !Door || !AddKeyNames(Key,false) || !AddKeyNames(Door,true)) return 1;
    return Save(Key) && Save(Door) ? 0 : 2;
}
