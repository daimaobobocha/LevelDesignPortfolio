// Surgical migration: update existing UMG positions and the player projection.
// Do not rebuild room/door logic, level instances, labels, or the input Blueprint.
static int32 FixProjection()
{
    const FString Dir=FPaths::ProjectDir()/TEXT("Tools/MapAuthoring/Generated");
    const FString RoomDir=Dir/TEXT("Exploration");
    FString Json;
    if(!FFileHelper::LoadFileToString(Json,*(RoomDir/TEXT("exploration_layout.json")))) return 1;
    TSharedPtr<FJsonObject> Layout;
    if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Layout) ||
       Layout->GetStringField(TEXT("projection"))!=TEXT("top_down_y_up_x_left")) return 2;
    auto* BP=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/Map/WBP_FullMap.WBP_FullMap"));
    if(!BP || !BP->WidgetTree) return 3;

    // Validate every expected widget before importing or saving any assets.
    auto Widget=[&](const FString& Name)->UWidget* { return BP->WidgetTree->FindWidget(*Name); };
    auto HasSlot=[&](const FString& Name)->bool
    {
        UWidget* W=Widget(Name);
        if(W && Cast<UCanvasPanelSlot>(W->Slot)) return true;
        UE_LOG(LogTemp,Error,TEXT("MAP_PROJECTION missing canvas widget %s"),*Name);
        return false;
    };
    for(const auto& Entry:Layout->GetArrayField(TEXT("rooms")))
    {
        const int Id=Entry->AsObject()->GetIntegerField(TEXT("id"));
        if(!HasSlot(FString::Printf(TEXT("RoomPanel_%d"),Id)) ||
           !HasSlot(FString::Printf(TEXT("RoomImage_%d"),Id)) ||
           !HasSlot(FString::Printf(TEXT("RoomName_%d"),Id)) ||
           !Cast<UImage>(Widget(FString::Printf(TEXT("RoomImage_%d"),Id))) ||
           !IFileManager::Get().FileExists(*(RoomDir/FString::Printf(TEXT("Room%d.png"),Id)))) return 4;
    }
    int SideIndex=0;
    for(const auto& Entry:Layout->GetArrayField(TEXT("doors")))
        for(const auto& Side:Entry->AsObject()->GetArrayField(TEXT("sides")))
            if(!HasSlot(FString::Printf(TEXT("DoorMarker_%02d"),SideIndex++))) return 5;
    for(int Floor=1;Floor<=2;++Floor)
        if(!IFileManager::Get().FileExists(*(Dir/FString::Printf(TEXT("Floor%d.png"),Floor)))) return 6;

    UEdGraph* Graph=nullptr;
    for(UEdGraph* G:BP->FunctionGraphs) if(G->GetFName()==TEXT("RefreshMap")) Graph=G;
    if(!Graph) return 7;
    auto FindProjection=[&](UK2Node_VariableGet*& Bound,UK2Node_CallFunction*& Subtract,UEdGraphPin*& WorldX)->bool
    {
        int Matches=0;
        for(UEdGraphNode* Node:Graph->Nodes)
        {
            auto* Get=Cast<UK2Node_VariableGet>(Node);
            if(!Get) continue;
            const FName Name=Get->VariableReference.GetMemberName();
            if(Name!=TEXT("MapMinX") && Name!=TEXT("MapMaxX")) continue;
            for(UEdGraphPin* Input:Pin(Get,*Name.ToString())->LinkedTo)
            {
                auto* Call=Cast<UK2Node_CallFunction>(Input->GetOwningNode());
                if(!Call || Call->FunctionReference.GetMemberName()!=TEXT("Subtract_DoubleDouble")) continue;
                auto* Other=Pin(Call,Input->PinName==TEXT("A")?TEXT("B"):TEXT("A"));
                if(Other->LinkedTo.Num()!=1) continue;
                auto* Source=Cast<UK2Node_CallFunction>(Other->LinkedTo[0]->GetOwningNode());
                if(!Source || Source->FunctionReference.GetMemberName()!=TEXT("BreakVector") || Other->LinkedTo[0]->PinName!=TEXT("X")) continue;
                Bound=Get; Subtract=Call; WorldX=Other->LinkedTo[0]; ++Matches;
            }
        }
        return Matches==1;
    };
    UK2Node_VariableGet* Bound=nullptr;
    UK2Node_CallFunction* Subtract=nullptr;
    UEdGraphPin* WorldX=nullptr;
    if(!FindProjection(Bound,Subtract,WorldX))
    {
        UE_LOG(LogTemp,Error,TEXT("MAP_PROJECTION unexpected RefreshMap graph; no assets saved"));
        return 8;
    }

    Var(BP,TEXT("MapMaxX"),UEdGraphSchema_K2::PC_Real,TEXT("2250"));
    if(!Compile(BP) || !FindProjection(Bound,Subtract,WorldX)) return 9;
    FGraph B{BP,Graph};
    auto* MaxX=Bound->VariableReference.GetMemberName()==TEXT("MapMaxX")
        ? Bound : B.Get(TEXT("MapMaxX"),Bound->NodePosX,Bound->NodePosY);
    Pin(Subtract,TEXT("A"))->BreakAllPinLinks();
    Pin(Subtract,TEXT("B"))->BreakAllPinLinks();
    Wire(MaxX,TEXT("MapMaxX"),Subtract,TEXT("A"));
    Link(WorldX,Pin(Subtract,TEXT("B")));
    if(Bound!=MaxX) Bound->DestroyNode();

    auto Vec=[](const TArray<TSharedPtr<FJsonValue>>& V) { return FVector2D(V[0]->AsNumber(),V[1]->AsNumber()); };
    for(const auto& Entry:Layout->GetArrayField(TEXT("rooms")))
    {
        const auto R=Entry->AsObject(); const int Id=R->GetIntegerField(TEXT("id"));
        auto* Panel=Widget(FString::Printf(TEXT("RoomPanel_%d"),Id));
        auto* Label=Widget(FString::Printf(TEXT("RoomName_%d"),Id));
        auto* Image=CastChecked<UImage>(Widget(FString::Printf(TEXT("RoomImage_%d"),Id)));
        const FVector2D Size=Vec(R->GetArrayField(TEXT("size")));
        auto* Slot=CastChecked<UCanvasPanelSlot>(Panel->Slot);
        Slot->SetPosition(Vec(R->GetArrayField(TEXT("offset")))); Slot->SetSize(Size);
        CastChecked<UCanvasPanelSlot>(Label->Slot)->SetPosition(Vec(R->GetArrayField(TEXT("label_offset"))));
        CastChecked<UCanvasPanelSlot>(Image->Slot)->SetSize(Size);
        auto* Tile=Texture(*FString::Printf(TEXT("T_MapRoom%d"),Id),RoomDir/FString::Printf(TEXT("Room%d.png"),Id));
        Image->SetBrushFromTexture(Tile);
    }
    // Preserve the existing room and input graphs. No fill behind unexplored rooms.
    Widget(TEXT("Backdrop"))->SetRenderOpacity(0.f);
    // The gameplay HUD remains visible through the transparent canvas.
    Widget(TEXT("Eyebrow"))->SetRenderOpacity(0.f);
    Widget(TEXT("RoomPanel_109"))->SetRenderOpacity(0.f);
    BP->WidgetTree->ForEachWidget([](UWidget* Child)
    {
        if (auto* Label = Cast<UTextBlock>(Child))
        {
            if (Label->GetName().StartsWith(TEXT("RoomName_")))
                Label->SetRenderOpacity(0.f);
            else
            {
                auto Font = Label->GetFont();
                Font.OutlineSettings.OutlineSize = 2;
                Label->SetFont(Font);
            }
        }
    });
    SideIndex=0;
    for(const auto& Entry:Layout->GetArrayField(TEXT("doors")))
        for(const auto& Side:Entry->AsObject()->GetArrayField(TEXT("sides")))
        {
            auto* Slot=CastChecked<UCanvasPanelSlot>(Widget(FString::Printf(TEXT("DoorMarker_%02d"),SideIndex++))->Slot);
            if (Entry->AsObject()->GetStringField(TEXT("name"))==TEXT("BP_Door1_C_1"))
                Widget(FString::Printf(TEXT("DoorMarker_%02d"),SideIndex-1))->SetRenderOpacity(0.f);
            Slot->SetPosition(Vec(Side->AsObject()->GetArrayField(TEXT("offset"))));
            Slot->SetSize(Vec(Side->AsObject()->GetArrayField(TEXT("size"))));
        }
    for(int Floor=1;Floor<=2;++Floor)
        Texture(*FString::Printf(TEXT("T_MapFloor%d"),Floor),Dir/FString::Printf(TEXT("Floor%d.png"),Floor));

    FBlueprintEditorUtils::MarkBlueprintAsModified(BP);
    if(!Compile(BP)) return 10;
    UObject* Defaults=BP->GeneratedClass->GetDefaultObject();
    FindFProperty<FDoubleProperty>(BP->GeneratedClass,TEXT("MapMaxX"))->SetPropertyValue_InContainer(Defaults,2250);
    if(!Save(BP)) return 11;
    UE_LOG(LogTemp,Display,TEXT("MAP_PROJECTION_FIXED: +Y up, +X left; %d room panels, %d door sides; level and gameplay Blueprints untouched"),Layout->GetArrayField(TEXT("rooms")).Num(),SideIndex);
    return 0;
}
