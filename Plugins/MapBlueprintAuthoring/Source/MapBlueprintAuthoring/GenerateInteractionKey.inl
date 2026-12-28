// Upgrade the placed blueprints in place, preserving their puzzle state and references.
static int32 BuildInteractionKey()
{
    bFailed=false;
    auto* Safe=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/CodeSafe/BP_CodeSafe.BP_CodeSafe"));
    auto* Panel=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/ElectricalBox/BP_ElectricalBox.BP_ElectricalBox"));
    auto* Pad=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/CodeSafe/WBP_CodeSafe.WBP_CodeSafe"));
    if(!Safe || !Panel || !Pad)return 1;
    for(auto* BP:{Safe,Panel})
    {
        UK2Node_InputKey* Old=nullptr;
        UK2Node_InputKey* Use=nullptr;
        for(UEdGraph* EventGraph:BP->UbergraphPages)for(UEdGraphNode* Node:EventGraph->Nodes)
            if(auto* Key=Cast<UK2Node_InputKey>(Node))
            {
                if(Key->InputKey==EKeys::F)Old=Key;
                if(Key->InputKey==EKeys::E)Use=Key;
            }
        if(BP==Safe && Old)
        {
            if(Use)return 2;
            Old->InputKey=EKeys::E;
            Old->ReconstructNode();
            Use=Old;
        }
        if(!Use){UE_LOG(LogTemp,Error,TEXT("Missing interaction input on %s"),*BP->GetName());return 3;}
        if(BP==Panel && Old)
        {
            auto* Pressed=Pin(Use,TEXT("Pressed"));
            auto* Previous=Pin(Old,TEXT("Pressed"));
            if(Pressed->LinkedTo.Num()!=1 || Previous->LinkedTo.Num()!=1)return 4;
            auto* Ready=Cast<UK2Node_IfThenElse>(Pressed->LinkedTo[0]->GetOwningNode());
            auto* Open=Previous->LinkedTo[0];
            auto* Call=Cast<UK2Node_CallFunction>(Open->GetOwningNode());
            if(!Ready || !Pin(Ready,TEXT("else"))->LinkedTo.IsEmpty() ||
               !Call || Call->GetFunctionName()!=TEXT("TryOpenPanel"))return 5;
            Previous->BreakLinkTo(Open);
            Link(Pin(Ready,TEXT("else")),Open);
            FBlueprintEditorUtils::RemoveNode(Panel,Old,true);
        }
        auto* Prompt=BP->SimpleConstructionScript->FindSCSNode(TEXT("InteractionText"));
        if(!Prompt)return 6;
        CastChecked<UTextRenderComponent>(Prompt->ComponentTemplate)->SetText(
            FText::FromString(BP==Panel?TEXT("press E to open"):TEXT("press E")));
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
        if(!Compile(BP))return 7;
    }
    bool HasExit=false;
    for(UEdGraph* Graph:Pad->FunctionGraphs)if(Graph->GetFName()==TEXT("OnKeyDown"))
        for(UEdGraphNode* Node:Graph->Nodes)
            if(auto* Call=Cast<UK2Node_CallFunction>(Node);Call && Call->GetFunctionName()==TEXT("EqualEqual_KeyKey"))
            {
                auto* Key=Pin(Call,TEXT("B"));
                if(Key->DefaultValue==TEXT("F") || Key->DefaultValue==TEXT("(KeyName=F)"))Value(Call,TEXT("B"),TEXT("E"));
                HasExit|=Key->DefaultValue==TEXT("E") || Key->DefaultValue==TEXT("(KeyName=E)");
            }
    if(!HasExit)return 8;
    FBlueprintEditorUtils::MarkBlueprintAsModified(Pad);
    return Compile(Pad) && Save(Pad) && Save(Safe) && Save(Panel) ? 0 : 9;
}
