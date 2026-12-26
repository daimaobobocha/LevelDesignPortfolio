// Adds an opt-in finish to the existing enemy patrol. Runtime remains Blueprint.
static int32 BuildKitchenPatrol()
{
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    if(!BP) return 1;
    UEdGraph* Patrol4=nullptr; UEdGraph* EventGraph=nullptr; UK2Node_CustomEvent* UpdateAI=nullptr;
    TArray<UEdGraph*> Graphs; BP->GetAllGraphs(Graphs);
    for(auto* G:Graphs)
    {
        if(G->GetName()==TEXT("Patrol4")) Patrol4=G;
        for(UEdGraphNode* N:G->Nodes)
        {
            if(N->NodeComment==TEXT("KitchenPatrolFinish_v1"))
            {
                UE_LOG(LogTemp,Display,TEXT("KITCHEN_PATROL already installed")); return 0;
            }
            if(auto* E=Cast<UK2Node_CustomEvent>(N)) if(E->CustomFunctionName==TEXT("UpdateAI")) {UpdateAI=E;EventGraph=G;}
        }
    }
    if(!Patrol4 || !UpdateAI) return 2;
    UK2Node_VariableSet* WaitSet=nullptr;
    for(UEdGraphNode* N:Patrol4->Nodes) if(N->GetName()==TEXT("K2Node_VariableSet_15")) WaitSet=Cast<UK2Node_VariableSet>(N);
    if(!WaitSet || WaitSet->VariableReference.GetMemberName()!=TEXT("PatrolWaitUntil")) return 3;
    if(Pin(WaitSet,TEXT("execute"))->LinkedTo.Num()!=1 || Pin(UpdateAI,TEXT("then"))->LinkedTo.Num()!=1) return 4;

    Var(BP,TEXT("bDisappearAtFourthPoint"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("bPatrolRouteFinished"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(BP,TEXT("bDisappearAtFourthPoint"),false);
    FBlueprintEditorUtils::SetBlueprintVariableCategory(BP,TEXT("bDisappearAtFourthPoint"),nullptr,FText::FromString(TEXT("Patrol Route")));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP)) return 5;

    FGraph P{BP,Patrol4};
    auto* Incoming=Pin(WaitSet,TEXT("execute"))->LinkedTo[0];
    auto* FinishBranch=P.Branch(WaitSet->NodePosX-200,WaitSet->NodePosY-400);
    FinishBranch->NodeComment=TEXT("KitchenPatrolFinish_v1");
    auto* Enabled=P.Get(TEXT("bDisappearAtFourthPoint"),FinishBranch->NodePosX-220,FinishBranch->NodePosY+100);
    Wire(Enabled,TEXT("bDisappearAtFourthPoint"),FinishBranch,TEXT("Condition"));
    Incoming->BreakLinkTo(Pin(WaitSet,TEXT("execute")));
    Link(Incoming,Pin(FinishBranch,TEXT("execute")));
    Wire(FinishBranch,TEXT("else"),WaitSet,TEXT("execute"));
    auto* Finished=P.Set(TEXT("bPatrolRouteFinished"),FinishBranch->NodePosX+220,FinishBranch->NodePosY);
    Value(Finished,TEXT("bPatrolRouteFinished"),TEXT("true")); Exec(FinishBranch,Finished);
    auto* Index=P.Set(TEXT("PatrolIndex"),Finished->NodePosX+240,Finished->NodePosY);
    Value(Index,TEXT("PatrolIndex"),TEXT("4")); Exec(Finished,Index);
    auto* Delay=P.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),Index->NodePosX+240,Index->NodePosY);
    auto* Wait=P.Get(TEXT("Wait_4"),Index->NodePosX+20,Index->NodePosY+160);
    Wire(Wait,TEXT("Wait_4"),Delay,TEXT("Duration")); Exec(Index,Delay);
    auto* Destroy=P.Call(AActor::StaticClass(),TEXT("K2_DestroyActor"),Delay->NodePosX+280,Delay->NodePosY);
    Exec(Delay,Destroy);

    FGraph E{BP,EventGraph};
    auto* Previous=Pin(UpdateAI,TEXT("then"))->LinkedTo[0];
    auto* Gate=E.Branch(UpdateAI->NodePosX+220,UpdateAI->NodePosY-160);
    Gate->NodeComment=TEXT("Stop AI updates during the final wait before despawning");
    auto* Done=E.Get(TEXT("bPatrolRouteFinished"),Gate->NodePosX-200,Gate->NodePosY+100);
    Wire(Done,TEXT("bPatrolRouteFinished"),Gate,TEXT("Condition"));
    Pin(UpdateAI,TEXT("then"))->BreakLinkTo(Previous);
    Exec(UpdateAI,Gate); Link(Pin(Gate,TEXT("else")),Previous);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP) || !Save(BP)) return 6;
    UE_LOG(LogTemp,Display,TEXT("KITCHEN_PATROL opt-in fourth-point success -> final wait -> Destroy Actor. Existing patrol preserved by default."));
    return bFailed?7:0;
}
