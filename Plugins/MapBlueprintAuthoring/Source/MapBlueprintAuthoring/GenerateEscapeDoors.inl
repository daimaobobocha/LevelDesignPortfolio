static int32 InstallPassageEvents(UBlueprint* Door);
static int32 BuildBalconyPassage()
{
    auto* Door=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Door.BP_Door"));
    return Door ? InstallPassageEvents(Door) : 1;
}

static int32 BuildEscapeDoors()
{
    auto* Player=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter.BP_ShooterCharacter"));
    auto* Door=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Door_OneSide.BP_Door_OneSide"));
    if(!Player || !Door)return 1;
    // The head socket's local X is vertical. The crouch event already preserves Y/Z.
    UK2Node_CallFunction* Move=nullptr;
    for(UEdGraph* Graph:Player->UbergraphPages)for(UEdGraphNode* Node:Graph->Nodes)
        if(auto* Event=Cast<UK2Node_Event>(Node); Event && Event->EventReference.GetMemberName()==TEXT("K2_OnStartCrouch"))
            for(auto* Next:Pin(Event,TEXT("then"))->LinkedTo) Move=Cast<UK2Node_CallFunction>(Next->GetOwningNode());
    if(!Move || Move->GetFunctionName()!=TEXT("K2_SetRelativeLocation") || !Move->FindPin(TEXT("NewLocation_X")))return 2;
    auto* Target=Pin(Move,TEXT("self"));
    if(Target->LinkedTo.Num()!=1 || Target->LinkedTo[0]->PinName!=TEXT("FirstPersonCamera"))return 3;
    Value(Move,TEXT("NewLocation_X"),TEXT("-100.0"));
    FBlueprintEditorUtils::MarkBlueprintAsModified(Player);
    if(!Compile(Player)||!Save(Player))return 4;

    return InstallPassageEvents(Door);
}

static int32 InstallPassageEvents(UBlueprint* Door)
{
    bool Changed=false;
    // Route the enemy through the door's existing visibility, collision, map and sound nodes.
    // Do not emulate player input or grant the one-way unlock.
    for(bool Open:{true,false})
    {
        const FName Name=Open?TEXT("EnemyPassageOpen"):TEXT("EnemyPassageClose");
        if(Door->GeneratedClass->FindFunctionByName(Name))continue;
        UEdGraphNode* Toggle=nullptr;
        for(UEdGraph* Graph:Door->UbergraphPages)for(UEdGraphNode* Node:Graph->Nodes)
        {
            auto* Call=Cast<UK2Node_CallFunction>(Node);
            if(!Call || Call->GetFunctionName()!=TEXT("SetCollisionEnabled"))continue;
            if((Pin(Call,TEXT("NewType"))->DefaultValue==TEXT("NoCollision"))!=Open)continue;
            for(auto* Self:Pin(Call,TEXT("self"))->LinkedTo)
                if(Self->PinName==TEXT("Cube") && Pin(Call,TEXT("execute"))->LinkedTo.Num()==1)
                    Toggle=Pin(Call,TEXT("execute"))->LinkedTo[0]->GetOwningNode();
        }
        if(!Toggle || !Cast<UK2Node_CallFunction>(Toggle) ||
            CastChecked<UK2Node_CallFunction>(Toggle)->GetFunctionName()!=TEXT("SetVisibility"))return 5;
        FGraph B{Door,Toggle->GetGraph()};
        auto* Event=B.Add<UK2Node_CustomEvent>(Toggle->NodePosX-350,Toggle->NodePosY-190);
        Event->CustomFunctionName=Name;Event->AllocateDefaultPins();
        Exec(Event,Toggle);
        Changed=true;
    }
    if(!Changed)return 0;
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Door);
    if(!Compile(Door)||!Save(Door))return 6;
    UE_LOG(LogTemp,Display,TEXT("ESCAPE_BLUEPRINTS passage events saved"));
    return bFailed?7:0;
}
