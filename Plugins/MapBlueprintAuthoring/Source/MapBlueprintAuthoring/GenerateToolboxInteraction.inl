// Upgrade the existing actor in place. The saved Blueprint runs without this editor plugin.
static int32 GenerateToolboxInteraction()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/Toolbox/BP_Toolbox.BP_Toolbox"));
    if(!BP)return 1;
    USimpleConstructionScript* SCS=BP->SimpleConstructionScript;
    if(SCS->FindSCSNode(TEXT("LidPivot")))return Compile(BP)?0:2;
    auto* Root=SCS->GetDefaultSceneRootNode();
    auto Part=[&](const TCHAR* Name)
    {
        return CastChecked<UStaticMeshComponent>(SCS->FindSCSNode(Name)->ComponentTemplate);
    };
    auto* Red=CastChecked<UMaterial>(Part(TEXT("ToolChestBody"))->GetMaterial(0));
    auto* Dark=CastChecked<UMaterial>(Part(TEXT("LidSeam"))->GetMaterial(0));
    auto* Steel=CastChecked<UMaterial>(Part(TEXT("RearHinge0"))->GetMaterial(0));
    auto Reshape=[&](const TCHAR* Name,FVector Center,FVector Size)
    {
        auto* C=Part(Name);
        C->SetRelativeLocation(Center);
        C->SetRelativeScale3D(Size/100);
    };
    auto Box=[&](const TCHAR* Name,FVector Center,FVector Size,UMaterial* Mat,bool Block=false)
    {
        auto* Node=SafeCube(BP,Root,Name,Center,Size,Mat,Block);
        CastChecked<UStaticMeshComponent>(Node->ComponentTemplate)->SetMobility(EComponentMobility::Static);
    };

    // Keep the same silhouette and badge, but leave a real cavity inside the rim.
    Reshape(TEXT("ToolChestBody"),FVector(0,0,2.5),FVector(29,52,2));
    Reshape(TEXT("LidSeam"),FVector(14.2,0,22.8),FVector(1.6,53,1.4));
    Box(TEXT("RearRim"),FVector(-14.2,0,22.8),FVector(1.6,53,1.4),Dark);
    for(int I=0;I<2;++I)
    {
        const float Sign=I?1.f:-1.f;
        Box(I?TEXT("FrontWall"):TEXT("BackWall"),FVector(Sign*13.85,0,12.95),FVector(1.3,52,18.9),Red,true);
        Box(I?TEXT("SideA"):TEXT("SideB"),FVector(0,Sign*25.35,12.95),FVector(26.4,1.3,18.9),Red,true);
        Box(I?TEXT("RimA"):TEXT("RimB"),FVector(0,Sign*25.7,22.8),FVector(26.8,1.6,1.4),Dark);
        const float Y=Sign*17;
        Reshape(*FString::Printf(TEXT("LatchPlate%d"),I),FVector(15.1,Y,18.5),FVector(.8,5.5,8));
        Reshape(*FString::Printf(TEXT("LatchLoop%d"),I),FVector(16.5,Y,19.2),FVector(2,3.2,5));
        Reshape(*FString::Printf(TEXT("LatchLever%d"),I),FVector(17.8,Y,17.8),FVector(.7,3,5.5));
    }
    Box(TEXT("TrayLiner"),FVector(0,0,4),FVector(26.3,49.3,1),Dark);
    Box(TEXT("TrayDivider"),FVector(0,10,9),FVector(26.3,.85,10),Red);
    Box(TEXT("TrayEdge"),FVector(0,10,14.15),FVector(26.3,1.1,.6),Dark);

    // The existing hinges sit at the rear (-X). Positive pitch lifts the front edge.
    const FVector Axis(-15.6,0,23);
    auto* Hinge=SCS->CreateNode(USceneComponent::StaticClass(),TEXT("LidPivot"));
    Root->AddChildNode(Hinge);
    auto* Pivot=CastChecked<USceneComponent>(Hinge->ComponentTemplate);
    Pivot->SetRelativeLocation(Axis);
    Pivot->SetMobility(EComponentMobility::Movable);
    for(const TCHAR* Name:{TEXT("ToolChestLid"),TEXT("LidRaisedTop"),TEXT("HandleMount0"),
        TEXT("HandleMount1"),TEXT("HandleUpright0"),TEXT("HandleUpright1"),TEXT("CarryHandle")})
    {
        auto* N=SCS->FindSCSNode(Name);
        auto* C=Part(Name);
        C->SetRelativeLocation(C->GetRelativeLocation()-Axis);
        C->SetMobility(EComponentMobility::Movable);
        // Let the crosshair hit the handle even above the silhouette of the lid.
        C->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        Root->RemoveChildNode(N,false);
        Hinge->AddChildNode(N,false);
    }
    SafeCube(BP,Hinge,TEXT("LidInset"),FVector(0,0,23.35)-Axis,FVector(24,46,.4),Dark,false);
    SafeCube(BP,Hinge,TEXT("LidInside"),FVector(0,0,23.09)-Axis,FVector(21,43,.25),Red,false);
    for(int I=0;I<2;++I)
    {
        SafeCube(BP,Hinge,*FString::Printf(TEXT("LatchCatch%d"),I),FVector(15.9,I?17:-17,25.7)-Axis,
                 FVector(.8,5.5,3.8),Steel,false);
    }
    SafeTextComponent(BP,Root,TEXT("InteractionText"),TEXT("Press E"),FVector(2,0,47),4.5);
    auto* Prompt=CastChecked<UTextRenderComponent>(SCS->FindSCSNode(TEXT("InteractionText"))->ComponentTemplate);
    Prompt->SetVisibility(false);
    Prompt->SetMobility(EComponentMobility::Movable);
    Prompt->SetCastShadow(false);
    Var(BP,TEXT("bOpened"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("bFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("OpenAngle"),UEdGraphSchema_K2::PC_Real,TEXT("0"));
    auto* Focus=Function(BP,TEXT("RefreshInteraction"));
    auto* Open=Function(BP,TEXT("TryOpenToolbox"));
    auto* Graph=BP->UbergraphPages.Num()?BP->UbergraphPages[0].Get():Events(BP);
    if(!Compile(BP))return 3;
    SafeFocusGraph(BP,Focus,TEXT("bOpened"),TEXT("150"));
    {
        // Recheck the hit on the key press, then hide the prompt and release input.
        FGraph B{BP,Open};
        auto* Refresh=B.SelfCall(TEXT("RefreshInteraction"),250,0);Exec(B.Entry(),Refresh);
        auto* Gate=B.Branch(550,0);Exec(Refresh,Gate);
        Wire(B.Get(TEXT("bFocused"),520,220),TEXT("bFocused"),Gate,TEXT("Condition"));
        auto* Set=B.Set(TEXT("bOpened"),800,0);Exec(Gate,Set);
        Value(Set,TEXT("bOpened"),TEXT("true"));
        Exec(Set,B.SelfCall(TEXT("RefreshInteraction"),1100,0));
    }
    FGraph E{BP,Graph};
    auto* Input=E.Add<UK2Node_InputKey>(0,1700);
    Input->InputKey=EKeys::E;Input->bConsumeInput=true;Input->AllocateDefaultPins();
    Wire(Input,TEXT("Pressed"),E.SelfCall(TEXT("TryOpenToolbox"),300,1700),TEXT("execute"));
    auto* Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,0);
    auto* State=E.Branch(300,0);Exec(Tick,State);
    Wire(E.Get(TEXT("bOpened"),250,230),TEXT("bOpened"),State,TEXT("Condition"));
    {
        auto* Refresh=E.SelfCall(TEXT("RefreshInteraction"),600,850);
        Wire(State,TEXT("else"),Refresh,TEXT("execute"));
        auto* Gate=E.Branch(900,850);Exec(Refresh,Gate);
        Wire(E.Get(TEXT("bFocused"),860,1070),TEXT("bFocused"),Gate,TEXT("Condition"));
        auto* Camera=E.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCameraManager"),1000,1380);
        auto* Loc=E.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraLocation"),1340,1380);
        Wire(Camera,TEXT("ReturnValue"),Loc,TEXT("self"));
        auto* Ref=E.Get(TEXT("InteractionText"),1050,1050);
        auto* From=E.Call(USceneComponent::StaticClass(),TEXT("K2_GetComponentLocation"),1340,1110);
        Wire(Ref,TEXT("InteractionText"),From,TEXT("self"));
        auto* Facing=E.Call(UKismetMathLibrary::StaticClass(),TEXT("FindLookAtRotation"),1640,1180);
        Wire(From,TEXT("ReturnValue"),Facing,TEXT("Start"));Wire(Loc,TEXT("ReturnValue"),Facing,TEXT("Target"));
        auto* Turn=E.Call(USceneComponent::StaticClass(),TEXT("K2_SetWorldRotation"),1940,850);
        Exec(Gate,Turn);Wire(Ref,TEXT("InteractionText"),Turn,TEXT("self"));
        Wire(Facing,TEXT("ReturnValue"),Turn,TEXT("NewRotation"));
    }
    {
        // One half-second swing. No more traces, input or ticks once fully open.
        auto* Interp=E.Call(UKismetMathLibrary::StaticClass(),TEXT("FInterpTo_Constant"),630,390);
        Wire(E.Get(TEXT("OpenAngle"),300,400),TEXT("OpenAngle"),Interp,TEXT("Current"));
        Value(Interp,TEXT("Target"),TEXT("100"));Value(Interp,TEXT("InterpSpeed"),TEXT("200"));
        Wire(Tick,TEXT("DeltaSeconds"),Interp,TEXT("DeltaTime"));
        auto* Set=E.Set(TEXT("OpenAngle"),970,0);Exec(State,Set);
        Wire(Interp,TEXT("ReturnValue"),Set,TEXT("OpenAngle"));
        auto* Rot=E.Call(UKismetMathLibrary::StaticClass(),TEXT("MakeRotator"),1260,360);
        Wire(Set,TEXT("Output_Get"),Rot,TEXT("Pitch"));
        auto* Turn=E.Call(USceneComponent::StaticClass(),TEXT("K2_SetRelativeRotation"),1580,0);
        Exec(Set,Turn);Wire(E.Get(TEXT("LidPivot"),1260,220),TEXT("LidPivot"),Turn,TEXT("self"));
        Wire(Rot,TEXT("ReturnValue"),Turn,TEXT("NewRotation"));
        auto* Done=E.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),1780,490);
        Wire(Set,TEXT("Output_Get"),Done,TEXT("A"));Value(Done,TEXT("B"),TEXT("99.9999"));
        auto* Stop=E.Branch(2000,0);Exec(Turn,Stop);Wire(Done,TEXT("ReturnValue"),Stop,TEXT("Condition"));
        auto* Sleep=E.Call(AActor::StaticClass(),TEXT("SetActorTickEnabled"),2250,0);
        Exec(Stop,Sleep);Value(Sleep,TEXT("bEnabled"),TEXT("false"));
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(bFailed||!Compile(BP))return 4;
    auto* Defaults=BP->GeneratedClass->GetDefaultObject<AActor>();
    Defaults->PrimaryActorTick.bCanEverTick=true;
    Defaults->PrimaryActorTick.bStartWithTickEnabled=true;
    Defaults->PrimaryActorTick.TickInterval=.016f;
    FindFProperty<FIntProperty>(AActor::StaticClass(),TEXT("InputPriority"))->SetPropertyValue_InContainer(Defaults,10);
    return Save(BP)&&!bFailed?0:5;
}
