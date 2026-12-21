static int32 GenerateKeyPrompt()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Key.BP_Key"));
    if (!BP || !BP->SimpleConstructionScript) return 1;
    for (UEdGraph* G:BP->FunctionGraphs) if (G->GetFName()==TEXT("RefreshKeyPrompt")) return 0;
    auto* Node=BP->SimpleConstructionScript->CreateNode(UTextRenderComponent::StaticClass(),TEXT("KeyPromptText"));
    BP->SimpleConstructionScript->GetDefaultSceneRootNode()->AddChildNode(Node);
    auto* Text=CastChecked<UTextRenderComponent>(Node->ComponentTemplate);
    Text->SetText(FText::FromString(TEXT("press E")));
    Text->SetRelativeLocation(FVector(0,0,60));
    Text->SetWorldSize(5);
    Text->HorizontalAlignment=EHTA_Center; Text->VerticalAlignment=EVRTA_TextCenter;
    Text->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));
    Text->SetVisibility(false); Text->SetHiddenInGame(false);
    auto* Cube=Cast<UPrimitiveComponent>(BP->SimpleConstructionScript->FindSCSNode(TEXT("Cube"))->ComponentTemplate);
    Cube->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    Var(BP,TEXT("KeyPromptFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("KeyCollected"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    auto* Refresh=Function(BP,TEXT("RefreshKeyPrompt"));
    if (!Compile(BP)) return 2;
    FGraph B{BP,Refresh};
    auto* Camera=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCameraManager"),0,300);
    auto* Location=B.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraLocation"),240,250);
    auto* Rotation=B.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraRotation"),240,500);
    Wire(Camera,TEXT("ReturnValue"),Location,TEXT("self")); Wire(Camera,TEXT("ReturnValue"),Rotation,TEXT("self"));
    auto* Forward=B.Call(UKismetMathLibrary::StaticClass(),TEXT("GetForwardVector"),480,500);
    Wire(Rotation,TEXT("ReturnValue"),Forward,TEXT("InRot"));
    auto* Length=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Multiply_VectorFloat"),700,500);
    Wire(Forward,TEXT("ReturnValue"),Length,TEXT("A")); Value(Length,TEXT("B"),TEXT("150"));
    auto* End=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Add_VectorVector"),950,400);
    Wire(Location,TEXT("ReturnValue"),End,TEXT("A")); Wire(Length,TEXT("ReturnValue"),End,TEXT("B"));
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),480,750);
    auto* Ignore=B.Add<UK2Node_MakeArray>(740,750); Ignore->AllocateDefaultPins();
    Wire(Player,TEXT("ReturnValue"),Ignore,TEXT("[0]"));
    auto* Trace=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("LineTraceSingle"),1200,0);
    Exec(B.Entry(),Trace); Wire(Location,TEXT("ReturnValue"),Trace,TEXT("Start")); Wire(End,TEXT("ReturnValue"),Trace,TEXT("End"));
    Wire(Ignore,TEXT("Array"),Trace,TEXT("ActorsToIgnore"));
    Value(Trace,TEXT("TraceChannel"),TEXT("TraceTypeQuery1")); Value(Trace,TEXT("bIgnoreSelf"),TEXT("false"));
    auto* Hit=B.Call(UGameplayStatics::StaticClass(),TEXT("BreakHitResult"),1460,400);
    Wire(Trace,TEXT("OutHit"),Hit,TEXT("Hit"));
    auto* Self=B.Add<UK2Node_Self>(1460,900); Self->AllocateDefaultPins();
    auto* Equal=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),1700,400);
    Wire(Hit,TEXT("HitActor"),Equal,TEXT("A")); Wire(Self,TEXT("self"),Equal,TEXT("B"));
    auto* Collected=B.Get(TEXT("KeyCollected"),1700,700);
    auto* Not=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Not_PreBool"),1900,700);
    Wire(Collected,TEXT("KeyCollected"),Not,TEXT("A"));
    auto* And=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),2100,500);
    Wire(Equal,TEXT("ReturnValue"),And,TEXT("A")); Wire(Not,TEXT("ReturnValue"),And,TEXT("B"));
    auto* Set=B.Set(TEXT("KeyPromptFocused"),2300,0); Exec(Trace,Set); Wire(And,TEXT("ReturnValue"),Set,TEXT("KeyPromptFocused"));
    auto* Ref=B.Get(TEXT("KeyPromptText"),2300,500);
    auto* Show=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),2600,0);
    Exec(Set,Show); Wire(Ref,TEXT("KeyPromptText"),Show,TEXT("self")); Wire(Set,TEXT("Output_Get"),Show,TEXT("bNewVisibility"));
    auto* PromptLocation=B.Call(USceneComponent::StaticClass(),TEXT("K2_GetComponentLocation"),2600,650);
    Wire(Ref,TEXT("KeyPromptText"),PromptLocation,TEXT("self"));
    auto* Facing=B.Call(UKismetMathLibrary::StaticClass(),TEXT("FindLookAtRotation"),2850,500);
    Wire(PromptLocation,TEXT("ReturnValue"),Facing,TEXT("Start")); Wire(Location,TEXT("ReturnValue"),Facing,TEXT("Target"));
    auto* Turn=B.Call(USceneComponent::StaticClass(),TEXT("K2_SetWorldRotation"),3100,0);
    Exec(Show,Turn); Wire(Ref,TEXT("KeyPromptText"),Turn,TEXT("self")); Wire(Facing,TEXT("ReturnValue"),Turn,TEXT("NewRotation"));
    UEdGraph* Graph=BP->UbergraphPages[0]; FGraph E{BP,Graph};
    UK2Node_Event* Tick=nullptr;
    for (UEdGraphNode* N:Graph->Nodes) if(auto* Event=Cast<UK2Node_Event>(N))
        if (Event->EventReference.GetMemberName()==TEXT("ReceiveTick")) Tick=Event;
    if(!Tick) Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,1600);
    auto Old=Pin(Tick,TEXT("then"))->LinkedTo; Pin(Tick,TEXT("then"))->BreakAllPinLinks();
    if (!Compile(BP)) return 3;
    auto* Call=E.SelfCall(TEXT("RefreshKeyPrompt"),400,1600); Exec(Tick,Call);
    for(auto* P:Old) Link(Pin(Call,TEXT("then")),P);
    auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>();
    CDO->PrimaryActorTick.bCanEverTick=true; CDO->PrimaryActorTick.bStartWithTickEnabled=true; CDO->PrimaryActorTick.TickInterval=0.03f;
    if(!Compile(BP) || !Save(BP)) return 4;
    return 0;
}

