// Offline Blueprint authoring only. The monitor's local front is +Y.
static UWidgetBlueprint* StudyPowerNotice()
{
    auto* W=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_NoPower"),UUserWidget::StaticClass(),true,TEXT("/Game/Props/StudyPC/")));
    if(W->WidgetTree)W->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(W,TEXT("WidgetTree"),RF_Transactional);
    W->WidgetTree=Tree;
    auto* Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Root"));
    Tree->RootWidget=Root;
    auto* Label=Text(Tree,TEXT("PowerMessage"),TEXT("no power"),30,FLinearColor::White);
    Label->SetJustification(ETextJustify::Center);
    auto Font=Label->GetFont();Font.OutlineSettings.OutlineSize=2;
    Font.OutlineSettings.OutlineColor=FLinearColor(0,0,0,.9);
    Label->SetFont(Font);Label->SetShadowOffset(FVector2D(1,2));
    Label->SetShadowColorAndOpacity(FLinearColor(0,0,0,.75));
    Place(Root,Label,-180,-28,360,56)->SetAnchors(FAnchors(.5,.77));
    if(!Compile(W))return nullptr;
    auto* Default=W->GeneratedClass->GetDefaultObject<UUserWidget>();
    Default->SetVisibility(ESlateVisibility::HitTestInvisible);
    Default->SetIsFocusable(false);
    return Save(W)?W:nullptr;
}

static void StudyComputerParts(UBlueprint* BP)
{
    USimpleConstructionScript* S=BP->SimpleConstructionScript;
    auto Part=[&](UClass* Type,const TCHAR* Name,FVector Pos,FRotator Rot)
    {
        auto* N=S->FindSCSNode(Name);
        if(!N){N=S->CreateNode(Type,Name);S->GetDefaultSceneRootNode()->AddChildNode(N);}
        auto* C=CastChecked<USceneComponent>(N->ComponentTemplate);
        C->SetRelativeLocation(Pos);C->SetRelativeRotation(Rot);
        return C;
    };
    auto* Screen=CastChecked<UBoxComponent>(Part(UBoxComponent::StaticClass(),TEXT("ScreenSurface"),FVector(0,19.95,24.5),FRotator::ZeroRotator));
    Screen->SetBoxExtent(FVector(18.6,1,13.8));
    Screen->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Screen->SetCollisionResponseToAllChannels(ECR_Ignore);
    Screen->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    Screen->SetGenerateOverlapEvents(false);Screen->SetCanEverAffectNavigation(false);
    auto* Prompt=CastChecked<UTextRenderComponent>(Part(UTextRenderComponent::StaticClass(),TEXT("ScreenPrompt"),FVector(0,21.25,30.5),FRotator(0,90,0)));
    Prompt->SetText(FText::FromString(TEXT("press e")));
    Prompt->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));
    Prompt->SetTextRenderColor(FColor::White);Prompt->SetWorldSize(4.1f);
    Prompt->HorizontalAlignment=EHTA_Center;Prompt->VerticalAlignment=EVRTA_TextCenter;
    Prompt->SetCollisionEnabled(ECollisionEnabled::NoCollision);Prompt->SetCastShadow(false);Prompt->SetVisibility(false);
    auto* Cam=CastChecked<UCameraComponent>(Part(UCameraComponent::StaticClass(),TEXT("ScreenCamera"),FVector(0,67,24.5),FRotator(0,-90,0)));
    Cam->SetAutoActivate(true);Cam->SetFieldOfView(73);Cam->bConstrainAspectRatio=false;
}

