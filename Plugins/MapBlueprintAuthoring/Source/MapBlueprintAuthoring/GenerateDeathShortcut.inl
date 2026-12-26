// Author ordinary Blueprint input nodes; no runtime C++ dependency.
static int32 BuildDeathShortcut()
{
    auto* Player=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter.BP_ShooterCharacter"));
    if(!Player) return 1;
    UEdGraph* DeathGraph=nullptr;
    UK2Node_InputKey* Existing=nullptr;
    for(UEdGraph* Graph:Player->UbergraphPages)
        for(UEdGraphNode* Node:Graph->Nodes)
        {
            if(auto* Event=Cast<UK2Node_CustomEvent>(Node))
                if(Event->CustomFunctionName==TEXT("Die")) DeathGraph=Graph;
            if(auto* Key=Cast<UK2Node_InputKey>(Node))
                if(Key->InputKey==EKeys::Zero)
                {
                    if(Existing || Key->NodeComment!=TEXT("DeathShortcutZero"))
                    {
                        UE_LOG(LogTemp,Error,TEXT("Zero already has another binding; preserving it."));
                        return 2;
                    }
                    Existing=Key;
                }
        }
    if(!DeathGraph) return 3;
    if(Existing)
    {
        UE_LOG(LogTemp,Display,TEXT("DEATH_SHORTCUT already installed"));
        return 0;
    }
    int32 Y=0;
    for(UEdGraphNode* Node:DeathGraph->Nodes) Y=FMath::Max(Y,Node->NodePosY+500);
    FGraph B{Player,DeathGraph};
    auto* Key=B.Add<UK2Node_InputKey>(0,Y);
    Key->InputKey=EKeys::Zero;
    Key->bConsumeInput=true;
    Key->bExecuteWhenPaused=false; // Keep password 0000 and paused UI usable.
    Key->NodeComment=TEXT("DeathShortcutZero");
    Key->AllocateDefaultPins();
    auto* Die=B.SelfCall(TEXT("Die"),300,Y);
    Die->NodeComment=TEXT("Use existing death screen and checkpoint flow");
    Wire(Key,TEXT("Pressed"),Die,TEXT("execute"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Player);
    if(!Compile(Player) || !Save(Player)) return 4;
    UE_LOG(LogTemp,Display,TEXT("DEATH_SHORTCUT Zero Pressed -> existing Die event; disabled while paused"));
    return bFailed?5:0;
}
