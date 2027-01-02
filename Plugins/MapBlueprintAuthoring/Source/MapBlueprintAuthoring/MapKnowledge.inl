// Editor authoring only; generated behavior uses stock Blueprint nodes.
// Gate execution before either pure ActorHasTag node can evaluate. A marker may
// already have been visible when its door was removed.
static bool GuardDoorKnowledge(UBlueprint* Doors)
{
    for (UEdGraph* Graph : Doors->FunctionGraphs)
    {
        if (Graph->GetFName() != TEXT("RefreshKnowledge")) continue;
        FGraph B{Doors,Graph};
        auto* Entry = B.Entry();
        auto* Start = Pin(Entry,TEXT("then"));
        if (Start->LinkedTo.Num() != 1) return false;
        auto* Next = Start->LinkedTo[0];
        const FString Comment = TEXT("Skip removed doors");
        if (Next->GetOwningNode()->NodeComment == Comment) return true;
        if (!Next->GetOwningNode()->IsA<UK2Node_VariableSet>()) return false;

        const int X = Entry->NodePosX - 340, Y = Entry->NodePosY;
        Entry->NodePosX = X - 540;
        auto* Door = B.Get(TEXT("DoorActor"),X-540,Y+180);
        auto* Valid = B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),X-320,Y+180);
        Wire(Door,TEXT("DoorActor"),Valid,TEXT("Object"));
        auto* Gate = B.Branch(X,Y);
        Gate->NodeComment = Comment;
        Start->BreakAllPinLinks();
        Exec(Entry,Gate);
        Wire(Valid,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        Link(Pin(Gate,TEXT("then")),Next);
        auto* Out = Pin(Gate,TEXT("else"));
        int Offset = 0;
        for (const TCHAR* Field : {TEXT("bMapVisible"), TEXT("bKnown"), TEXT("bOpenedForMap")})
        {
            auto* Reset = B.Set(Field,X+280+Offset,Y-240);
            Link(Out,Pin(Reset,TEXT("execute")));
            Value(Reset,Field,TEXT("false"));
            Out = Pin(Reset,TEXT("then"));
            Offset += 280;
        }
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Doors);
        return !bFailed;
    }
    return false;
}

