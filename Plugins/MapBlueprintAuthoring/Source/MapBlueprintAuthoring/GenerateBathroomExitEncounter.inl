// Insert one wait in the existing BeginPlay chain. The placed patrol retains all
// of its route references. No timers or recurring checks survive the crossing.
static int32 BuildBathroomExitEncounter()
{
    auto* Enemy=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    if(!Enemy)return 1;
    UEdGraphNode* Gate=nullptr;
    for(UEdGraph* Graph:Enemy->UbergraphPages)for(UEdGraphNode* N:Graph->Nodes)
    {
        if(N->NodeComment==TEXT("BathroomExitEncounter_v1"))return 0;
        if(N->NodeComment==TEXT("SpawnWarning5Seconds_v1"))Gate=N;
    }
    if(!Gate)return 2;
    Var(Enemy,TEXT("bWaitForBathroomExit"),UEdGraphSchema_K2::PC_Boolean,TEXT("true"));
    Var(Enemy,TEXT("bAtBathroomSide"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(Enemy,TEXT("bBathroomExitTriggered"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Enemy,TEXT("bWaitForBathroomExit"),false);
    if(!Compile(Enemy))return 3;
    auto Next=[](UEdGraphNode* N)->UEdGraphNode*
    {
        auto* P=N?N->FindPin(TEXT("then")):nullptr;
        return P && P->LinkedTo.Num()==1 ? P->LinkedTo[0]->GetOwningNode() : nullptr;
    };
    auto* Pending=Cast<UK2Node_VariableSet>(Next(Gate));
    auto* Hide=Next(Pending);
    auto* Stop=Cast<UK2Node_CallFunction>(Next(Next(Hide)));
    auto* WarningDelay=Cast<UK2Node_CallFunction>(Next(Stop));
    if(!Pending || Pending->VariableReference.GetMemberName()!=TEXT("bSpawnWarningPending") ||
        !Stop || Stop->GetFunctionName()!=TEXT("DisableMovement") ||
        !WarningDelay || WarningDelay->GetFunctionName()!=TEXT("Delay"))return 4;

    // Hide and disable immediately, but leave the warning manager idle.
    FGraph B{Enemy,Gate->GetGraph()};
    Pin(Gate,TEXT("then"))->BreakAllPinLinks();
    Pin(Pending,TEXT("then"))->BreakAllPinLinks();
    Pin(Stop,TEXT("then"))->BreakAllPinLinks();
    Exec(Gate,Hide);
    auto* Patrol=B.Call(AActor::StaticClass(),TEXT("ActorHasTag"),-900,-2850);
    Value(Patrol,TEXT("Tag"),TEXT("LivingRoomPatrol"));
    auto* Wait=B.Get(TEXT("bWaitForBathroomExit"),-900,-2660);
    auto* Both=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),-600,-2800);
    Wire(Patrol,TEXT("ReturnValue"),Both,TEXT("A"));Wire(Wait,TEXT("bWaitForBathroomExit"),Both,TEXT("B"));
    auto* Filter=B.Branch(-350,-3100);Filter->NodeComment=TEXT("BathroomExitEncounter_v1");
    Exec(Stop,Filter);Wire(Both,TEXT("ReturnValue"),Filter,TEXT("Condition"));
    auto Delay=[&](const TCHAR* Seconds,int X)
    {
        auto* N=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),X,-3100);
        Value(N,TEXT("Duration"),Seconds);return N;
    };
    auto* Sample=Delay(TEXT("0.05"),-50);Exec(Filter,Sample);
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),-100,-2640);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),180,-2870);
    Wire(Player,TEXT("ReturnValue"),Valid,TEXT("Object"));
    auto* Check=B.Branch(450,-3100);Exec(Sample,Check);Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    auto* Pos=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),180,-2570);
    Wire(Player,TEXT("ReturnValue"),Pos,TEXT("self"));
    // Both house maps use the same 140 cm doorway at (619,151,310).
    // Adjacent strips test the capsule center, including crouched players.
    auto Side=[&](const TCHAR* Origin,int Y)
    {
        auto* N=B.Call(UKismetMathLibrary::StaticClass(),TEXT("IsPointInBox"),550,Y);
        Wire(Pos,TEXT("ReturnValue"),N,TEXT("Point"));
        Value(N,TEXT("BoxOrigin"),Origin);Value(N,TEXT("BoxExtent"),TEXT("90,70,115"));
        return N;
    };
    auto* Inside=Side(TEXT("529,151,310"),-2450);
    auto* Outside=Side(TEXT("709,151,310"),-2750);
    auto* Last=B.Get(TEXT("bAtBathroomSide"),600,-2870);
    auto* Cross=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),890,-2800);
    Wire(Last,TEXT("bAtBathroomSide"),Cross,TEXT("A"));Wire(Outside,TEXT("ReturnValue"),Cross,TEXT("B"));
    auto* Exit=B.Branch(1150,-3100);Exec(Check,Exit);Wire(Cross,TEXT("ReturnValue"),Exit,TEXT("Condition"));
    auto* Remember=B.Set(TEXT("bAtBathroomSide"),1180,-2450);
    Wire(Exit,TEXT("else"),Remember,TEXT("execute"));Wire(Inside,TEXT("ReturnValue"),Remember,TEXT("bAtBathroomSide"));
    auto* Reset=B.Set(TEXT("bAtBathroomSide"),400,-3400);Value(Reset,TEXT("bAtBathroomSide"),TEXT("false"));
    Wire(Check,TEXT("else"),Reset,TEXT("execute"));Exec(Reset,Sample);Exec(Remember,Sample);
    auto* Done=B.Set(TEXT("bBathroomExitTriggered"),1450,-3100);
    Value(Done,TEXT("bBathroomExitTriggered"),TEXT("true"));Exec(Exit,Done);
    auto* Grace=Delay(TEXT("3.0"),1750);Exec(Done,Grace);
    Pending->NodePosX=2050;Pending->NodePosY=-3100;
    Exec(Grace,Pending);Wire(Filter,TEXT("else"),Pending,TEXT("execute"));Exec(Pending,WarningDelay);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Enemy);
    if(bFailed || !Compile(Enemy) || !Save(Enemy))return 5;
    return 0;
}
