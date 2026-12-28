// Use one gameplay deadline. Only this patrol monitors kitchen entry, and only
// between the first outward bathroom crossing and the reveal.
static constexpr auto KitchenRevealSeconds=TEXT("10.0");
static int32 InstallKitchenDeadline(UBlueprint* Enemy,UEdGraphNode* Done,UEdGraphNode* Reveal)
{
    Var(Enemy,TEXT("KitchenEncounterStart"),UEdGraphSchema_K2::PC_Real,TEXT("0"));
    if(!Compile(Enemy))return 6;
    FGraph B{Enemy,Done->GetGraph()};
    auto* Clock=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("GetGameTimeInSeconds"),1400,-4250);
    auto* Start=B.Set(TEXT("KitchenEncounterStart"),1730,-4550);
    Start->NodeComment=TEXT("KitchenDeadline_v1");Exec(Done,Start);
    Wire(Clock,TEXT("ReturnValue"),Start,TEXT("KitchenEncounterStart"));
    auto* Sample=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),2010,-4550);
    Value(Sample,TEXT("Duration"),TEXT("0.0"));Exec(Start,Sample);
    auto* P=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),1880,-4170);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),2250,-4320);
    Wire(P,TEXT("ReturnValue"),Valid,TEXT("Object"));
    auto* Check=B.Branch(2490,-4550);Exec(Sample,Check);Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    Wire(Check,TEXT("else"),Sample,TEXT("execute"));

    // Room 101 in both maps. Test the player's feet like BP_MapRoom, without
    // depending on prior map discovery or on whether the map UI is open.
    auto* Pos=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),2190,-4120);
    Wire(P,TEXT("ReturnValue"),Pos,TEXT("self"));
    auto* Capsule=B.Get(TEXT("CapsuleComponent"),2190,-3850,ACharacter::StaticClass());
    Wire(P,TEXT("ReturnValue"),Capsule,TEXT("self"));
    auto* Half=B.Call(UCapsuleComponent::StaticClass(),TEXT("GetScaledCapsuleHalfHeight"),2420,-3850);
    Wire(Capsule,TEXT("CapsuleComponent"),Half,TEXT("self"));
    auto* Offset=B.Call(UKismetMathLibrary::StaticClass(),TEXT("MakeVector"),2700,-3850);
    Wire(Half,TEXT("ReturnValue"),Offset,TEXT("Z"));
    auto* Feet=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_VectorVector"),2940,-4140);
    Wire(Pos,TEXT("ReturnValue"),Feet,TEXT("A"));Wire(Offset,TEXT("ReturnValue"),Feet,TEXT("B"));
    auto* Inside=B.Call(UKismetMathLibrary::StaticClass(),TEXT("IsPointInBox"),3170,-4190);
    Inside->NodeComment=TEXT("101 Kitchen");
    Wire(Feet,TEXT("ReturnValue"),Inside,TEXT("Point"));
    Value(Inside,TEXT("BoxOrigin"),TEXT("320,1080,294.995"));
    Value(Inside,TEXT("BoxExtent"),TEXT("279.9,379.9,194.995"));
    auto* Entered=B.Branch(3480,-4550);Exec(Check,Entered);
    Wire(Inside,TEXT("ReturnValue"),Entered,TEXT("Condition"));
    // Removing the dormant actor also removes it from the threat manager.
    auto* Cancel=B.Call(AActor::StaticClass(),TEXT("K2_DestroyActor"),3750,-4860);Exec(Entered,Cancel);

    auto* Now=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("GetGameTimeInSeconds"),3450,-3800);
    auto* Began=B.Get(TEXT("KitchenEncounterStart"),3450,-3610);
    auto* Elapsed=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),3710,-3800);
    Wire(Now,TEXT("ReturnValue"),Elapsed,TEXT("A"));Wire(Began,TEXT("KitchenEncounterStart"),Elapsed,TEXT("B"));
    auto* Left=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),3950,-3800);
    Value(Left,TEXT("A"),KitchenRevealSeconds);Wire(Elapsed,TEXT("ReturnValue"),Left,TEXT("B"));
    auto Deadline=[&](const TCHAR* Seconds,int X)
    {
        auto* Test=B.Call(UKismetMathLibrary::StaticClass(),TEXT("LessEqual_DoubleDouble"),X,-4150);
        Wire(Left,TEXT("ReturnValue"),Test,TEXT("A"));Value(Test,TEXT("B"),Seconds);
        auto* Gate=B.Branch(X,-4500);Wire(Test,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        return Gate;
    };
    auto* Expired=Deadline(TEXT("0.0"),4210);
    Wire(Entered,TEXT("else"),Expired,TEXT("execute"));Exec(Expired,Reveal);
    auto* Warn=Deadline(TEXT("5.0"),4500);
    Wire(Expired,TEXT("else"),Warn,TEXT("execute"));Wire(Warn,TEXT("else"),Sample,TEXT("execute"));
    auto* Active=B.Get(TEXT("bSpawnWarningPending"),4750,-4200);
    auto* Once=B.Branch(4800,-4500);Exec(Warn,Once);
    Wire(Active,TEXT("bSpawnWarningPending"),Once,TEXT("Condition"));Exec(Once,Sample);
    auto* Pending=B.Set(TEXT("bSpawnWarningPending"),5080,-4450);
    Wire(Once,TEXT("else"),Pending,TEXT("execute"));Value(Pending,TEXT("bSpawnWarningPending"),TEXT("true"));
    Exec(Pending,Sample);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Enemy);
    return !bFailed && Compile(Enemy) && Save(Enemy) ? 0 : 7;
}

