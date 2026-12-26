static int32 InspectEnemyPatrol()
{
    auto Root=MakeShared<FJsonObject>();
    for(const TCHAR* Path:{TEXT("/Game/Actors/BP_Action.BP_Action"),TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"),TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Enemy.ABP_Enemy"),TEXT("/Game/Gameplay/EnemyFootsteps/BP_AN_EnemyFootstep.BP_AN_EnemyFootstep")})
    {
        auto* BP=LoadObject<UBlueprint>(nullptr,Path); if(!BP) return 1;
        auto Obj=MakeShared<FJsonObject>();
        auto Defaults=MakeShared<FJsonObject>();
        for(const auto& V:BP->NewVariables)
            if(auto* P=FindFProperty<FProperty>(BP->GeneratedClass,V.VarName))
            {
                FString Value;P->ExportTextItem_Direct(Value,P->ContainerPtrToValuePtr<void>(BP->GeneratedClass->GetDefaultObject()),nullptr,nullptr,PPF_None);
                Defaults->SetStringField(V.VarName.ToString(),Value);
            }
        Obj->SetObjectField(TEXT("defaults"),Defaults);
        TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);
        TArray<TSharedPtr<FJsonValue>> Rows;
        for(UEdGraph* G:Graphs) for(UEdGraphNode* N:G->Nodes)
        {
            auto Row=MakeShared<FJsonObject>();Row->SetStringField(TEXT("graph"),G->GetName());Row->SetStringField(TEXT("node"),N->GetName());
            Row->SetStringField(TEXT("title"),N->GetNodeTitle(ENodeTitleType::ListView).ToString());Row->SetStringField(TEXT("class"),N->GetClass()->GetName());
            TArray<TSharedPtr<FJsonValue>> Pins;
            for(UEdGraphPin* P:N->Pins)
            {
                auto PinRow=MakeShared<FJsonObject>();PinRow->SetStringField(TEXT("name"),P->PinName.ToString());PinRow->SetStringField(TEXT("default"),P->DefaultValue);
                PinRow->SetStringField(TEXT("object"),GetPathNameSafe(P->DefaultObject));PinRow->SetStringField(TEXT("category"),P->PinType.PinCategory.ToString());
                TArray<TSharedPtr<FJsonValue>> Links;
                for(auto* L:P->LinkedTo)Links.Add(MakeShared<FJsonValueString>(L->GetOwningNode()->GetName()+TEXT(".")+L->PinName.ToString()));
                PinRow->SetArrayField(TEXT("links"),Links);Pins.Add(MakeShared<FJsonValueObject>(PinRow));
            }
            Row->SetArrayField(TEXT("pins"),Pins);Rows.Add(MakeShared<FJsonValueObject>(Row));
        }
        Obj->SetArrayField(TEXT("nodes"),Rows);Root->SetObjectField(BP->GetName(),Obj);
    }
    FString Json;FJsonSerializer::Serialize(Root,TJsonWriterFactory<>::Create(&Json));
    const FString Out=FPaths::Combine(FPlatformProcess::UserTempDir(),TEXT("RE01_EnemyBlueprintAudit.json"));
    if(!FFileHelper::SaveStringToFile(Json,*Out))return 2;
    UE_LOG(LogTemp,Display,TEXT("ENEMY_BLUEPRINT_AUDIT %s"),*Out);return 0;
}
