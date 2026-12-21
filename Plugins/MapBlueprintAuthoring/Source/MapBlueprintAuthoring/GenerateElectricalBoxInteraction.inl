// Upgrade the existing authored prop. Runtime interaction is stock Blueprint nodes.
static int32 GenerateElectricalBoxInteraction()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/ElectricalBox/BP_ElectricalBox.BP_ElectricalBox"));if(!BP)return 1;
    for(UEdGraph* G:BP->FunctionGraphs)if(G->GetFName()==TEXT("TryOpenPanel"))return Compile(BP)&&Save(BP)?0:2;
    USimpleConstructionScript* SCS=BP->SimpleConstructionScript;auto* Root=SCS->GetDefaultSceneRootNode();
    auto* Paint=ElectricalMaterial(TEXT("M_BoxPaint"),FLinearColor(.23,.27,.25),.35f);
    auto* Metal=ElectricalMaterial(TEXT("M_Galvanized"),FLinearColor(.31,.34,.35),.8f);
    auto* Black=ElectricalMaterial(TEXT("M_RubberBlack"),FLinearColor(.012,.015,.014));
    auto* Cream=ElectricalMaterial(TEXT("M_LabelIvory"),FLinearColor(.72,.72,.64));
    auto* Tape=ElectricalMaterial(TEXT("M_YellowSealingTape"),FLinearColor(.98,.71,.025));
    auto* Red=ElectricalMaterial(TEXT("M_WireRed"),FLinearColor(.33,.015,.009));
    auto* Blue=ElectricalMaterial(TEXT("M_WireBlue"),FLinearColor(.012,.06,.28));
    auto Cube=[&](const TCHAR* Name,FVector Pos,FVector Size,UMaterial* Mat,bool Block=false)
    {
        auto* N=SafeCube(BP,Root,Name,Pos,Size,Mat,Block);auto* C=CastChecked<UStaticMeshComponent>(N->ComponentTemplate);C->SetMobility(EComponentMobility::Static);return C;
    };
    // Replace the solid body with a back and four rim walls, keeping existing names.
    auto* Back=CastChecked<UStaticMeshComponent>(SCS->FindSCSNode(TEXT("Enclosure"))->ComponentTemplate);
    Back->SetRelativeLocation(FVector(1,0,0));Back->SetRelativeScale3D(FVector(.02,.52,.72));
    auto* Inset=CastChecked<UStaticMeshComponent>(SCS->FindSCSNode(TEXT("DoorGasket"))->ComponentTemplate);
    Inset->SetRelativeLocation(FVector(2.2,0,0));Inset->SetRelativeScale3D(FVector(.004,.485,.685));
    Cube(TEXT("EnclosureLeft"),FVector(9,25,0),FVector(18,2,72),Paint,true);
    Cube(TEXT("EnclosureRight"),FVector(9,-25,0),FVector(18,2,72),Paint,true);
    Cube(TEXT("EnclosureTop"),FVector(9,0,35),FVector(18,48,2),Paint,true);
    Cube(TEXT("EnclosureBottom"),FVector(9,0,-35),FVector(18,48,2),Paint,true);
    auto* Hinge=SCS->CreateNode(USceneComponent::StaticClass(),TEXT("PanelHinge"));Root->AddChildNode(Hinge);
    auto* Pivot=CastChecked<USceneComponent>(Hinge->ComponentTemplate);Pivot->SetRelativeLocation(FVector(19,24,0));Pivot->SetMobility(EComponentMobility::Movable);
    const TCHAR* Moving[]={TEXT("FrontCover"),TEXT("LatchPlate"),TEXT("LatchHandle"),TEXT("LockCylinder"),TEXT("LockSlot"),TEXT("NamePlate"),TEXT("PanelLabel"),TEXT("ServiceLabel"),TEXT("CircuitLabel"),TEXT("VentSlot0"),TEXT("VentSlot1"),TEXT("VentSlot2"),TEXT("VentSlot3"),TEXT("ElectricalHazardSymbol")};
    for(const auto* Name:Moving)
    {
        auto* N=SCS->FindSCSNode(Name);if(!N)return 3;
        auto* C=CastChecked<USceneComponent>(N->ComponentTemplate);
        C->SetRelativeLocation(C->GetRelativeLocation()-FVector(19,24,0));C->SetMobility(EComponentMobility::Movable);
        Root->RemoveChildNode(N,false);Hinge->AddChildNode(N,false);
    }
    auto* Cover=CastChecked<UStaticMeshComponent>(SCS->FindSCSNode(TEXT("FrontCover"))->ComponentTemplate);Cover->SetCollisionProfileName(TEXT("BlockAll"));
    for(int I=0;I<2;++I)
    {
        auto* C=Cube(*FString::Printf(TEXT("YellowTape%d"),I),FVector(20.4,0,I? -11:14),FVector(.18,55,4.6),Tape);
        C->SetRelativeRotation(FRotator(0,0,I?-13:14));C->SetCastShadow(false);
    }
    // Two DIN rails with twelve breakers, plus a main switch and insulated wiring.
    for(int Row=0;Row<2;++Row)
    {
        float Z=Row? -8:12;
        Cube(*FString::Printf(TEXT("DINRail%d"),Row),FVector(4,0,Z),FVector(2,43,3),Metal);
        for(int I=0;I<6;++I)
        {
            float Y=-17.5f+I*7;
            Cube(*FString::Printf(TEXT("Breaker%d_%d"),Row,I),FVector(7,Y,Z),FVector(5,5.8,12),Cream);
            Cube(*FString::Printf(TEXT("BreakerToggle%d_%d"),Row,I),FVector(10,Y,Z+1),FVector(2,3.2,4),Black);
            Cube(*FString::Printf(TEXT("BreakerMark%d_%d"),Row,I),FVector(9.6,Y,Z-3.7),FVector(.3,3,.6),Row?Blue:Red);
        }
    }
    Cube(TEXT("MainBreaker"),FVector(7,-10,-26),FVector(5,17,9),Black);
    Cube(TEXT("MainBreakerHandle"),FVector(10,-10,-25),FVector(3,11,3),Red);
    for(int I=0;I<4;++I)Cube(*FString::Printf(TEXT("WireRun%d"),I),FVector(4.5,18-I*2,-24),FVector(1,1,17),I%2?Blue:Red);
    SafeTextComponent(BP,Root,TEXT("InteractionText"),TEXT("press F to open"),FVector(22,0,46),4.2);
    auto* Prompt=CastChecked<UTextRenderComponent>(SCS->FindSCSNode(TEXT("InteractionText"))->ComponentTemplate);Prompt->SetVisibility(false);Prompt->SetMobility(EComponentMobility::Static);
    Var(BP,TEXT("bOpened"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("bFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("OpenAngle"),UEdGraphSchema_K2::PC_Real,TEXT("0"));
    auto* Focus=Function(BP,TEXT("RefreshInteraction"));auto* Open=Function(BP,TEXT("TryOpenPanel"));
    auto* Graph=BP->UbergraphPages.Num()?BP->UbergraphPages[0].Get():Events(BP);
    if(!Compile(BP))return 4;
    SafeFocusGraph(BP,Focus,TEXT("bOpened"));
    {
        FGraph B{BP,Open};auto* Refresh=B.SelfCall(TEXT("RefreshInteraction"),250,0);Exec(B.Entry(),Refresh);
        auto* Focused=B.Get(TEXT("bFocused"),250,300);auto* Gate=B.Branch(500,0);Exec(Refresh,Gate);Wire(Focused,TEXT("bFocused"),Gate,TEXT("Condition"));
        auto* Set=B.Set(TEXT("bOpened"),750,0);Wire(Gate,TEXT("then"),Set,TEXT("execute"));Value(Set,TEXT("bOpened"),TEXT("true"));
        UEdGraphPin* Tail=Pin(Set,TEXT("then"));
        for(int I=0;I<2;++I){FString Name=FString::Printf(TEXT("YellowTape%d"),I);auto* Ref=B.Get(*Name,1000+I*250,300);auto* Hide=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1000+I*250,0);Link(Tail,Pin(Hide,TEXT("execute")));Wire(Ref,*Name,Hide,TEXT("self"));Value(Hide,TEXT("bNewVisibility"),TEXT("false"));Tail=Pin(Hide,TEXT("then"));}
        auto* Ref=B.Get(TEXT("FrontCover"),1500,300);auto* Collision=B.Call(UPrimitiveComponent::StaticClass(),TEXT("SetCollisionEnabled"),1500,0);Link(Tail,Pin(Collision,TEXT("execute")));Wire(Ref,TEXT("FrontCover"),Collision,TEXT("self"));Value(Collision,TEXT("NewType"),TEXT("NoCollision"));
        auto* End=B.SelfCall(TEXT("RefreshInteraction"),1750,0);Exec(Collision,End);
    }
    {
        FGraph E{BP,Graph};auto* Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,0);auto* Update=E.SelfCall(TEXT("RefreshInteraction"),250,0);Exec(Tick,Update);
        auto* Opened=E.Get(TEXT("bOpened"),250,300);auto* Gate=E.Branch(500,0);Exec(Update,Gate);Wire(Opened,TEXT("bOpened"),Gate,TEXT("Condition"));
        auto* Angle=E.Get(TEXT("OpenAngle"),500,400);auto* Interp=E.Call(UKismetMathLibrary::StaticClass(),TEXT("FInterpTo_Constant"),750,400);Wire(Angle,TEXT("OpenAngle"),Interp,TEXT("Current"));Value(Interp,TEXT("Target"),TEXT("105"));Wire(Tick,TEXT("DeltaSeconds"),Interp,TEXT("DeltaTime"));Value(Interp,TEXT("InterpSpeed"),TEXT("210"));
        auto* Set=E.Set(TEXT("OpenAngle"),1000,0);Wire(Gate,TEXT("then"),Set,TEXT("execute"));Wire(Interp,TEXT("ReturnValue"),Set,TEXT("OpenAngle"));
        auto* Rot=E.Call(UKismetMathLibrary::StaticClass(),TEXT("MakeRotator"),1250,400);Wire(Set,TEXT("Output_Get"),Rot,TEXT("Yaw"));
        auto* Ref=E.Get(TEXT("PanelHinge"),1250,700);auto* Turn=E.Call(USceneComponent::StaticClass(),TEXT("K2_SetRelativeRotation"),1500,0);Exec(Set,Turn);Wire(Ref,TEXT("PanelHinge"),Turn,TEXT("self"));Wire(Rot,TEXT("ReturnValue"),Turn,TEXT("NewRotation"));
        auto* Input=E.Add<UK2Node_InputKey>(0,1000);Input->InputKey=EKeys::F;Input->bConsumeInput=true;Input->AllocateDefaultPins();auto* Call=E.SelfCall(TEXT("TryOpenPanel"),250,1000);Wire(Input,TEXT("Pressed"),Call,TEXT("execute"));
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);if(!Compile(BP))return 5;
    auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>();CDO->PrimaryActorTick.bCanEverTick=true;CDO->PrimaryActorTick.bStartWithTickEnabled=true;CDO->PrimaryActorTick.TickInterval=.016f;
    FindFProperty<FIntProperty>(AActor::StaticClass(),TEXT("InputPriority"))->SetPropertyValue_InContainer(CDO,10);
    return Save(BP)&&!bFailed?0:6;
}
