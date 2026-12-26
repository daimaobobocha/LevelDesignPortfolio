// Opt-in Blueprint behavior at the existing five-second lost-target decision.
static int32 BuildChaseDespawn()
{
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    if(!BP) return 1;
    TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);
    UEdGraph* Chase=nullptr;
    for(auto* G:Graphs) if(G->GetName()==TEXT("MainChase")) Chase=G;
    if(!Chase) return 2;
    for(UEdGraphNode* N:Chase->Nodes) if(N->NodeComment==TEXT("ChaseLostDespawn_v1")) return 0;
    UEdGraphNode* Lost=nullptr;UEdGraphNode* ReturnState=nullptr;
    for(UEdGraphNode* N:Chase->Nodes)
    {
        if(N->GetName()==TEXT("K2Node_IfThenElse_2")) Lost=N;
        if(N->GetName()==TEXT("K2Node_VariableSet_1")) ReturnState=N;
    }
    if(!Lost || !ReturnState || !Pin(Lost,TEXT("then"))->LinkedTo.Contains(Pin(ReturnState,TEXT("execute")))) return 3;
    Var(BP,TEXT("bDisappearWhenChaseLost"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(BP,TEXT("bDisappearWhenChaseLost"),false);
    FBlueprintEditorUtils::SetBlueprintVariableCategory(BP,TEXT("bDisappearWhenChaseLost"),nullptr,FText::FromString(TEXT("Patrol Route")));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP)) return 4;
    FGraph G{BP,Chase};
    auto* Branch=G.Branch(Lost->NodePosX+240,Lost->NodePosY-360);
    Branch->NodeComment=TEXT("ChaseLostDespawn_v1");
    auto* Enabled=G.Get(TEXT("bDisappearWhenChaseLost"),Branch->NodePosX-240,Branch->NodePosY+100);
    Wire(Enabled,TEXT("bDisappearWhenChaseLost"),Branch,TEXT("Condition"));
    Pin(Lost,TEXT("then"))->BreakLinkTo(Pin(ReturnState,TEXT("execute")));
    Exec(Lost,Branch);Wire(Branch,TEXT("else"),ReturnState,TEXT("execute"));
    auto* Finished=G.Set(TEXT("bPatrolRouteFinished"),Branch->NodePosX+240,Branch->NodePosY);
    Value(Finished,TEXT("bPatrolRouteFinished"),TEXT("true"));Exec(Branch,Finished);
    auto* Destroy=G.Call(AActor::StaticClass(),TEXT("K2_DestroyActor"),Finished->NodePosX+240,Finished->NodePosY);
    Exec(Finished,Destroy);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP) || !Save(BP)) return 5;
    UE_LOG(LogTemp,Display,TEXT("CHASE_DESPAWN installed at existing lost-target timeout; MoveTo failure/attack abort and default enemies preserved."));
    return bFailed?6:0;
}