// Change the input stack only when the crosshair enters or leaves the screen.
static void StudyFocusGraph(UBlueprint* BP,UEdGraph* G)
{
    FGraph B{BP,G};
    auto* Cam=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCameraManager"),0,300);
    auto* Eye=B.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraLocation"),280,240);
    auto* Rot=B.Call(APlayerCameraManager::StaticClass(),TEXT("GetCameraRotation"),280,490);
    Wire(Cam,TEXT("ReturnValue"),Eye,TEXT("self"));Wire(Cam,TEXT("ReturnValue"),Rot,TEXT("self"));
    auto* Forward=B.Call(UKismetMathLibrary::StaticClass(),TEXT("GetForwardVector"),560,480);
    Wire(Rot,TEXT("ReturnValue"),Forward,TEXT("InRot"));
    auto* Ray=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Multiply_VectorFloat"),800,480);
    Wire(Forward,TEXT("ReturnValue"),Ray,TEXT("A"));Value(Ray,TEXT("B"),TEXT("150"));
    auto* End=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Add_VectorVector"),1040,340);
    Wire(Eye,TEXT("ReturnValue"),End,TEXT("A"));Wire(Ray,TEXT("ReturnValue"),End,TEXT("B"));
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),320,790);
    auto* Ignore=B.Add<UK2Node_MakeArray>(840,760);Ignore->AllocateDefaultPins();
    Wire(Player,TEXT("ReturnValue"),Ignore,TEXT("[0]"));
    auto* Trace=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("LineTraceSingle"),1320,0);
    Exec(B.Entry(),Trace);Wire(Eye,TEXT("ReturnValue"),Trace,TEXT("Start"));Wire(End,TEXT("ReturnValue"),Trace,TEXT("End"));
    Value(Trace,TEXT("TraceChannel"),TEXT("TraceTypeQuery1"));Value(Trace,TEXT("bIgnoreSelf"),TEXT("false"));
    Wire(Ignore,TEXT("Array"),Trace,TEXT("ActorsToIgnore"));
    auto* Hit=B.Call(UGameplayStatics::StaticClass(),TEXT("BreakHitResult"),1640,320);
    Wire(Trace,TEXT("OutHit"),Hit,TEXT("Hit"));
    auto* Screen=B.Get(TEXT("ScreenSurface"),1660,130);
    auto* Same=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),1980,340);
    Wire(Hit,TEXT("HitComponent"),Same,TEXT("A"));Wire(Screen,TEXT("ScreenSurface"),Same,TEXT("B"));
    auto* Normal=B.Call(USceneComponent::StaticClass(),TEXT("GetRightVector"),1940,700);
    Wire(Screen,TEXT("ScreenSurface"),Normal,TEXT("self"));
    auto* Dot=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Dot_VectorVector"),2210,630);
    Wire(Normal,TEXT("ReturnValue"),Dot,TEXT("A"));Wire(Hit,TEXT("ImpactNormal"),Dot,TEXT("B"));
    auto* Front=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),2430,620);
    Wire(Dot,TEXT("ReturnValue"),Front,TEXT("A"));Value(Front,TEXT("B"),TEXT("0.95"));
    auto* Allow=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),2640,400);
    Wire(Same,TEXT("ReturnValue"),Allow,TEXT("A"));Wire(Front,TEXT("ReturnValue"),Allow,TEXT("B"));
    auto* Old=B.Get(TEXT("bMonitorFocused"),2620,170);
    auto* Changed=B.Call(UKismetMathLibrary::StaticClass(),TEXT("NotEqual_BoolBool"),2880,270);
    Wire(Old,TEXT("bMonitorFocused"),Changed,TEXT("A"));Wire(Allow,TEXT("ReturnValue"),Changed,TEXT("B"));
    auto* Update=B.Branch(3100,0);Exec(Trace,Update);Wire(Changed,TEXT("ReturnValue"),Update,TEXT("Condition"));
    auto* Store=B.Set(TEXT("bMonitorFocused"),3380,0);Exec(Update,Store);Wire(Allow,TEXT("ReturnValue"),Store,TEXT("bMonitorFocused"));
    auto* Prompt=B.Get(TEXT("ScreenPrompt"),3350,350);
    auto* Visible=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),3660,0);
    Exec(Store,Visible);Wire(Prompt,TEXT("ScreenPrompt"),Visible,TEXT("self"));Wire(Store,TEXT("Output_Get"),Visible,TEXT("bNewVisibility"));
    auto* Gate=B.Branch(3930,0);Exec(Visible,Gate);Wire(Store,TEXT("Output_Get"),Gate,TEXT("Condition"));
    auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),3910,550);
    for(int I=0;I<2;++I)
    {
        auto* Input=B.Call(AActor::StaticClass(),I?TEXT("DisableInput"):TEXT("EnableInput"),4200,I*250);
        Wire(Gate,I?TEXT("else"):TEXT("then"),Input,TEXT("execute"));Wire(PC,TEXT("ReturnValue"),Input,TEXT("PlayerController"));
    }
}

