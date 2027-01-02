// Included in the editor authoring namespace. Generates only stock Blueprint nodes.
static void ArrayVar(UBlueprint* BP,const TCHAR* Name,UScriptStruct* Struct)
{
    if(FBlueprintEditorUtils::FindNewVariableIndex(BP,Name)!=INDEX_NONE) return;
    FEdGraphPinType T; T.PinCategory=UEdGraphSchema_K2::PC_Struct; T.PinSubCategoryObject=Struct; T.ContainerType=EPinContainerType::Array;
    FBlueprintEditorUtils::AddMemberVariable(BP,Name,T);
}
static UK2Node_MacroInstance* Each(FGraph& B,int X,int Y)
{
    UBlueprint* Macros=LoadObject<UBlueprint>(nullptr,TEXT("/Engine/EditorBlueprintResources/StandardMacros.StandardMacros"));
    UEdGraph* G=nullptr; for(UEdGraph* M:Macros->MacroGraphs) if(M->GetFName()==TEXT("ForEachLoop")) G=M;
    check(G); auto* N=B.Add<UK2Node_MacroInstance>(X,Y); N->SetMacroGraph(G); N->AllocateDefaultPins(); return N;
}
static UK2Node_DynamicCast* PureCast(FGraph& B,UClass* Type,UEdGraphPin* Object,int X,int Y)
{
    auto* N=B.Add<UK2Node_DynamicCast>(X,Y); N->TargetType=Type; N->SetPurity(true); N->AllocateDefaultPins(); Link(Object,N->GetCastSourcePin()); return N;
}
static UEdGraphPin* Prop(FGraph& B,UClass* Owner,const TCHAR* Name,UEdGraphPin* Object,int X,int Y)
{
    auto* N=B.Get(Name,X,Y,Owner); Link(Object,Pin(N,TEXT("self"))); return Pin(N,Name);
}
static UK2Node_CallFunction* AllActors(FGraph& B,UClass* Type,int X,int Y)
{
    auto* N=B.Call(UGameplayStatics::StaticClass(),TEXT("GetAllActorsOfClass"),X,Y);
    Schema()->TrySetDefaultObject(*Pin(N,TEXT("ActorClass")),Type); N->PinDefaultValueChanged(Pin(N,TEXT("ActorClass"))); return N;
}
static UK2Node_GetArrayItem* ArrayItem(FGraph& B,UEdGraphPin* Array,UEdGraphPin* Index,int X,int Y)
{
    auto* N=B.Add<UK2Node_GetArrayItem>(X,Y); N->AllocateDefaultPins();
    Link(Array,N->GetTargetArrayPin()); Link(Index,N->GetIndexPin()); return N;
}
static UBlueprint* RoomBlueprint()
{
    auto* BP=Blueprint(TEXT("BP_MapRoom"),AActor::StaticClass(),false);
    Var(BP,TEXT("RoomId"),UEdGraphSchema_K2::PC_Int,TEXT("0"));
    Var(BP,TEXT("DisplayIndex"),UEdGraphSchema_K2::PC_Int,TEXT("0"));
    Var(BP,TEXT("Floor"),UEdGraphSchema_K2::PC_Int,TEXT("1"));
    Var(BP,TEXT("bDiscovered"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    ArrayVar(BP,TEXT("RegionCenters"),TBaseStructure<FVector>::Get()); ArrayVar(BP,TEXT("RegionExtents"),TBaseStructure<FVector>::Get());
    for(const TCHAR* Name:{TEXT("RoomId"),TEXT("DisplayIndex"),TEXT("Floor"),TEXT("RegionCenters"),TEXT("RegionExtents")}) FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(BP,Name,false);
    auto* G=Function(BP,TEXT("CheckDiscovery")); auto* EG=Events(BP); Compile(BP);
    FGraph B{BP,G}; auto* Discovered=B.Get(TEXT("bDiscovered"),0,160); auto* Skip=B.Branch(250,0);
    Exec(B.Entry(),Skip); Wire(Discovered,TEXT("bDiscovered"),Skip,TEXT("Condition"));
    auto* P=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),250,220);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),500,220); Wire(P,TEXT("ReturnValue"),Valid,TEXT("Object"));
    auto* Check=B.Branch(500,0); Wire(Skip,TEXT("else"),Check,TEXT("execute")); Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    auto* Location=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),500,480); Wire(P,TEXT("ReturnValue"),Location,TEXT("self"));
    auto* XYZ=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BreakVector"),740,480); Wire(Location,TEXT("ReturnValue"),XYZ,TEXT("InVec"));
    auto* Capsule=B.Get(TEXT("CapsuleComponent"),500,700,ACharacter::StaticClass()); Wire(P,TEXT("ReturnValue"),Capsule,TEXT("self"));
    auto* HH=B.Call(UCapsuleComponent::StaticClass(),TEXT("GetScaledCapsuleHalfHeight"),740,700); Wire(Capsule,TEXT("CapsuleComponent"),HH,TEXT("self"));
    auto* Z=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),980,650); Wire(XYZ,TEXT("Z"),Z,TEXT("A")); Wire(HH,TEXT("ReturnValue"),Z,TEXT("B"));
    auto* Feet=B.Call(UKismetMathLibrary::StaticClass(),TEXT("MakeVector"),1230,480); Wire(XYZ,TEXT("X"),Feet,TEXT("X")); Wire(XYZ,TEXT("Y"),Feet,TEXT("Y")); Wire(Z,TEXT("ReturnValue"),Feet,TEXT("Z"));
    auto* Centers=B.Get(TEXT("RegionCenters"),740,190); auto* Extents=B.Get(TEXT("RegionExtents"),740,340); auto* Loop=Each(B,980,0);
    Wire(Check,TEXT("then"),Loop,TEXT("Exec")); Wire(Centers,TEXT("RegionCenters"),Loop,TEXT("Array"));
    auto* Extent=ArrayItem(B,Pin(Extents,TEXT("RegionExtents")),Pin(Loop,TEXT("Array Index")),1230,200);
    auto* Inside=B.Call(UKismetMathLibrary::StaticClass(),TEXT("IsPointInBox"),1500,220);
    Wire(Feet,TEXT("ReturnValue"),Inside,TEXT("Point")); Wire(Loop,TEXT("Array Element"),Inside,TEXT("BoxOrigin")); Link(Extent->GetResultPin(),Pin(Inside,TEXT("BoxExtent")));
    auto* Hit=B.Branch(1780,0); Wire(Loop,TEXT("LoopBody"),Hit,TEXT("execute")); Wire(Inside,TEXT("ReturnValue"),Hit,TEXT("Condition"));
    auto* Set=B.Set(TEXT("bDiscovered"),2020,0); Wire(Hit,TEXT("then"),Set,TEXT("execute")); Value(Set,TEXT("bDiscovered"),TEXT("true"));
    FGraph E{BP,EG}; auto* Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,0); auto* Call=E.SelfCall(TEXT("CheckDiscovery"),300,0); Exec(Tick,Call);
    Compile(BP); auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>(); CDO->PrimaryActorTick.bCanEverTick=true; CDO->PrimaryActorTick.TickInterval=.1f;
    Save(BP); return BP;
}
static UBlueprint* DoorSideBlueprint(UBlueprint* Room)
{
    auto* BP=Blueprint(TEXT("BP_MapDoorSide"),AActor::StaticClass(),false);
    Var(BP,TEXT("DoorActor"),UEdGraphSchema_K2::PC_Object,TEXT(""),AActor::StaticClass());
    Var(BP,TEXT("Room"),UEdGraphSchema_K2::PC_Object,TEXT(""),Room->GeneratedClass);
    Var(BP,TEXT("DisplayIndex"),UEdGraphSchema_K2::PC_Int,TEXT("0"));
    Var(BP,TEXT("bAllowedFromRoom"),UEdGraphSchema_K2::PC_Boolean,TEXT("true"));
    Var(BP,TEXT("bCanOpen"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    for(const TCHAR* Name:{TEXT("DoorActor"),TEXT("Room"),TEXT("DisplayIndex"),TEXT("bAllowedFromRoom")}) FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(BP,Name,false);
    auto* G=Function(BP,TEXT("RefreshDoorState")); Compile(BP); FGraph B{BP,G};
    auto* Door=B.Get(TEXT("DoorActor"),0,200); auto* Allowed=B.Get(TEXT("bAllowedFromRoom"),0,400);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),250,200); Wire(Door,TEXT("DoorActor"),Valid,TEXT("Object"));
    auto* Branch=B.Branch(250,0); Exec(B.Entry(),Branch); Wire(Valid,TEXT("ReturnValue"),Branch,TEXT("Condition"));
    // A removed door leaves a passable opening. No writes are made to door actors.
    auto* Removed=B.Set(TEXT("bCanOpen"),500,-220); Wire(Branch,TEXT("else"),Removed,TEXT("execute")); Value(Removed,TEXT("bCanOpen"),TEXT("true"));
    UClass* Key=LoadClass<AActor>(nullptr,TEXT("/Game/Actors/BP_Door_WithKey.BP_Door_WithKey_C"));
    UClass* One=LoadClass<AActor>(nullptr,TEXT("/Game/Actors/BP_Door_OneSide.BP_Door_OneSide_C"));
    auto* KeyCast=B.Add<UK2Node_DynamicCast>(520,0); KeyCast->TargetType=Key; KeyCast->AllocateDefaultPins(); Wire(Branch,TEXT("then"),KeyCast,TEXT("execute")); Link(Pin(Door,TEXT("DoorActor")),KeyCast->GetCastSourcePin());
    auto* Unlocked=Prop(B,Key,TEXT("Unlocked?"),KeyCast->GetCastResultPin(),800,160);
    auto* SetKey=B.Set(TEXT("bCanOpen"),1080,0); Exec(KeyCast,SetKey); Link(Unlocked,Pin(SetKey,TEXT("bCanOpen")));
    auto* OneCast=B.Add<UK2Node_DynamicCast>(800,450); OneCast->TargetType=One; OneCast->AllocateDefaultPins(); Wire(KeyCast,TEXT("CastFailed"),OneCast,TEXT("execute")); Link(Pin(Door,TEXT("DoorActor")),OneCast->GetCastSourcePin());
    auto* Opened=Prop(B,One,TEXT("othersideopened?"),OneCast->GetCastResultPin(),1090,650);
    auto* Or=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),1350,650); Link(Opened,Pin(Or,TEXT("A"))); Wire(Allowed,TEXT("bAllowedFromRoom"),Or,TEXT("B"));
    auto* SetOne=B.Set(TEXT("bCanOpen"),1600,450); Exec(OneCast,SetOne); Wire(Or,TEXT("ReturnValue"),SetOne,TEXT("bCanOpen"));
    auto* SetNormal=B.Set(TEXT("bCanOpen"),1100,900); Wire(OneCast,TEXT("CastFailed"),SetNormal,TEXT("execute")); Wire(Allowed,TEXT("bAllowedFromRoom"),SetNormal,TEXT("bCanOpen"));
    Compile(BP); Save(BP); return BP;
}

