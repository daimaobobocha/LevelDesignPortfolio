// The existing death widget queries the single BP_CheckpointStart on every retry.
// Move that anchor at runtime and consume only the trigger that was touched.
static int32 BuildCheckpointTriggers()
{
    UClass* Manager=LoadClass<AActor>(nullptr,TEXT("/Game/Gameplay/Checkpoint/BP_CheckpointStart.BP_CheckpointStart_C"));
    auto* Screen=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/Death/WBP_DeathScreen.WBP_DeathScreen"));
    if(!Manager || !Screen)return 1;
    auto* BP=Blueprint(TEXT("BP_CheckpointTrigger"),AActor::StaticClass(),false,TEXT("/Game/Gameplay/Checkpoint/"));
    USimpleConstructionScript* S=BP->SimpleConstructionScript;
    auto* Node=S->FindSCSNode(TEXT("ActivationBox"));
    if(!Node)
    {
        Node=S->CreateNode(UBoxComponent::StaticClass(),TEXT("ActivationBox"));
        S->GetDefaultSceneRootNode()->AddChildNode(Node);
    }
    auto* Box=CastChecked<UBoxComponent>(Node->ComponentTemplate);
    Box->SetBoxExtent(FVector(52,64,68));
    Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Box->SetCollisionResponseToAllChannels(ECR_Ignore);
    Box->SetCollisionResponseToChannel(ECC_Pawn,ECR_Overlap);
    Box->SetGenerateOverlapEvents(true);
    Box->SetCanEverAffectNavigation(false);
    FGraph B{BP,Events(BP)};
    auto* Event=B.Event(AActor::StaticClass(),TEXT("ReceiveActorBeginOverlap"),-700,0);
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),-700,260);
    auto* Same=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),-370,180);
    Wire(Player,TEXT("ReturnValue"),Same,TEXT("A"));
    Wire(Event,TEXT("OtherActor"),Same,TEXT("B"));
    auto* Filter=B.Branch(-120,0);
    Exec(Event,Filter); Wire(Same,TEXT("ReturnValue"),Filter,TEXT("Condition"));
    auto* Ref=CheckpointReference(B,Manager,Pin(Filter,TEXT("then")),0);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),670,200);
    Link(Ref,Pin(Valid,TEXT("Object")));
    auto* Found=B.Branch(900,0);
    Exec(Ref->GetOwningNode(),Found); Wire(Valid,TEXT("ReturnValue"),Found,TEXT("Condition"));
    auto* Dead=B.Get(TEXT("bIsDead"),960,280,Manager);
    Link(Ref,Pin(Dead,TEXT("self")));
    auto* Guard=B.Branch(1250,0);
    Exec(Found,Guard); Wire(Dead,TEXT("bIsDead"),Guard,TEXT("Condition"));
    auto* Move=B.Call(AActor::StaticClass(),TEXT("K2_SetActorLocationAndRotation"),1700,0);
    Wire(Guard,TEXT("else"),Move,TEXT("execute")); Link(Ref,Pin(Move,TEXT("self")));
    auto* Location=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),1360,310);
    auto* Rotation=B.Call(AActor::StaticClass(),TEXT("K2_GetActorRotation"),1360,460);
    Wire(Location,TEXT("ReturnValue"),Move,TEXT("NewLocation"));
    Wire(Rotation,TEXT("ReturnValue"),Move,TEXT("NewRotation"));
    Value(Move,TEXT("bTeleport"),TEXT("true"));
    auto* Saved=B.Branch(2110,0);
    Exec(Move,Saved); Wire(Move,TEXT("ReturnValue"),Saved,TEXT("Condition"));
    Exec(Saved,B.Call(AActor::StaticClass(),TEXT("K2_DestroyActor"),2400,0));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP))return 2;
    auto* Label=Cast<UTextBlock>(Screen->WidgetTree->FindWidget(TEXT("Eyebrow")));
    auto* Subtitle=Cast<UTextBlock>(Screen->WidgetTree->FindWidget(TEXT("MenuSubtitle")));
    if(!Label || !Subtitle)return 3;
    Label->SetText(FText::FromString(TEXT("LAST CHECKPOINT")));
    Subtitle->SetText(FText::FromString(TEXT("Continue from your last checkpoint.")));
    FBlueprintEditorUtils::MarkBlueprintAsModified(Screen);
    return Compile(Screen) && Save(BP) && Save(Screen) ? 0 : 4;
}