// Temporarily hide the normal gameplay overlay without touching menus or warnings.
static void StudyOverlayGraphs(UBlueprint* BP,UEdGraph* Hide,UEdGraph* Restore,UClass* Overlay)
{
    FGraph B{BP,Hide};
    auto* Find=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("GetAllWidgetsOfClass"),260,0);
    Schema()->TrySetDefaultObject(*Pin(Find,TEXT("WidgetClass")),Overlay);
    Find->PinDefaultValueChanged(Pin(Find,TEXT("WidgetClass")));
    Value(Find,TEXT("TopLevelOnly"),TEXT("true"));Exec(B.Entry(),Find);
    auto* Loop=Each(B,600,0);
    Wire(Find,TEXT("then"),Loop,TEXT("Exec"));Wire(Find,TEXT("FoundWidgets"),Loop,TEXT("Array"));
    auto* Ref=B.Set(TEXT("InspectionHUD"),920,0);
    Wire(Loop,TEXT("LoopBody"),Ref,TEXT("execute"));Wire(Loop,TEXT("Array Element"),Ref,TEXT("InspectionHUD"));
    auto* Old=B.Call(UWidget::StaticClass(),TEXT("GetVisibility"),1180,220);
    Wire(Ref,TEXT("Output_Get"),Old,TEXT("self"));
    auto* SaveState=B.Set(TEXT("PreviousHUDVisibility"),1450,0);Exec(Ref,SaveState);
    Wire(Old,TEXT("ReturnValue"),SaveState,TEXT("PreviousHUDVisibility"));
    auto* Collapse=B.Call(UWidget::StaticClass(),TEXT("SetVisibility"),1800,0);Exec(SaveState,Collapse);
    Wire(Ref,TEXT("Output_Get"),Collapse,TEXT("self"));Value(Collapse,TEXT("InVisibility"),TEXT("Collapsed"));

    FGraph R{BP,Restore};
    auto* HUD=R.Get(TEXT("InspectionHUD"),0,460);
    auto* Valid=R.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),300,260);
    Wire(HUD,TEXT("InspectionHUD"),Valid,TEXT("Object"));
    auto* Gate=R.Branch(580,0);Exec(R.Entry(),Gate);Wire(Valid,TEXT("ReturnValue"),Gate,TEXT("Condition"));
    auto* State=R.Get(TEXT("PreviousHUDVisibility"),570,330);
    auto* Show=R.Call(UWidget::StaticClass(),TEXT("SetVisibility"),870,0);Exec(Gate,Show);
    Wire(HUD,TEXT("InspectionHUD"),Show,TEXT("self"));Wire(State,TEXT("PreviousHUDVisibility"),Show,TEXT("InVisibility"));
    auto* Clear=R.Set(TEXT("InspectionHUD"),1170,0);Exec(Show,Clear);
}