static UK2Node_MakeArray* WidgetArray(FGraph& B,const TArray<FString>& Names,int X,int Y)
{
    auto* N=B.Add<UK2Node_MakeArray>(X+240,Y); N->AllocateDefaultPins();
    for(int i=1;i<Names.Num();++i) N->AddInputPin();
    for(int i=0;i<Names.Num();++i) { auto* V=B.Get(*Names[i],X,Y+i*90); Link(Pin(V,*Names[i]),Pin(N,*FString::Printf(TEXT("[%d]"),i))); }
    return N;
}
static void VisibilityBranch(FGraph& B,UEdGraphPin* Execution,UEdGraphPin* Condition,UEdGraphPin* Widget,int X,int Y)
{
    auto* Branch=B.Branch(X,Y); Link(Execution,Pin(Branch,TEXT("execute"))); Link(Condition,Pin(Branch,TEXT("Condition")));
    for(int i=0;i<2;++i)
    {
        auto* Vis=B.Call(UWidget::StaticClass(),TEXT("SetVisibility"),X+270,Y+i*200); Link(Widget,Pin(Vis,TEXT("self")));
        Wire(Branch,i==0?TEXT("then"):TEXT("else"),Vis,TEXT("execute")); Value(Vis,TEXT("InVisibility"),i==0?TEXT("HitTestInvisible"):TEXT("Hidden"));
    }
}
static void ExplorationGraph(UWidgetBlueprint* BP,UBlueprint* Rooms,UBlueprint* Doors,const TArray<FString>& Panels,const TArray<FString>& Markers)
{
    // Replace this function only; preserve original navigation/coordinate functions.
    for(int i=BP->FunctionGraphs.Num()-1;i>=0;--i) if(BP->FunctionGraphs[i]->GetFName()==TEXT("RefreshExploration")) FBlueprintEditorUtils::RemoveGraph(BP,BP->FunctionGraphs[i]);
    auto* G=Function(BP,TEXT("RefreshExploration")); Compile(BP); FGraph B{BP,G};
    const bool Knowledge=Doors->GeneratedClass->FindFunctionByName(TEXT("RefreshKnowledge"))!=nullptr;
    auto* RoomActors=AllActors(B,Rooms->GeneratedClass,200,0); Exec(B.Entry(),RoomActors);
    if(Knowledge)
    {
        Pin(B.Entry(),TEXT("then"))->BreakAllPinLinks();
        auto* Button=B.Get(TEXT("Floor2Button"),-400,-400);
        auto* Hide=B.Call(UWidget::StaticClass(),TEXT("SetVisibility"),0,-400);
        Wire(Button,TEXT("Floor2Button"),Hide,TEXT("self"));Value(Hide,TEXT("InVisibility"),TEXT("Collapsed"));Exec(B.Entry(),Hide);Exec(Hide,RoomActors);
    }
    auto* Loop=Each(B,500,0); Wire(RoomActors,TEXT("then"),Loop,TEXT("Exec")); Wire(RoomActors,TEXT("OutActors"),Loop,TEXT("Array"));
    auto* RoomCast=PureCast(B,Rooms->GeneratedClass,Pin(Loop,TEXT("Array Element")),750,180);
    auto* Update=B.Call(Rooms->GeneratedClass,TEXT("CheckDiscovery"),1000,0); Wire(Loop,TEXT("LoopBody"),Update,TEXT("execute")); Link(RoomCast->GetCastResultPin(),Pin(Update,TEXT("self")));
    auto* Idx=Prop(B,Rooms->GeneratedClass,TEXT("DisplayIndex"),RoomCast->GetCastResultPin(),1000,200);
    auto* Discovered=Prop(B,Rooms->GeneratedClass,TEXT("bDiscovered"),RoomCast->GetCastResultPin(),1000,380);
    auto* Widgets=WidgetArray(B,Panels,-400,550); auto* Item=ArrayItem(B,Pin(Widgets,TEXT("Array")),Idx,1250,200);
    VisibilityBranch(B,Pin(Update,TEXT("then")),Discovered,Item->GetResultPin(),1500,0);
    if(Knowledge)
    {
        auto* Out=Pin(Update,TEXT("then"));auto Previous=Out->LinkedTo;Out->BreakAllPinLinks();
        auto* F=Prop(B,Rooms->GeneratedClass,TEXT("Floor"),RoomCast->GetCastResultPin(),1000,-400);
        auto* Eq=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_IntInt"),1250,-400);Link(F,Pin(Eq,TEXT("A")));Value(Eq,TEXT("B"),TEXT("2"));
        auto* And=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),1500,-400);Link(Discovered,Pin(And,TEXT("A")));Wire(Eq,TEXT("ReturnValue"),And,TEXT("B"));
        auto* Gate=B.Branch(1750,-400);Link(Out,Pin(Gate,TEXT("execute")));Wire(And,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        auto* Button=B.Get(TEXT("Floor2Button"),1750,-650);auto* Show=B.Call(UWidget::StaticClass(),TEXT("SetVisibility"),2000,-400);
        Wire(Button,TEXT("Floor2Button"),Show,TEXT("self"));Value(Show,TEXT("InVisibility"),TEXT("Visible"));Wire(Gate,TEXT("then"),Show,TEXT("execute"));
        for(auto* P:Previous){Link(Pin(Show,TEXT("then")),P);Link(Pin(Gate,TEXT("else")),P);}
    }
    auto* DoorActors=AllActors(B,Doors->GeneratedClass,2200,0); Wire(Loop,TEXT("Completed"),DoorActors,TEXT("execute"));
    auto* DL=Each(B,2500,0); Wire(DoorActors,TEXT("then"),DL,TEXT("Exec")); Wire(DoorActors,TEXT("OutActors"),DL,TEXT("Array"));
    auto* DC=PureCast(B,Doors->GeneratedClass,Pin(DL,TEXT("Array Element")),2750,200);
    auto* DU=B.Call(Doors->GeneratedClass,TEXT("RefreshDoorState"),3000,0); Wire(DL,TEXT("LoopBody"),DU,TEXT("execute")); Link(DC->GetCastResultPin(),Pin(DU,TEXT("self")));
    auto* DI=Prop(B,Doors->GeneratedClass,TEXT("DisplayIndex"),DC->GetCastResultPin(),3000,200);
    auto* DRoom=Prop(B,Doors->GeneratedClass,TEXT("Room"),DC->GetCastResultPin(),3000,380);
    auto* Known=Prop(B,Rooms->GeneratedClass,TEXT("bDiscovered"),DRoom,3300,380);
    auto* Can=Prop(B,Doors->GeneratedClass,TEXT("bCanOpen"),DC->GetCastResultPin(),3000,550);
    auto* Colors=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectColor"),3300,550); Link(Can,Pin(Colors,TEXT("bPickA")));
    Value(Colors,TEXT("A"),TEXT("(R=0.04,G=0.9,B=0.25,A=1.0)")); Value(Colors,TEXT("B"),TEXT("(R=1.0,G=0.06,B=0.04,A=1.0)"));
    auto* MarkArray=WidgetArray(B,Markers,2200,850); auto* Mark=ArrayItem(B,Pin(MarkArray,TEXT("Array")),DI,3550,200);
    auto* Color=B.Call(UBorder::StaticClass(),TEXT("SetBrushColor"),3800,0); Exec(DU,Color); Link(Mark->GetResultPin(),Pin(Color,TEXT("self"))); Wire(Colors,TEXT("ReturnValue"),Color,TEXT("InBrushColor"));
    UEdGraphPin* MarkerVisible=Known;
    if(Knowledge)
    {
        Pin(DU,TEXT("then"))->BreakAllPinLinks();
        auto* Refresh=B.Call(Doors->GeneratedClass,TEXT("RefreshKnowledge"),3300,-300);Link(DC->GetCastResultPin(),Pin(Refresh,TEXT("self")));Exec(DU,Refresh);Exec(Refresh,Color);
        auto* Open=Prop(B,Doors->GeneratedClass,TEXT("bOpenedForMap"),DC->GetCastResultPin(),3000,700);
        auto* OneUse=Prop(B,Doors->GeneratedClass,TEXT("bOneUseEntrance"),DC->GetCastResultPin(),2750,950);
        auto* Reusable=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Not_PreBool"),3000,1050);Link(OneUse,Pin(Reusable,TEXT("A")));
        auto* PersistentOpen=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),3250,1050);Link(Open,Pin(PersistentOpen,TEXT("A")));Wire(Reusable,TEXT("ReturnValue"),PersistentOpen,TEXT("B"));
        auto* Allowed=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),3300,750);Wire(PersistentOpen,TEXT("ReturnValue"),Allowed,TEXT("A"));Link(Can,Pin(Allowed,TEXT("B")));
        Pin(Colors,TEXT("bPickA"))->BreakAllPinLinks();Wire(Allowed,TEXT("ReturnValue"),Colors,TEXT("bPickA"));
        auto* K=Prop(B,Doors->GeneratedClass,TEXT("bKnown"),DC->GetCastResultPin(),3300,950);
        auto* Unknown=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectColor"),3550,750);Link(K,Pin(Unknown,TEXT("bPickA")));Wire(Colors,TEXT("ReturnValue"),Unknown,TEXT("A"));Value(Unknown,TEXT("B"),TEXT("(R=0.35,G=0.35,B=0.35,A=1)"));
        Pin(Color,TEXT("InBrushColor"))->BreakAllPinLinks();Wire(Unknown,TEXT("ReturnValue"),Color,TEXT("InBrushColor"));
        MarkerVisible=Prop(B,Doors->GeneratedClass,TEXT("bMapVisible"),DC->GetCastResultPin(),3800,350);
    }
    VisibilityBranch(B,Pin(Color,TEXT("then")),MarkerVisible,Mark->GetResultPin(),4100,0);
    // Append after the existing Construct -> RefreshMap chain.
    UEdGraph* EG=BP->UbergraphPages[0]; FGraph E{BP,EG}; UK2Node_CallFunction* Existing=nullptr;
    TArray<UEdGraphNode*> Old;
    for(UEdGraphNode* N:EG->Nodes) if(auto* C=Cast<UK2Node_CallFunction>(N))
    {
        if(C->FunctionReference.GetMemberName()==TEXT("RefreshMap")) Existing=C;
        if(C->FunctionReference.GetMemberName()==TEXT("RefreshExploration")) Old.Add(C);
    }
    for(auto* N:Old) FBlueprintEditorUtils::RemoveNode(BP,N,true);
    check(Existing); auto* Refresh=E.SelfCall(TEXT("RefreshExploration"),600,0); Exec(Existing,Refresh);
    Compile(BP);
}

