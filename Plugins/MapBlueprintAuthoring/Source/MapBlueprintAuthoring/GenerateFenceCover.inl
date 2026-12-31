// All runtime behavior lives in the generated Blueprint.
static int32 GenerateFenceCover()
{
    bFailed=false;
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/Yard/SM_SilverSheet.SM_SilverSheet"));
    if(!Mesh)return 1;
    auto* BP=Blueprint(TEXT("BP_FenceCover"),AActor::StaticClass(),false,TEXT("/Game/Props/Yard/"));
    USimpleConstructionScript* S=BP->SimpleConstructionScript;
    auto* Root=S->GetDefaultSceneRootNode();
    auto Part=[&](UClass* Class,const TCHAR* Name){
        if(auto* Node=S->FindSCSNode(Name))return Node->ComponentTemplate.Get();
        auto* Node=S->CreateNode(Class,Name);
        Root->AddChildNode(Node);
        return Node->ComponentTemplate.Get();
    };
    auto* Sheet=CastChecked<UStaticMeshComponent>(Part(UStaticMeshComponent::StaticClass(),TEXT("Sheet")));
    Sheet->SetStaticMesh(Mesh);
    Sheet->SetMobility(EComponentMobility::Movable);
    Sheet->SetRelativeLocation(FVector(0,0,-19));
    Sheet->SetCollisionProfileName(TEXT("NoCollision"));
    Sheet->SetCanEverAffectNavigation(false);
    // Keep the opening blocked while lifting, without pushing the pawn with the moving sheet.
    auto* Block=CastChecked<UBoxComponent>(Part(UBoxComponent::StaticClass(),TEXT("OpeningBlock")));
    Block->SetRelativeLocation(FVector(0,0,-19));
    Block->SetBoxExtent(FVector(4,77,68.5));
    Block->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Block->SetGenerateOverlapEvents(false);
    Block->SetCanEverAffectNavigation(false);
    if(!S->FindSCSNode(TEXT("InteractionText")))
        SafeTextComponent(BP,Root,TEXT("InteractionText"),TEXT("Press E"),FVector(12,0,0),7);
    auto* Text=CastChecked<UTextRenderComponent>(S->FindSCSNode(TEXT("InteractionText"))->ComponentTemplate);
    Text->SetVisibility(false);
    Text->SetMobility(EComponentMobility::Movable);
    Text->SetCastShadow(false);
    Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Var(BP,TEXT("bOpened"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("bFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    auto* Focus=Function(BP,TEXT("RefreshInteraction"));
    auto* Graph=BP->UbergraphPages.Num()?BP->UbergraphPages[0].Get():Events(BP);
    if(!Compile(BP))return 2;
    SafeFocusGraph(BP,Focus,TEXT("bOpened"),TEXT("185"));
    FGraph E{BP,Graph};
    auto* Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,0);
    auto* Closed=E.Branch(270,0);Exec(Tick,Closed);
    Wire(E.Get(TEXT("bOpened"),200,210),TEXT("bOpened"),Closed,TEXT("Condition"));
    auto* Check=E.SelfCall(TEXT("RefreshInteraction"),550,0);
    Wire(Closed,TEXT("else"),Check,TEXT("execute"));
    auto* Visible=E.Branch(870,0);Exec(Check,Visible);
    Wire(E.Get(TEXT("bFocused"),790,200),TEXT("bFocused"),Visible,TEXT("Condition"));
    // Face the viewer on either side, with a small offset from the corrugations.
    auto* Cam=E.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCameraManager"),500,660);
    auto* Eye=E.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraLocation"),840,640);
    Wire(Cam,TEXT("ReturnValue"),Eye,TEXT("self"));
    auto* Base=E.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),850,400);
    auto* Look=E.Call(UKismetMathLibrary::StaticClass(),TEXT("FindLookAtRotation"),1140,530);
    Wire(Base,TEXT("ReturnValue"),Look,TEXT("Start"));Wire(Eye,TEXT("ReturnValue"),Look,TEXT("Target"));
    auto* Dir=E.Call(UKismetMathLibrary::StaticClass(),TEXT("GetForwardVector"),1440,520);
    Wire(Look,TEXT("ReturnValue"),Dir,TEXT("InRot"));
    auto* Scale=E.Call(UKismetMathLibrary::StaticClass(),TEXT("Multiply_VectorFloat"),1740,475);
    Wire(Dir,TEXT("ReturnValue"),Scale,TEXT("A"));Value(Scale,TEXT("B"),TEXT("13"));
    auto* Pos=E.Call(UKismetMathLibrary::StaticClass(),TEXT("Add_VectorVector"),2010,375);
    Wire(Base,TEXT("ReturnValue"),Pos,TEXT("A"));Wire(Scale,TEXT("ReturnValue"),Pos,TEXT("B"));
    auto* Face=E.Call(USceneComponent::StaticClass(),TEXT("K2_SetWorldLocationAndRotation"),2350,0);
    Exec(Visible,Face);Wire(E.Get(TEXT("InteractionText"),1940,150),TEXT("InteractionText"),Face,TEXT("self"));
    Wire(Pos,TEXT("ReturnValue"),Face,TEXT("NewLocation"));Wire(Look,TEXT("ReturnValue"),Face,TEXT("NewRotation"));

    auto* Key=E.Add<UK2Node_InputKey>(0,1000);
    Key->InputKey=EKeys::E;Key->bConsumeInput=true;Key->AllocateDefaultPins();
    auto* Recheck=E.SelfCall(TEXT("RefreshInteraction"),280,1000);
    Wire(Key,TEXT("Pressed"),Recheck,TEXT("execute"));
    auto* Gate=E.Branch(600,1000);Exec(Recheck,Gate);
    Wire(E.Get(TEXT("bFocused"),560,1200),TEXT("bFocused"),Gate,TEXT("Condition"));
    auto* Set=E.Set(TEXT("bOpened"),850,1000);Exec(Gate,Set);Value(Set,TEXT("bOpened"),TEXT("true"));
    UEdGraphNode* Tail=E.SelfCall(TEXT("RefreshInteraction"),1090,1000);Exec(Set,Tail);
    auto Move=[&](int X,FVector Location,FRotator Rotation,float Duration){
        auto* N=E.Call(UKismetSystemLibrary::StaticClass(),TEXT("MoveComponentTo"),X,1000);
        auto* In=N->FindPin(TEXT("Move"));
        if(!In)In=N->FindPin(TEXT("execute"));
        if(!In){bFailed=true;return;}
        Link(Pin(Tail,TEXT("then")),In);
        Wire(E.Get(TEXT("Sheet"),X,1680),TEXT("Sheet"),N,TEXT("Component"));
        Value(N,TEXT("TargetRelativeLocation"),FString::Printf(TEXT("%f,%f,%f"),Location.X,Location.Y,Location.Z));
        Value(N,TEXT("TargetRelativeRotation"),FString::Printf(TEXT("%f,%f,%f"),Rotation.Pitch,Rotation.Yaw,Rotation.Roll));
        Value(N,TEXT("bEaseOut"),TEXT("true"));Value(N,TEXT("bEaseIn"),TEXT("true"));
        Value(N,TEXT("OverTime"),FString::SanitizeFloat(Duration));
        Tail=N;
    };
    Move(1450,FVector(16,0,15),FRotator(-11,0,0),.26f);
    Move(1900,FVector(77,63,13),FRotator(-5,-48,0),.35f);
    Move(2350,FVector(100,126,-19.5),FRotator(7,-90,0),.33f);
    auto* Release=E.Call(AActor::StaticClass(),TEXT("SetActorEnableCollision"),2820,1000);
    Exec(Tail,Release);Value(Release,TEXT("bNewActorEnableCollision"),TEXT("false"));
    auto* Sleep=E.Call(AActor::StaticClass(),TEXT("SetActorTickEnabled"),3190,1000);
    Exec(Release,Sleep);Value(Sleep,TEXT("bEnabled"),TEXT("false"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(bFailed||!Compile(BP))return 3;
    auto* Defaults=BP->GeneratedClass->GetDefaultObject<AActor>();
    Defaults->PrimaryActorTick.bCanEverTick=true;
    Defaults->PrimaryActorTick.bStartWithTickEnabled=true;
    Defaults->PrimaryActorTick.TickInterval=.033f;
    FindFProperty<FIntProperty>(AActor::StaticClass(),TEXT("InputPriority"))->SetPropertyValue_InContainer(Defaults,10);
    return Save(BP)?0:4;
}
