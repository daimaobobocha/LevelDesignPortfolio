// Editor authoring only: the resulting runtime logic is ordinary Blueprint.
static int32 BuildEnemyContactDeath()
{
    auto* Enemy=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    auto* Player=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter.BP_ShooterCharacter"));
    if(!Enemy || !Player) return 1;
    TArray<UEdGraph*> Graphs; Enemy->GetAllGraphs(Graphs);
    UEdGraph* Chase=nullptr; UEdGraph* EventGraph=nullptr; bool Installed=false;
    for(auto* G:Graphs)
    {
        if(G->GetName()==TEXT("MainChase")) Chase=G;
        if(G->GetName()==TEXT("EventGraph")) EventGraph=G;
        for(UEdGraphNode* N:G->Nodes) if(N->NodeComment==TEXT("EnemyContactDeath_v1")) Installed=true;
    }
    if(!Chase || !EventGraph) return 2;
    if(!Installed)
    {
        UEdGraphNode* Damage=nullptr;
        for(UEdGraphNode* N:Chase->Nodes) if(N->GetName()==TEXT("K2Node_CallFunction_16")) Damage=N;
        if(!Damage || CastChecked<UK2Node_CallFunction>(Damage)->GetFunctionName()!=TEXT("ApplyDamage")) return 3;
        FGraph B{Enemy,Chase};
        auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),Damage->NodePosX,Damage->NodePosY+350);
        auto* Cast=PureCast(B,Player->GeneratedClass,Pin(PC,TEXT("ReturnValue")),Damage->NodePosX+250,Damage->NodePosY+350);
        auto* Die=B.Call(Player->GeneratedClass,TEXT("Die"),Damage->NodePosX,Damage->NodePosY-200);
        Die->NodeComment=TEXT("EnemyContactDeath_v1"); Link(Cast->GetCastResultPin(),Pin(Die,TEXT("self")));
        auto Before=Pin(Damage,TEXT("execute"))->LinkedTo; auto After=Pin(Damage,TEXT("then"))->LinkedTo;
        Pin(Damage,TEXT("execute"))->BreakAllPinLinks(); Pin(Damage,TEXT("then"))->BreakAllPinLinks();
        for(auto* P:Before) Link(P,Pin(Die,TEXT("execute")));
        for(auto* P:After) Link(Pin(Die,TEXT("then")),P);
        Damage->NodeComment=TEXT("Legacy incremental damage - disconnected; enemy attack now triggers Die");
        FGraph E{Enemy,EventGraph};
        auto* Hit=E.Event(AActor::StaticClass(),TEXT("ReceiveHit"),0,7000);
        auto* HitCast=E.Add<UK2Node_DynamicCast>(300,7000); HitCast->TargetType=Player->GeneratedClass; HitCast->AllocateDefaultPins();
        Exec(Hit,HitCast); Link(Pin(Hit,TEXT("Other")),HitCast->GetCastSourcePin());
        auto* HP=E.Get(TEXT("Health"),300,7300);
        auto* Positive=E.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),600,7300); Wire(HP,TEXT("Health"),Positive,TEXT("A")); Value(Positive,TEXT("B"),TEXT("0"));
        auto* Alive=E.Branch(650,7000); Exec(HitCast,Alive); Wire(Positive,TEXT("ReturnValue"),Alive,TEXT("Condition"));
        auto* TouchDie=E.Call(Player->GeneratedClass,TEXT("Die"),950,7000); Exec(Alive,TouchDie); Link(HitCast->GetCastResultPin(),Pin(TouchDie,TEXT("self")));
        Hit->NodeComment=TEXT("Living enemy physically touching player triggers existing checkpoint death flow");
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Enemy);
        if(!Compile(Enemy) || !Save(Enemy)) return 4;
    }
    for(const TCHAR* Path:{TEXT("/Game/UI_ShooterBulletCounter.UI_ShooterBulletCounter"),TEXT("/Game/Variant_Shooter/UI/UI_ShooterBulletCounter.UI_ShooterBulletCounter")})
    {
        auto* HUD=LoadObject<UWidgetBlueprint>(nullptr,Path); if(!HUD) return 5;
        HUD->WidgetTree->ForEachWidget([](UWidget* W){ UE_LOG(LogTemp,Display,TEXT("HUD_WIDGET %s class=%s parent=%s"),*W->GetName(),*W->GetClass()->GetName(),*GetNameSafe(W->GetParent())); });
        auto* Life=HUD->WidgetTree->FindWidget(TEXT("LifeBar")); if(!Life) return 6;
        Life->SetVisibility(ESlateVisibility::Collapsed);
        // Hide the dedicated health frame too, preserving score, crosshair and damage overlay.
        auto* Frame=Life->GetParent(); auto* HealthBox=Frame?Frame->GetParent():nullptr;
        if(!Frame || Frame->GetName()!=TEXT("Border_0") || !HealthBox || HealthBox->GetName()!=TEXT("SizeBox_46")) return 9;
        HealthBox->SetVisibility(ESlateVisibility::Collapsed);
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(HUD);
        if(!Compile(HUD) || !Save(HUD)) return 7;
    }
    UE_LOG(LogTemp,Display,TEXT("ENEMY_CONTACT_DEATH complete; chase timeout unchanged; internal HP and checkpoint UI update interface preserved."));
    return bFailed?8:0;
}