static void IntProperty(UObject* O,const TCHAR* N,int32 V) { FindFProperty<FIntProperty>(O->GetClass(),N)->SetPropertyValue_InContainer(O,V); }
static void BoolProperty(UObject* O,const TCHAR* N,bool V) { FindFProperty<FBoolProperty>(O->GetClass(),N)->SetPropertyValue_InContainer(O,V); }
static void ObjectProperty(UObject* O,const TCHAR* N,UObject* V) { FindFProperty<FObjectPropertyBase>(O->GetClass(),N)->SetObjectPropertyValue_InContainer(O,V); }
static void VectorsProperty(UObject* O,const TCHAR* N,const TArray<FVector>& Values)
{
    auto* P=FindFProperty<FArrayProperty>(O->GetClass(),N); FScriptArrayHelper H(P,P->ContainerPtrToValuePtr<void>(O)); H.Resize(Values.Num());
    for(int i=0;i<Values.Num();++i) *reinterpret_cast<FVector*>(H.GetRawPtr(i))=Values[i];
}
static int32 GenerateExploration()
{
    const FString Dir=FPaths::ProjectDir()/TEXT("Tools/MapAuthoring/Generated/Exploration");
    FString Json; check(FFileHelper::LoadFileToString(Json,*(Dir/TEXT("exploration_layout.json"))));
    TSharedPtr<FJsonObject> Layout; check(FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Layout));
    UBlueprint* Rooms=RoomBlueprint(); UBlueprint* Doors=DoorSideBlueprint(Rooms); if(bFailed) return 1;
    auto* BP=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/Map/WBP_FullMap.WBP_FullMap")); if(!BP) return 2;
    UCanvasPanel* Floors[2]={CastChecked<UCanvasPanel>(BP->WidgetTree->FindWidget(TEXT("Floor1Layer"))),CastChecked<UCanvasPanel>(BP->WidgetTree->FindWidget(TEXT("Floor2Layer")))};
    for(auto* F:Floors) F->ClearChildren();
    TArray<FString> PanelNames,MarkerNames;
    int Index=0;
    for(auto& Entry:Layout->GetArrayField(TEXT("rooms")))
    {
        auto R=Entry->AsObject(); int Id=R->GetIntegerField(TEXT("id")); int Floor=R->GetIntegerField(TEXT("floor"));
        auto* TextureAsset=Texture(*FString::Printf(TEXT("T_MapRoom%d"),Id),Dir/FString::Printf(TEXT("Room%d.png"),Id));
        FString Name=FString::Printf(TEXT("RoomPanel_%d"),Id); PanelNames.Add(Name);
        auto* Panel=BP->WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),*Name); Panel->bIsVariable=true; Panel->SetVisibility(ESlateVisibility::Hidden);
        const auto& Pos=R->GetArrayField(TEXT("offset")); const auto& Size=R->GetArrayField(TEXT("size"));
        const float W=Size[0]->AsNumber(),H=Size[1]->AsNumber(); Place(Floors[Floor-1],Panel,Pos[0]->AsNumber(),Pos[1]->AsNumber(),W,H);
        auto* Im=BP->WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(),*FString::Printf(TEXT("RoomImage_%d"),Id)); Im->SetBrushFromTexture(TextureAsset); Place(Panel,Im,0,0,W,H);
        auto* Label=Text(BP->WidgetTree,*FString::Printf(TEXT("RoomName_%d"),Id),R->GetStringField(TEXT("name")),13); Label->SetJustification(ETextJustify::Center);
        const auto& LP=R->GetArrayField(TEXT("label_offset")); Place(Panel,Label,LP[0]->AsNumber(),LP[1]->AsNumber(),110,28);
        if(Id==211) Label->SetRenderTransformAngle(-90);
        ++Index;
    }
    Index=0;
    for(auto& Entry:Layout->GetArrayField(TEXT("doors")))
    {
        auto D=Entry->AsObject();
        for(auto& Side:D->GetArrayField(TEXT("sides")))
        {
            auto S=Side->AsObject(); FString Name=FString::Printf(TEXT("DoorMarker_%02d"),Index++); MarkerNames.Add(Name);
            auto* Border=BP->WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(),*Name); Border->bIsVariable=true;
            Border->SetBrushColor(FLinearColor::Red); Border->SetVisibility(ESlateVisibility::Hidden);
            const auto& P=S->GetArrayField(TEXT("offset")); const auto& Z=S->GetArrayField(TEXT("size"));
            Place(Floors[D->GetIntegerField(TEXT("floor"))-1],Border,P[0]->AsNumber(),P[1]->AsNumber(),Z[0]->AsNumber(),Z[1]->AsNumber())->SetZOrder(10);
        }
    }
    CastChecked<UTextBlock>(BP->WidgetTree->FindWidget(TEXT("Description")))->SetText(FText::FromString(TEXT("Enter a room\nto reveal it.\n\nExplored rooms stay\non your map.")));
    CastChecked<UTextBlock>(BP->WidgetTree->FindWidget(TEXT("Legend")))->SetText(FText::FromString(TEXT("DOOR ACCESS\n\nGREEN: CAN OPEN\n\nRED: BLOCKED\n\nColor is shown on\neach room's side.\n\nYOU: GREEN DIAMOND")));
    BP->WidgetTree->ForEachWidget([BP](UWidget* W) { if(!BP->WidgetVariableNameToGuidMap.Contains(W->GetFName())) BP->WidgetVariableNameToGuidMap.Add(W->GetFName(),FGuid::NewGuid()); });
    ExplorationGraph(BP,Rooms,Doors,PanelNames,MarkerNames); if(bFailed) return 3;
    BP->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true); if(!Save(BP)) return 4;
    auto* W=UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/LVL_LevelBuild")); if(!W) return 5;
    TMap<FString,AActor*> Existing; for(AActor* A:W->PersistentLevel->Actors) if(A) Existing.Add(A->GetName(),A);
    auto Spawn=[&](UClass* C,const FString& Name)->AActor*
    {
        if(AActor** A=Existing.Find(Name)) return *A;
        FActorSpawnParameters P; P.Name=*Name; P.OverrideLevel=W->PersistentLevel;
        return W->SpawnActor<AActor>(C,FVector::ZeroVector,FRotator::ZeroRotator,P);
    };
    TMap<int,AActor*> RoomInstances; Index=0;
    for(auto& Entry:Layout->GetArrayField(TEXT("rooms")))
    {
        auto R=Entry->AsObject(); int Id=R->GetIntegerField(TEXT("id")); int F=R->GetIntegerField(TEXT("floor"));
        auto* A=Spawn(Rooms->GeneratedClass,FString::Printf(TEXT("MapRoom_%d"),Id)); check(A);
        A->SetActorLabel(FString::Printf(TEXT("Map Room %d - %s"),Id,*R->GetStringField(TEXT("name"))));
        IntProperty(A,TEXT("RoomId"),Id); IntProperty(A,TEXT("Floor"),F); IntProperty(A,TEXT("DisplayIndex"),Index++); BoolProperty(A,TEXT("bDiscovered"),false);
        TArray<FVector> Centers,Extents;
        for(auto& Region:R->GetArrayField(TEXT("regions")))
        {
            auto V=Region->AsArray(); double X0=V[0]->AsNumber(),Y0=V[1]->AsNumber(),X1=V[2]->AsNumber(),Y1=V[3]->AsNumber();
            double Z0=F==1?100:490,Z1=F==1?489.99:850;
            Centers.Add(FVector((X0+X1)/2,(Y0+Y1)/2,(Z0+Z1)/2)); Extents.Add(FVector((X1-X0)/2,(Y1-Y0)/2,(Z1-Z0)/2));
        }
        VectorsProperty(A,TEXT("RegionCenters"),Centers); VectorsProperty(A,TEXT("RegionExtents"),Extents); RoomInstances.Add(Id,A);
    }
    Index=0;
    for(auto& Entry:Layout->GetArrayField(TEXT("doors")))
    {
        auto D=Entry->AsObject(); AActor* Door=Existing.FindRef(D->GetStringField(TEXT("name")));
        // Keep the widget indices stable when an old doorway becomes an open passage.
        if(!Door) { Index += D->GetArrayField(TEXT("sides")).Num(); continue; }
        for(auto& Side:D->GetArrayField(TEXT("sides")))
        {
            auto S=Side->AsObject(); int Room=S->GetIntegerField(TEXT("room"));
            auto* A=Spawn(Doors->GeneratedClass,FString::Printf(TEXT("MapDoorSide_%02d"),Index)); check(A);
            A->SetActorLabel(FString::Printf(TEXT("Map Door %s - Room %d"),*D->GetStringField(TEXT("label")),Room));
            ObjectProperty(A,TEXT("DoorActor"),Door); ObjectProperty(A,TEXT("Room"),RoomInstances.FindChecked(Room));
            IntProperty(A,TEXT("DisplayIndex"),Index++); BoolProperty(A,TEXT("bAllowedFromRoom"),S->GetBoolField(TEXT("allowed"))); BoolProperty(A,TEXT("bCanOpen"),false);
        }
    }
    W->MarkPackageDirty(); if(!UEditorLoadingAndSavingUtils::SaveMap(W,TEXT("/Game/LVL_LevelBuild"))) return 6;
    UE_LOG(LogTemp,Display,TEXT("MAP_EXPLORATION_GENERATED rooms=%d doorSides=%d; existing door Blueprints unchanged"),RoomInstances.Num(),Index);
    return 0;
}