static int32 BuildStudyComputerInteraction()
{
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/StudyPC/BP_StudyComputer.BP_StudyComputer"));
    if(!BP || !BP->SimpleConstructionScript || !BP->SimpleConstructionScript->FindSCSNode(TEXT("Monitor")))return 1;
    auto* W=StudyPowerNotice();if(!W)return 2;
    StudyComputerParts(BP);
    Var(BP,TEXT("bMonitorFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("bCheckingPower"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    auto* Focus=MenuFunction(BP,TEXT("RefreshMonitorFocus"));
    auto* Overlay=LoadClass<UUserWidget>(nullptr,TEXT("/Game/Variant_Shooter/UI/UI_Shooter.UI_Shooter_C"));
    if(!Overlay)return 7;
    Var(BP,TEXT("InspectionHUD"),UEdGraphSchema_K2::PC_Object,TEXT(""),UUserWidget::StaticClass());
    Var(BP,TEXT("PreviousHUDVisibility"),UEdGraphSchema_K2::PC_Byte,TEXT("Visible"),StaticEnum<ESlateVisibility>());
    auto* HideHUD=MenuFunction(BP,TEXT("HideInspectionHUD"));
    auto* RestoreHUD=MenuFunction(BP,TEXT("RestoreInspectionHUD"));
    auto* Graph=BP->UbergraphPages.IsEmpty()?Events(BP):BP->UbergraphPages[0].Get();
    // Only replace nodes authored by this commandlet.
    TArray<UEdGraphNode*> Previous;
    for(UEdGraphNode* N:Graph->Nodes)
        if(N->NodeComment.StartsWith(TEXT("PC inspect:")))Previous.Add(N);
    for(auto* N:Previous)N->DestroyNode();
    UK2Node_Event* Tick=nullptr;
    for(UEdGraphNode* N:Graph->Nodes)
        if(auto* E=Cast<UK2Node_Event>(N); E && E->EventReference.GetMemberName()==TEXT("ReceiveTick"))Tick=E;
    if(Tick && !Pin(Tick,TEXT("then"))->LinkedTo.IsEmpty())return 3;
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP))return 4;
    StudyFocusGraph(BP,Focus);
    StudyOverlayGraphs(BP,HideHUD,RestoreHUD,Overlay);

    FGraph B{BP,Graph};
    if(!Tick)Tick=B.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,700);
    Tick->SetEnabledState(ENodeEnabledState::Enabled);
    const int32 First=Graph->Nodes.Num();
    auto* Busy=B.Get(TEXT("bCheckingPower"),0,1010);
    auto* Idle=B.Branch(340,710);Exec(Tick,Idle);Wire(Busy,TEXT("bCheckingPower"),Idle,TEXT("Condition"));
    auto* Refresh=B.SelfCall(TEXT("RefreshMonitorFocus"),600,750);
    Wire(Idle,TEXT("else"),Refresh,TEXT("execute"));
    auto* Key=B.Add<UK2Node_InputKey>(0,1280);
    Key->InputKey=EKeys::E;Key->bConsumeInput=true;Key->bExecuteWhenPaused=false;Key->AllocateDefaultPins();
    auto* Guard=B.Branch(340,1280);Wire(Key,TEXT("Pressed"),Guard,TEXT("execute"));
    Wire(Busy,TEXT("bCheckingPower"),Guard,TEXT("Condition"));
    auto* Recheck=B.SelfCall(TEXT("RefreshMonitorFocus"),600,1320);Wire(Guard,TEXT("else"),Recheck,TEXT("execute"));
    auto* Focused=B.Get(TEXT("bMonitorFocused"),860,1600);
    auto* Allowed=B.Branch(1100,1320);Exec(Recheck,Allowed);Wire(Focused,TEXT("bMonitorFocused"),Allowed,TEXT("Condition"));
    auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),1550,1960);
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),1600,2220);
    auto* View=B.Call(AController::StaticClass(),TEXT("GetViewTarget"),1900,1690);Wire(PC,TEXT("ReturnValue"),View,TEXT("self"));
    auto* Playing=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),2180,1630);
    Wire(View,TEXT("ReturnValue"),Playing,TEXT("A"));Wire(Player,TEXT("ReturnValue"),Playing,TEXT("B"));
    auto* PlayerView=B.Branch(2400,1320);Exec(Allowed,PlayerView);Wire(Playing,TEXT("ReturnValue"),PlayerView,TEXT("Condition"));
    auto* Enter=B.Set(TEXT("bCheckingPower"),2650,1320);
    Exec(PlayerView,Enter);Value(Enter,TEXT("bCheckingPower"),TEXT("true"));
    auto* Clear=B.Set(TEXT("bMonitorFocused"),2920,1320);Exec(Enter,Clear);Value(Clear,TEXT("bMonitorFocused"),TEXT("false"));
    auto* Prompt=B.Get(TEXT("ScreenPrompt"),3000,1650);
    auto* Hide=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),3220,1320);
    Exec(Clear,Hide);Wire(Prompt,TEXT("ScreenPrompt"),Hide,TEXT("self"));Value(Hide,TEXT("bNewVisibility"),TEXT("false"));
    auto* Self=B.Add<UK2Node_Self>(3900,1670);Self->AllocateDefaultPins();
    UEdGraphNode* Tail=Hide;
    int X=3520;
    auto Append=[&](UClass* Type,const TCHAR* Name)
    {
        auto* N=B.Call(Type,Name,X,1320);X+=320;Exec(Tail,N);Tail=N;return N;
    };
    auto Control=[&](bool Lock)
    {
        auto* Move=Append(AController::StaticClass(),TEXT("SetIgnoreMoveInput"));
        Wire(PC,TEXT("ReturnValue"),Move,TEXT("self"));Value(Move,TEXT("bNewMoveInput"),Lock?TEXT("true"):TEXT("false"));
        auto* Look=Append(AController::StaticClass(),TEXT("SetIgnoreLookInput"));
        Wire(PC,TEXT("ReturnValue"),Look,TEXT("self"));Value(Look,TEXT("bNewLookInput"),Lock?TEXT("true"):TEXT("false"));
    };
    auto Blend=[&](UEdGraphPin* Target)
    {
        auto* N=Append(APlayerController::StaticClass(),TEXT("SetViewTargetWithBlend"));
        Wire(PC,TEXT("ReturnValue"),N,TEXT("self"));Link(Target,Pin(N,TEXT("NewViewTarget")));
        Value(N,TEXT("BlendTime"),TEXT("0.55"));Value(N,TEXT("BlendFunc"),TEXT("VTBlend_Cubic"));
        Value(N,TEXT("bLockOutgoing"),TEXT("true"));
    };
    auto Delay=[&](const TCHAR* Seconds)
    {
        auto* N=Append(UKismetSystemLibrary::StaticClass(),TEXT("Delay"));Value(N,TEXT("Duration"),Seconds);
    };
    Control(true);
    auto* HideOverlay=B.SelfCall(TEXT("HideInspectionHUD"),X,1320);X+=320;Exec(Tail,HideOverlay);Tail=HideOverlay;
    Blend(Pin(Self,TEXT("self")));
    Delay(TEXT("2.55")); // 0.55 s push, then 2 s stationary at the dark screen.
    Blend(Pin(Player,TEXT("ReturnValue")));
    Delay(TEXT("0.58"));
    Control(false);
    auto* RestoreOverlay=B.SelfCall(TEXT("RestoreInspectionHUD"),X,1320);X+=320;Exec(Tail,RestoreOverlay);Tail=RestoreOverlay;
    auto* Disable=Append(AActor::StaticClass(),TEXT("DisableInput"));Wire(PC,TEXT("ReturnValue"),Disable,TEXT("PlayerController"));
    auto* Notice=B.Add<UK2Node_CreateWidget>(X,1320);Notice->AllocateDefaultPins();
    Schema()->TrySetDefaultObject(*Notice->GetClassPin(),W->GeneratedClass);Notice->PinDefaultValueChanged(Notice->GetClassPin());
    Link(Pin(PC,TEXT("ReturnValue")),Notice->GetOwningPlayerPin());Exec(Tail,Notice);Tail=Notice;X+=360;
    auto* Show=Append(UUserWidget::StaticClass(),TEXT("AddToViewport"));
    Link(Notice->GetResultPin(),Pin(Show,TEXT("self")));Value(Show,TEXT("ZOrder"),TEXT("30"));
    Delay(TEXT("2.0"));
    auto* Remove=Append(UWidget::StaticClass(),TEXT("RemoveFromParent"));Link(Notice->GetResultPin(),Pin(Remove,TEXT("self")));
    auto* Reset=B.Set(TEXT("bCheckingPower"),X,1320);Exec(Tail,Reset);Value(Reset,TEXT("bCheckingPower"),TEXT("false"));
    for(int32 I=First;I<Graph->Nodes.Num();++I)Graph->Nodes[I]->NodeComment=TEXT("PC inspect: no power");
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(bFailed || !Compile(BP))return 5;
    auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>();
    CDO->PrimaryActorTick.bCanEverTick=true;CDO->PrimaryActorTick.bStartWithTickEnabled=true;
    CDO->PrimaryActorTick.TickInterval=.04f;
    return Save(BP)?0:6;
}