static int32 BuildBathroomExitEncounter()
{
    auto* Enemy=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    if(!Enemy)return 1;
    UEdGraphNode* Gate=nullptr;
    UK2Node_VariableSet* ExistingExit=nullptr;
    for(UEdGraph* Graph:Enemy->UbergraphPages)for(UEdGraphNode* N:Graph->Nodes)
    {
        if(N->NodeComment==TEXT("KitchenDeadline_v1"))
        {
            // Existing graphs compute remaining time as deadline - (now - KitchenEncounterStart).
            for(UEdGraphNode* Node:Graph->Nodes)
            {
                auto* Start=Cast<UK2Node_VariableGet>(Node);
                if(!Start || Start->VariableReference.GetMemberName()!=TEXT("KitchenEncounterStart"))continue;
                auto SubtractFrom=[](UEdGraphPin* Out)->UK2Node_CallFunction*
                {
                    if(!Out || Out->LinkedTo.Num()!=1 || Out->LinkedTo[0]->PinName!=TEXT("B"))return nullptr;
                    auto* Op=Cast<UK2Node_CallFunction>(Out->LinkedTo[0]->GetOwningNode());
                    return Op && Op->GetFunctionName()==TEXT("Subtract_DoubleDouble") ? Op : nullptr;
                };
                auto* Elapsed=SubtractFrom(Start->FindPin(TEXT("KitchenEncounterStart")));
                auto* Left=Elapsed ? SubtractFrom(Elapsed->FindPin(TEXT("ReturnValue"))) : nullptr;
                if(!Left || !Pin(Left,TEXT("A"))->LinkedTo.IsEmpty())continue;
                if(Pin(Left,TEXT("A"))->DefaultValue==KitchenRevealSeconds)return 0;
                Value(Left,TEXT("A"),KitchenRevealSeconds);
                FBlueprintEditorUtils::MarkBlueprintAsModified(Enemy);
                return !bFailed && Compile(Enemy) && Save(Enemy) ? 0 : 10;
            }
            UE_LOG(LogTemp,Error,TEXT("Kitchen deadline calculation missing"));
            return 11;
        }
        if(auto* S=Cast<UK2Node_VariableSet>(N); S && S->VariableReference.GetMemberName()==TEXT("bBathroomExitTriggered"))ExistingExit=S;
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
    if(ExistingExit)
    {
        auto* Grace=Cast<UK2Node_CallFunction>(Next(ExistingExit));
        auto* Pending=Cast<UK2Node_VariableSet>(Next(Grace));
        auto* Delay=Cast<UK2Node_CallFunction>(Next(Pending));
        auto* Reveal=Cast<UK2Node_CallFunction>(Next(Delay));
        if(!Grace || Grace->GetFunctionName()!=TEXT("Delay") ||
           !Pending || Pending->VariableReference.GetMemberName()!=TEXT("bSpawnWarningPending") ||
           !Delay || Delay->GetFunctionName()!=TEXT("Delay") ||
           !Reveal || Reveal->GetFunctionName()!=TEXT("SetActorHiddenInGame"))return 8;
        FBlueprintEditorUtils::RemoveNode(Enemy,Grace,true);
        return InstallKitchenDeadline(Enemy,ExistingExit,Reveal);
    }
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
    Pending->NodePosX=2050;Pending->NodePosY=-3100;
    Wire(Filter,TEXT("else"),Pending,TEXT("execute"));Exec(Pending,WarningDelay);
    auto* Reveal=Next(WarningDelay);
    return Reveal ? InstallKitchenDeadline(Enemy,Done,Reveal) : 5;
}