static int32 BuildMapKnowledge()
{
    for(const TCHAR* Name:{TEXT("BP_Door"),TEXT("BP_Door1"),TEXT("BP_Door2"),TEXT("BP_Door_OneSide"),TEXT("BP_Door_WithKey")})
    {
        auto* BP=LoadObject<UBlueprint>(nullptr,*FString::Printf(TEXT("/Game/Actors/%s.%s"),Name,Name)); check(BP);
        if(!BP->GeneratedClass->FindFunctionByName(TEXT("RecordMapAttempt")))
        {
            auto* Attempt=Function(BP,TEXT("RecordMapAttempt"));Compile(BP);FGraph A{BP,Attempt};
            auto* Player=A.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),0,300);
            auto* PL=A.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),250,300);Wire(Player,TEXT("ReturnValue"),PL,TEXT("self"));
            auto* DL=A.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),250,500);
            auto* Delta=A.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_VectorVector"),500,300);Wire(PL,TEXT("ReturnValue"),Delta,TEXT("A"));Wire(DL,TEXT("ReturnValue"),Delta,TEXT("B"));
            auto* XYZ=A.Call(UKismetMathLibrary::StaticClass(),TEXT("BreakVector"),750,300);Wire(Delta,TEXT("ReturnValue"),XYZ,TEXT("InVec"));
            auto* Tags=A.Get(TEXT("Tags"),750,650);UEdGraphPin* Tail=Pin(A.Entry(),TEXT("then"));
            for(const TCHAR* Axis:{TEXT("X"),TEXT("Y")})
            {
                const int Row=FString(Axis)==TEXT("X")?0:1000;
                auto* Positive=A.Call(UKismetMathLibrary::StaticClass(),TEXT("GreaterEqual_DoubleDouble"),1000,Row+300);Wire(XYZ,Axis,Positive,TEXT("A"));Value(Positive,TEXT("B"),TEXT("0"));
                auto* Select=A.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectName"),1250,Row+300);Wire(Positive,TEXT("ReturnValue"),Select,TEXT("bPickA"));
                Value(Select,TEXT("A"),*(FString(TEXT("MapTriedPositive"))+Axis));Value(Select,TEXT("B"),*(FString(TEXT("MapTriedNegative"))+Axis));
                auto* Add=A.Add<UK2Node_CallArrayFunction>(1500,Row);Add->SetFromFunction(UKismetArrayLibrary::StaticClass()->FindFunctionByName(TEXT("Array_AddUnique")));Add->AllocateDefaultPins();
                Wire(Tags,TEXT("Tags"),Add,TEXT("TargetArray"));Wire(Select,TEXT("ReturnValue"),Add,TEXT("NewItem"));Link(Tail,Pin(Add,TEXT("execute")));Tail=Pin(Add,TEXT("then"));
            }
            Compile(BP);
            for(UEdGraph* EG:BP->UbergraphPages)
            {
                UK2Node_InputKey* Key=nullptr;for(UEdGraphNode* N:EG->Nodes)if(auto* K=Cast<UK2Node_InputKey>(N))if(K->InputKey==EKeys::E)Key=K;
                if(Key){FGraph E{BP,EG};auto* Out=Pin(Key,TEXT("Pressed"));auto Next=Out->LinkedTo;Out->BreakAllPinLinks();auto* Call=E.SelfCall(TEXT("RecordMapAttempt"),Key->NodePosX+250,Key->NodePosY-300);Link(Out,Pin(Call,TEXT("execute")));for(auto* P:Next)Link(Pin(Call,TEXT("then")),P);}
            }
        }
        for(UEdGraph* G:BP->UbergraphPages)
        {
            TArray<UK2Node_CallFunction*> Opens;
            for(UEdGraphNode* N:G->Nodes) if(auto* C=Cast<UK2Node_CallFunction>(N))
                if(C->FunctionReference.GetMemberName()==TEXT("SetCollisionEnabled") && Pin(C,TEXT("NewType"))->DefaultValue==TEXT("NoCollision") && C->NodeComment!=TEXT("MapOpenRecorded"))
                    for(auto* P:Pin(C,TEXT("self"))->LinkedTo) if(P->PinName==TEXT("Cube")){Opens.AddUnique(C);break;}
            FGraph B{BP,G};
            for(auto* C:Opens)
            {
                auto* Out=Pin(C,TEXT("then")); auto Next=Out->LinkedTo; Out->BreakAllPinLinks();
                auto* Tags=B.Get(TEXT("Tags"),C->NodePosX,C->NodePosY+400);
                auto* Add=B.Add<UK2Node_CallArrayFunction>(C->NodePosX+250,C->NodePosY+200);
                Add->SetFromFunction(UKismetArrayLibrary::StaticClass()->FindFunctionByName(TEXT("Array_AddUnique")));Add->AllocateDefaultPins();
                Wire(Tags,TEXT("Tags"),Add,TEXT("TargetArray")); Value(Add,TEXT("NewItem"),TEXT("MapDoorOpened")); Exec(C,Add);
                for(auto* P:Next) Link(Pin(Add,TEXT("then")),P);
                C->NodeComment=TEXT("MapOpenRecorded");
            }
        }
        if(!Compile(BP)||!Save(BP))return 1;
    }
    auto* Rooms=LoadObject<UBlueprint>(nullptr,TEXT("/Game/UI/Map/BP_MapRoom.BP_MapRoom"));
    auto* Doors=LoadObject<UBlueprint>(nullptr,TEXT("/Game/UI/Map/BP_MapDoorSide.BP_MapDoorSide"));check(Rooms&&Doors);
    for(const TCHAR* N:{TEXT("bKnown"),TEXT("bMapVisible"),TEXT("bOpenedForMap")}) Var(Doors,N,UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(Doors,TEXT("AttemptTag"),UEdGraphSchema_K2::PC_Name,TEXT("None"));
    Var(Doors,TEXT("bOneUseEntrance"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Doors,TEXT("bOneUseEntrance"),false);
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Doors,TEXT("AttemptTag"),false);
    for(int i=Doors->FunctionGraphs.Num()-1;i>=0;--i) if(Doors->FunctionGraphs[i]->GetFName()==TEXT("RefreshKnowledge"))FBlueprintEditorUtils::RemoveGraph(Doors,Doors->FunctionGraphs[i]);
    auto* G=Function(Doors,TEXT("RefreshKnowledge"));Compile(Doors);FGraph B{Doors,G};
    auto* D=B.Get(TEXT("DoorActor"),0,300);auto* R=B.Get(TEXT("Room"),0,500);
    auto* Open=B.Call(AActor::StaticClass(),TEXT("ActorHasTag"),250,300);Wire(D,TEXT("DoorActor"),Open,TEXT("self"));Value(Open,TEXT("Tag"),TEXT("MapDoorOpened"));
    auto* Disc=Prop(B,Rooms->GeneratedClass,TEXT("bDiscovered"),Pin(R,TEXT("Room")),250,500);
    auto* Tag=B.Get(TEXT("AttemptTag"),0,700);
    auto* Tried=B.Call(AActor::StaticClass(),TEXT("ActorHasTag"),250,700);Wire(D,TEXT("DoorActor"),Tried,TEXT("self"));Wire(Tag,TEXT("AttemptTag"),Tried,TEXT("Tag"));
    auto* Or=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),500,300);Wire(Open,TEXT("ReturnValue"),Or,TEXT("A"));Wire(Tried,TEXT("ReturnValue"),Or,TEXT("B"));
    auto* SO=B.Set(TEXT("bOpenedForMap"),250,0);Exec(B.Entry(),SO);Wire(Open,TEXT("ReturnValue"),SO,TEXT("bOpenedForMap"));
    auto* SK=B.Set(TEXT("bKnown"),500,0);Exec(SO,SK);Wire(Or,TEXT("ReturnValue"),SK,TEXT("bKnown"));
    auto* SV=B.Set(TEXT("bMapVisible"),750,0);Exec(SK,SV);Link(Disc,Pin(SV,TEXT("bMapVisible")));
    auto* All=AllActors(B,Doors->GeneratedClass,1000,0);Exec(SV,All);auto* Loop=Each(B,1250,0);Wire(All,TEXT("then"),Loop,TEXT("Exec"));Wire(All,TEXT("OutActors"),Loop,TEXT("Array"));
    auto* Peer=PureCast(B,Doors->GeneratedClass,Pin(Loop,TEXT("Array Element")),1250,300);
    auto* PD=Prop(B,Doors->GeneratedClass,TEXT("DoorActor"),Peer->GetCastResultPin(),1500,300);
    auto* PR=Prop(B,Doors->GeneratedClass,TEXT("Room"),Peer->GetCastResultPin(),1500,500);
    auto* Seen=Prop(B,Rooms->GeneratedClass,TEXT("bDiscovered"),PR,1750,500);
    auto* Eq=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),1750,300);Link(PD,Pin(Eq,TEXT("A")));Wire(D,TEXT("DoorActor"),Eq,TEXT("B"));
    auto* And=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),2000,300);Link(Seen,Pin(And,TEXT("A")));Wire(Eq,TEXT("ReturnValue"),And,TEXT("B"));
    auto* Gate=B.Branch(2000,0);Wire(Loop,TEXT("LoopBody"),Gate,TEXT("execute"));Wire(And,TEXT("ReturnValue"),Gate,TEXT("Condition"));
    auto* Visible=B.Set(TEXT("bMapVisible"),2250,0);Wire(Gate,TEXT("then"),Visible,TEXT("execute"));Value(Visible,TEXT("bMapVisible"),TEXT("true"));
    if(!GuardDoorKnowledge(Doors)||!Compile(Doors)||!Save(Doors))return 2;
    auto* W=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/Map/WBP_FullMap.WBP_FullMap"));check(W);
    TArray<FString> Panels,Markers;
    FString Json;FFileHelper::LoadFileToString(Json,*(FPaths::ProjectDir()/TEXT("Tools/MapAuthoring/Generated/Exploration/exploration_layout.json")));
    TSharedPtr<FJsonObject> Layout;FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Layout);
    for(auto& E:Layout->GetArrayField(TEXT("rooms")))Panels.Add(FString::Printf(TEXT("RoomPanel_%d"),E->AsObject()->GetIntegerField(TEXT("id"))));
    int Count=0;for(auto& E:Layout->GetArrayField(TEXT("doors")))for(auto& S:E->AsObject()->GetArrayField(TEXT("sides")))Markers.Add(FString::Printf(TEXT("DoorMarker_%02d"),Count++));
    ExplorationGraph(W,Rooms,Doors,Panels,Markers);
    for(const TCHAR* N:{TEXT("Description"),TEXT("Legend"),TEXT("MapNotes")})if(auto* T=Cast<UTextBlock>(W->WidgetTree->FindWidget(N))){T->SetText(FText::GetEmpty());T->SetVisibility(ESlateVisibility::Collapsed);}
    W->WidgetTree->FindWidget(TEXT("Floor2Button"))->SetVisibility(ESlateVisibility::Collapsed);
    if(!Compile(W)||!Save(W))return 3;
    for(const TCHAR* Map:{TEXT("/Game/LVL_LevelBuild"),TEXT("/Game/LVL_LevelBuild_Graybox")})
    {
        auto* World=UEditorLoadingAndSavingUtils::LoadMap(Map);check(World);
        TMap<FName,AActor*> Actors;for(AActor* Actor:World->PersistentLevel->Actors)if(Actor)Actors.Add(Actor->GetFName(),Actor);
        int Index=0;
        for(auto& E:Layout->GetArrayField(TEXT("doors")))for(auto& S:E->AsObject()->GetArrayField(TEXT("sides")))
        {
            auto Side=S->AsObject();const auto& Size=Side->GetArrayField(TEXT("size"));
            FString TagName=TEXT("MapTried");TagName+=Side->GetIntegerField(TEXT("sign"))>0?TEXT("Positive"):TEXT("Negative");TagName+=Size[0]->AsNumber()<Size[1]->AsNumber()?TEXT("X"):TEXT("Y");
            auto* Actor=Actors.FindRef(*FString::Printf(TEXT("MapDoorSide_%02d"),Index++));
            if(!Actor && !Actors.Contains(FName(*E->AsObject()->GetStringField(TEXT("name"))))) continue;
            check(Actor);Actor->Modify();
            FindFProperty<FNameProperty>(Actor->GetClass(),TEXT("AttemptTag"))->SetPropertyValue_InContainer(Actor,*TagName);
            BoolProperty(Actor,TEXT("bOneUseEntrance"),E->AsObject()->GetStringField(TEXT("name"))==TEXT("BP_Door2_C_1"));
        }
        World->MarkPackageDirty();if(!UEditorLoadingAndSavingUtils::SaveMap(World,Map))return 4;
    }
    return 0;
}
