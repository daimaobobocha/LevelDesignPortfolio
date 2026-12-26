static int32 BuildChaseTuning()
{
    auto* Enemy=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    auto* Audio=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/ChaseAudio/BP_ChaseAudioManager.BP_ChaseAudioManager"));
    if(!Enemy || !Audio)return 1;
    TArray<UEdGraph*> Graphs;Enemy->GetAllGraphs(Graphs);bool Found=false;
    for(auto* G:Graphs) if(G->GetName()==TEXT("MainChase"))
        for(UEdGraphNode* N:G->Nodes) if(N->GetName()==TEXT("K2Node_PromotableOperator_1"))
        {
            if(Pin(N,TEXT("B"))->LinkedTo.Num()!=0)return 2;
            Value(N,TEXT("B"),TEXT("10.0"));
            N->NodeComment=TEXT("Lose sight for 10 continuous seconds before ending chase; reacquisition resets LastSeenTime");Found=true;
        }
    if(!Found)return 3;
    FBlueprintEditorUtils::MarkBlueprintAsModified(Enemy);
    if(!Compile(Enemy)||!Save(Enemy))return 4;
    const int32 Index=FBlueprintEditorUtils::FindNewVariableIndex(Audio,TEXT("ChaseVolume"));if(Index==INDEX_NONE)return 5;
    Audio->NewVariables[Index].DefaultValue=TEXT("1.0");
    auto* Property=FindFProperty<FDoubleProperty>(Audio->GeneratedClass,TEXT("ChaseVolume"));if(!Property)return 6;
    Property->SetPropertyValue_InContainer(Audio->GeneratedClass->GetDefaultObject(),1.0);
    FBlueprintEditorUtils::MarkBlueprintAsModified(Audio);
    if(!Compile(Audio)||!Save(Audio))return 7;
    UE_LOG(LogTemp,Display,TEXT("CHASE_TUNING lost-target timeout=10 seconds ChaseVolume=1.0"));
    return bFailed?8:0;
}