// Upgrade the existing shared key Blueprint; retain its KeyIndex unlock chain.
// Generated gameplay contains only stock Blueprint nodes.
static int32 GenerateKeyInteraction()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Key.BP_Key"));
    if(!BP || BP->UbergraphPages.Num()!=1) return 1;
    UEdGraph* Refresh=nullptr;
    for(UEdGraph* G:BP->FunctionGraphs) if(G->GetFName()==TEXT("RefreshKeyPrompt")) Refresh=G;
    if(!Refresh) return 2;
    UEdGraph* Graph=BP->UbergraphPages[0];
    for(UEdGraphNode* N:Graph->Nodes) if(N->NodeComment==TEXT("KeyInteractionV1")) return 0;
    UK2Node_Event* Overlap=nullptr;
    UK2Node_CallFunction* UnlockChain=nullptr;
    for(UEdGraphNode* N:Graph->Nodes)
    {
        if(auto* Event=Cast<UK2Node_Event>(N))
            if(Event->EventReference.GetMemberName()==TEXT("ReceiveActorBeginOverlap")) Overlap=Event;
        if(auto* Call=Cast<UK2Node_CallFunction>(N))
            if(Call->FunctionReference.GetMemberName()==TEXT("GetAllActorsOfClass")) UnlockChain=Call;
    }
    if(!Overlap || !UnlockChain || Pin(UnlockChain,TEXT("execute"))->LinkedTo.Num()!=1) return 3;
    UK2Node_CallFunction* Turn=nullptr;
    for(UEdGraphNode* N:Refresh->Nodes) if(auto* Call=Cast<UK2Node_CallFunction>(N))
        if(Call->FunctionReference.GetMemberName()==TEXT("K2_SetWorldRotation")) Turn=Call;
    if(!Turn || Pin(Turn,TEXT("then"))->LinkedTo.Num()) return 4;

    // Only the key currently under the crosshair owns E input. Unfocused keys
    // cannot consume door input; a focused key has priority over nearby doors.
    FGraph R{BP,Refresh};
    auto* Focus=R.Get(TEXT("KeyPromptFocused"),3300,400);
    auto* Gate=R.Branch(3500,0); Exec(Turn,Gate); Wire(Focus,TEXT("KeyPromptFocused"),Gate,TEXT("Condition"));
    auto* Controller=R.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),3500,600);
    auto* Enable=R.Call(AActor::StaticClass(),TEXT("EnableInput"),3800,0);
    auto* Disable=R.Call(AActor::StaticClass(),TEXT("DisableInput"),3800,280);
    Wire(Gate,TEXT("then"),Enable,TEXT("execute")); Wire(Gate,TEXT("else"),Disable,TEXT("execute"));
    Wire(Controller,TEXT("ReturnValue"),Enable,TEXT("PlayerController"));
    Wire(Controller,TEXT("ReturnValue"),Disable,TEXT("PlayerController"));

    Pin(Overlap,TEXT("then"))->BreakAllPinLinks();
    Pin(UnlockChain,TEXT("execute"))->BreakAllPinLinks();
    FGraph E{BP,Graph};
    auto* Key=E.Add<UK2Node_InputKey>(0,2200);
    Key->InputKey=EKeys::E; Key->bConsumeInput=true; Key->bExecuteWhenPaused=false; Key->AllocateDefaultPins();
    Key->NodeComment=TEXT("KeyInteractionV1"); Key->bCommentBubblePinned=true;
    auto* Recheck=E.SelfCall(TEXT("RefreshKeyPrompt"),280,2200);
    Wire(Key,TEXT("Pressed"),Recheck,TEXT("execute"));
    auto* Allowed=E.Get(TEXT("KeyPromptFocused"),500,2450);
    auto* Collect=E.Branch(700,2200); Exec(Recheck,Collect); Wire(Allowed,TEXT("KeyPromptFocused"),Collect,TEXT("Condition"));
    auto* Once=E.Set(TEXT("KeyCollected"),950,2200);
    Wire(Collect,TEXT("then"),Once,TEXT("execute")); Value(Once,TEXT("KeyCollected"),TEXT("true"));
    auto* Hide=E.SelfCall(TEXT("RefreshKeyPrompt"),1200,2200); Exec(Once,Hide);
    Exec(Hide,UnlockChain);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP)) return 5;
    auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>();
    auto* Priority=FindFProperty<FIntProperty>(AActor::StaticClass(),TEXT("InputPriority"));
    if(!Priority) return 6;
    Priority->SetPropertyValue_InContainer(CDO,10);
    if(!Save(BP)) return 7;
    UE_LOG(LogTemp,Display,TEXT("KEY_INTERACTION: focused E pickup, fresh 150cm visibility trace, overlap pickup disconnected"));
    return 0;
}
