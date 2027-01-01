// Editor authoring only. All runtime behavior remains editable Blueprint.
static int32 BuildWarningManager(UBlueprint* Enemy,UBlueprint* Player,UWidgetBlueprint* W,USoundBase* Sound);
static int32 BuildThreatWarning(bool ManagerOnly=false)
{
    auto* Enemy=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    auto* Player=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter.BP_ShooterCharacter"));
    auto* Sound=LoadObject<USoundBase>(nullptr,TEXT("/Game/SFX/EnemyFootsteps/S_EnemyArrivalWarning.S_EnemyArrivalWarning"));
    if(!Enemy||!Player||!Sound)return 1;
    if(ManagerOnly)
    {
        auto* W=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/Threat/WBP_ThreatPrompt.WBP_ThreatPrompt"));
        return W ? BuildWarningManager(Enemy,Player,W,Sound) : 1;
    }
    Var(Enemy,TEXT("bSpawnWarningEnabled"),UEdGraphSchema_K2::PC_Boolean,TEXT("true"));
    Var(Enemy,TEXT("bSpawnWarningPending"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(Enemy,TEXT("bThreatRunLatched"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Enemy,TEXT("bSpawnWarningEnabled"),false);
    if(!Compile(Enemy))return 2;
    UEdGraph* EG=nullptr;UEdGraphNode* Begin=nullptr;bool Installed=false;
    for(UEdGraph* G:Enemy->UbergraphPages) for(UEdGraphNode* N:G->Nodes)
    {
        if(N->NodeComment==TEXT("SpawnWarning5Seconds_v1"))Installed=true;
        if(auto* E=Cast<UK2Node_Event>(N))if(E->EventReference.GetMemberName()==TEXT("ReceiveBeginPlay")){Begin=N;EG=G;}
    }
    if(!Begin)return 3;
    if(!Installed)
    {
        FGraph B{Enemy,EG};auto Old=Pin(Begin,TEXT("then"))->LinkedTo;Pin(Begin,TEXT("then"))->BreakAllPinLinks();
        auto* Gate=B.Branch(0,-1900);Gate->NodeComment=TEXT("SpawnWarning5Seconds_v1");Exec(Begin,Gate);
        auto* Enabled=B.Get(TEXT("bSpawnWarningEnabled"),-250,-1700);Wire(Enabled,TEXT("bSpawnWarningEnabled"),Gate,TEXT("Condition"));
        for(auto* P:Old)Link(Pin(Gate,TEXT("else")),P);
        auto* Pending=B.Set(TEXT("bSpawnWarningPending"),250,-1900);Value(Pending,TEXT("bSpawnWarningPending"),TEXT("true"));Exec(Gate,Pending);
        auto* Hide=B.Call(AActor::StaticClass(),TEXT("SetActorHiddenInGame"),500,-1900);Value(Hide,TEXT("bNewHidden"),TEXT("true"));Exec(Pending,Hide);
        auto* Collision=B.Call(AActor::StaticClass(),TEXT("SetActorEnableCollision"),750,-1900);Value(Collision,TEXT("bNewActorEnableCollision"),TEXT("false"));Exec(Hide,Collision);
        auto* Movement=B.Get(TEXT("CharacterMovement"),750,-1600);
        auto* Stop=B.Call(UCharacterMovementComponent::StaticClass(),TEXT("DisableMovement"),1000,-1900);Wire(Movement,TEXT("CharacterMovement"),Stop,TEXT("self"));Exec(Collision,Stop);
        auto* Delay=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("Delay"),1250,-1900);Value(Delay,TEXT("Duration"),TEXT("5.0"));Exec(Stop,Delay);
        auto* Show=B.Call(AActor::StaticClass(),TEXT("SetActorHiddenInGame"),1500,-1900);Value(Show,TEXT("bNewHidden"),TEXT("false"));Exec(Delay,Show);
        auto* EnableCollision=B.Call(AActor::StaticClass(),TEXT("SetActorEnableCollision"),1750,-1900);Value(EnableCollision,TEXT("bNewActorEnableCollision"),TEXT("true"));Exec(Show,EnableCollision);
        auto* Walk=B.Call(UCharacterMovementComponent::StaticClass(),TEXT("SetMovementMode"),2000,-1900);Wire(Movement,TEXT("CharacterMovement"),Walk,TEXT("self"));Value(Walk,TEXT("NewMovementMode"),TEXT("MOVE_Walking"));Exec(EnableCollision,Walk);
        auto* Ready=B.Set(TEXT("bSpawnWarningPending"),2250,-1900);Value(Ready,TEXT("bSpawnWarningPending"),TEXT("false"));Exec(Walk,Ready);
        for(auto* P:Old)Link(Pin(Ready,TEXT("then")),P);
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Enemy);if(!Compile(Enemy)||!Save(Enemy))return 4;

    auto* W=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_ThreatPrompt"),UUserWidget::StaticClass(),true,TEXT("/Game/UI/Threat/")));
    if(W->WidgetTree)W->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(W,TEXT("WidgetTree"),RF_Transactional);W->WidgetTree=Tree;
    auto* Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Root"));Tree->RootWidget=Root;
    auto* Label=Text(Tree,TEXT("ThreatLabel"),TEXT("HIDE"),44,FLinearColor(.96,.96,.92,1));Label->bIsVariable=true;Label->SetJustification(ETextJustify::Center);
    auto Font=Label->GetFont();Font.TypefaceFontName=TEXT("Bold");Font.OutlineSettings.OutlineSize=3;Font.OutlineSettings.OutlineColor=FLinearColor(0,0,0,.9);Label->SetFont(Font);
    Label->SetShadowOffset(FVector2D(2,2));Label->SetShadowColorAndOpacity(FLinearColor(0,0,0,.8));
    auto* Slot=Place(Root,Label,-200,-35,400,70);Slot->SetAnchors(FAnchors(.5,.19));
    if(!Compile(W))return 5;
    auto* WD=W->GeneratedClass->GetDefaultObject<UUserWidget>();WD->SetIsFocusable(false);WD->SetVisibility(ESlateVisibility::HitTestInvisible);WD->SetRenderOpacity(0);
    if(!Save(W))return 6;
    return BuildWarningManager(Enemy,Player,W,Sound);
}

static int32 BuildWarningManager(UBlueprint* Enemy,UBlueprint* Player,UWidgetBlueprint* W,USoundBase* Sound)
{
    auto* Range=LoadObject<USoundAttenuation>(nullptr,TEXT("/Game/SFX/EnemyFootsteps/SA_EnemyFootsteps.SA_EnemyFootsteps"));
    if(!Range)return 1;
    auto* BP=Blueprint(TEXT("BP_ThreatWarningManager"),AActor::StaticClass(),false,TEXT("/Game/Gameplay/Threat/"));
    Var(BP,TEXT("ThreatWidget"),UEdGraphSchema_K2::PC_Object,TEXT(""),W->GeneratedClass);
    for(auto Name:{TEXT("PendingCount"),TEXT("RunCount"),TEXT("DesiredMode")})Var(BP,Name,UEdGraphSchema_K2::PC_Int,TEXT("0"));
    Var(BP,TEXT("FrameDelta"),UEdGraphSchema_K2::PC_Real,TEXT("0"));
    auto* AudioNode=BP->SimpleConstructionScript->FindSCSNode(TEXT("WarningAudio"));
    if(!AudioNode){AudioNode=BP->SimpleConstructionScript->CreateNode(UAudioComponent::StaticClass(),TEXT("WarningAudio"));BP->SimpleConstructionScript->AddNode(AudioNode);}
    auto* Audio=CastChecked<UAudioComponent>(AudioNode->ComponentTemplate);Audio->SetSound(Sound);Audio->bAutoActivate=false;Audio->bAutoDestroy=false;Audio->bIsUISound=false;
    // Match the live foot contacts' range. The final warning should be a little softer than the first real step.
    Audio->bAllowSpatialization=true;Audio->AttenuationSettings=Range;Audio->SetVolumeMultiplier(.27f);
    auto* Refresh=Function(BP,TEXT("RefreshThreats"));auto* Present=Function(BP,TEXT("PresentThreat"));auto* Visual=Function(BP,TEXT("UpdateThreatVisual"));auto* Clear=Function(BP,TEXT("ClearThreat"));auto* EventsGraph=Events(BP);
    if(!Compile(BP))return 7;
    {
        FGraph B{BP,Refresh};auto* Mode=B.Set(TEXT("DesiredMode"),200,0);Value(Mode,TEXT("DesiredMode"),TEXT("0"));Exec(B.Entry(),Mode);
        auto* Pending=B.Set(TEXT("PendingCount"),400,0);Value(Pending,TEXT("PendingCount"),TEXT("0"));Exec(Mode,Pending);
        auto* Run=B.Set(TEXT("RunCount"),600,0);Value(Run,TEXT("RunCount"),TEXT("0"));Exec(Pending,Run);
        auto* All=AllActors(B,Enemy->GeneratedClass,800,0);Exec(Run,All);auto* Loop=Each(B,1050,0);Wire(All,TEXT("then"),Loop,TEXT("Exec"));Wire(All,TEXT("OutActors"),Loop,TEXT("Array"));
        auto* E=PureCast(B,Enemy->GeneratedClass,Pin(Loop,TEXT("Array Element")),1050,400);
        auto* PendingValue=Prop(B,Enemy->GeneratedClass,TEXT("bSpawnWarningPending"),E->GetCastResultPin(),1250,400);
        auto* PendingGate=B.Branch(1500,0);Wire(Loop,TEXT("LoopBody"),PendingGate,TEXT("execute"));Link(PendingValue,Pin(PendingGate,TEXT("Condition")));
        auto Increment=[&](const TCHAR* Name,int X,int Y){auto* Get=B.Get(Name,X,Y+150);auto* Add=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Add_IntInt"),X+200,Y+150);Wire(Get,Name,Add,TEXT("A"));Value(Add,TEXT("B"),TEXT("1"));auto* Set=B.Set(Name,X+400,Y);Wire(Add,TEXT("ReturnValue"),Set,Name);return Set;};
        auto* Origin=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),1440,-620);
        Link(E->GetCastResultPin(),Pin(Origin,TEXT("self")));
        auto* Feet=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_VectorVector"),1700,-560);
        Wire(Origin,TEXT("ReturnValue"),Feet,TEXT("A"));Value(Feet,TEXT("B"),TEXT("0,0,85"));
        auto* Source=B.Get(TEXT("WarningAudio"),1700,-240);
        auto* Locate=B.Call(USceneComponent::StaticClass(),TEXT("K2_SetWorldLocation"),1960,-460);
        Exec(PendingGate,Locate);Wire(Source,TEXT("WarningAudio"),Locate,TEXT("self"));Wire(Feet,TEXT("ReturnValue"),Locate,TEXT("NewLocation"));
        auto* AddPending=Increment(TEXT("PendingCount"),1700,0);Exec(Locate,AddPending);
        auto* State=Prop(B,Enemy->GeneratedClass,TEXT("EnemyState"),E->GetCastResultPin(),1500,650);
        auto* Chasing=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ByteByte"),1750,650);Link(State,Pin(Chasing,TEXT("A")));Value(Chasing,TEXT("B"),TEXT("2"));
        auto* Latch=Prop(B,Enemy->GeneratedClass,TEXT("bThreatRunLatched"),E->GetCastResultPin(),1750,850);
        auto* Or=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),2000,650);Wire(Chasing,TEXT("ReturnValue"),Or,TEXT("A"));Link(Latch,Pin(Or,TEXT("B")));
        auto* RunGate=B.Branch(2400,0);Exec(AddPending,RunGate);Wire(PendingGate,TEXT("else"),RunGate,TEXT("execute"));Wire(Or,TEXT("ReturnValue"),RunGate,TEXT("Condition"));
        auto* SetLatch=B.Set(TEXT("bThreatRunLatched"),2650,0,Enemy->GeneratedClass);Exec(RunGate,SetLatch);Link(E->GetCastResultPin(),Pin(SetLatch,TEXT("self")));Value(SetLatch,TEXT("bThreatRunLatched"),TEXT("true"));
        auto* AddRun=Increment(TEXT("RunCount"),2900,0);Exec(SetLatch,AddRun);
        auto* RunValue=B.Get(TEXT("RunCount"),1300,1200);auto* HasRun=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_IntInt"),1500,1200);Wire(RunValue,TEXT("RunCount"),HasRun,TEXT("A"));Value(HasRun,TEXT("B"),TEXT("0"));
        auto* Select=B.Branch(1800,1100);Wire(Loop,TEXT("Completed"),Select,TEXT("execute"));Wire(HasRun,TEXT("ReturnValue"),Select,TEXT("Condition"));
        auto* ShowRun=B.Set(TEXT("DesiredMode"),2050,1100);Value(ShowRun,TEXT("DesiredMode"),TEXT("2"));Exec(Select,ShowRun);
        auto* PendingCount=B.Get(TEXT("PendingCount"),1500,1600);auto* HasPending=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_IntInt"),1750,1600);Wire(PendingCount,TEXT("PendingCount"),HasPending,TEXT("A"));Value(HasPending,TEXT("B"),TEXT("0"));
        auto* HideGate=B.Branch(2050,1400);Wire(Select,TEXT("else"),HideGate,TEXT("execute"));Wire(HasPending,TEXT("ReturnValue"),HideGate,TEXT("Condition"));
        auto* ShowHide=B.Set(TEXT("DesiredMode"),2300,1400);Value(ShowHide,TEXT("DesiredMode"),TEXT("1"));Exec(HideGate,ShowHide);
    }
    {
        FGraph B{BP,Visual};auto* Widget=B.Get(TEXT("ThreatWidget"),0,400);auto* Mode=B.Get(TEXT("DesiredMode"),0,600);
        auto* Positive=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_IntInt"),250,400);Wire(Mode,TEXT("DesiredMode"),Positive,TEXT("A"));Value(Positive,TEXT("B"),TEXT("0"));auto* Gate=B.Branch(250,0);Exec(B.Entry(),Gate);Wire(Positive,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        auto* Show=B.Call(UWidget::StaticClass(),TEXT("SetRenderOpacity"),500,0);Exec(Gate,Show);Wire(Widget,TEXT("ThreatWidget"),Show,TEXT("self"));Value(Show,TEXT("InOpacity"),TEXT("1"));
        auto* IsRun=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_IntInt"),500,300);Wire(Mode,TEXT("DesiredMode"),IsRun,TEXT("A"));Value(IsRun,TEXT("B"),TEXT("2"));auto* Select=B.Branch(750,0);Exec(Show,Select);Wire(IsRun,TEXT("ReturnValue"),Select,TEXT("Condition"));
        auto* LabelValue=B.Get(TEXT("ThreatLabel"),750,350,W->GeneratedClass);Wire(Widget,TEXT("ThreatWidget"),LabelValue,TEXT("self"));
        for(int i=0;i<2;++i){auto* Set=B.Call(UTextBlock::StaticClass(),TEXT("SetText"),1000,i*200);Wire(Select,i?TEXT("else"):TEXT("then"),Set,TEXT("execute"));Wire(LabelValue,TEXT("ThreatLabel"),Set,TEXT("self"));Pin(Set,TEXT("InText"))->DefaultTextValue=FText::FromString(i?TEXT("HIDE"):TEXT("RUN"));}
        auto* Opacity=B.Call(UWidget::StaticClass(),TEXT("GetRenderOpacity"),500,850);Wire(Widget,TEXT("ThreatWidget"),Opacity,TEXT("self"));auto* Delta=B.Get(TEXT("FrameDelta"),500,1050);
        auto* Fade=B.Call(UKismetMathLibrary::StaticClass(),TEXT("FInterpTo_Constant"),750,850);Wire(Opacity,TEXT("ReturnValue"),Fade,TEXT("Current"));Value(Fade,TEXT("Target"),TEXT("0"));Wire(Delta,TEXT("FrameDelta"),Fade,TEXT("DeltaTime"));Value(Fade,TEXT("InterpSpeed"),TEXT("1.25"));
        auto* SetAlpha=B.Call(UWidget::StaticClass(),TEXT("SetRenderOpacity"),1000,650);Wire(Gate,TEXT("else"),SetAlpha,TEXT("execute"));Wire(Widget,TEXT("ThreatWidget"),SetAlpha,TEXT("self"));Wire(Fade,TEXT("ReturnValue"),SetAlpha,TEXT("InOpacity"));
    }
    {
        FGraph C{BP,Clear};auto* WRef=C.Get(TEXT("ThreatWidget"),0,300);auto* Hide=C.Call(UWidget::StaticClass(),TEXT("SetRenderOpacity"),250,0);Exec(C.Entry(),Hide);Wire(WRef,TEXT("ThreatWidget"),Hide,TEXT("self"));Value(Hide,TEXT("InOpacity"),TEXT("0"));auto* A=C.Get(TEXT("WarningAudio"),250,300);auto* Stop=C.Call(UAudioComponent::StaticClass(),TEXT("Stop"),500,0);Exec(Hide,Stop);Wire(A,TEXT("WarningAudio"),Stop,TEXT("self"));
        FGraph B{BP,Present};auto* PlayerRef=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),0,300);auto* Cast=PureCast(B,Player->GeneratedClass,Pin(PlayerRef,TEXT("ReturnValue")),250,300);
        auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),500,300);Link(Cast->GetCastResultPin(),Pin(Valid,TEXT("Object")));auto* ValidGate=B.Branch(500,0);Exec(B.Entry(),ValidGate);Wire(Valid,TEXT("ReturnValue"),ValidGate,TEXT("Condition"));
        auto* HP=Prop(B,Player->GeneratedClass,TEXT("Current HP"),Cast->GetCastResultPin(),500,600);auto* Alive=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),750,600);Link(HP,Pin(Alive,TEXT("A")));Value(Alive,TEXT("B"),TEXT("0"));auto* Life=B.Branch(750,0);Exec(ValidGate,Life);Wire(Alive,TEXT("ReturnValue"),Life,TEXT("Condition"));
        auto* ClearCall=B.SelfCall(TEXT("ClearThreat"),1000,-300);Wire(ValidGate,TEXT("else"),ClearCall,TEXT("execute"));Wire(Life,TEXT("else"),ClearCall,TEXT("execute"));
        auto* AudioRef=B.Get(TEXT("WarningAudio"),750,900);auto* Playing=B.Call(UAudioComponent::StaticClass(),TEXT("IsPlaying"),1000,900);Wire(AudioRef,TEXT("WarningAudio"),Playing,TEXT("self"));
        auto* Pending=B.Get(TEXT("PendingCount"),750,1150);auto* Wanted=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_IntInt"),1000,1150);Wire(Pending,TEXT("PendingCount"),Wanted,TEXT("A"));Value(Wanted,TEXT("B"),TEXT("0"));auto* WantGate=B.Branch(1250,0);Exec(Life,WantGate);Wire(Wanted,TEXT("ReturnValue"),WantGate,TEXT("Condition"));
        auto* Draw=B.SelfCall(TEXT("UpdateThreatVisual"),2250,0);
        for(int i=0;i<2;++i){auto* PG=B.Branch(1500,i*400);Wire(WantGate,i?TEXT("else"):TEXT("then"),PG,TEXT("execute"));Wire(Playing,TEXT("ReturnValue"),PG,TEXT("Condition"));auto* Action=B.Call(UAudioComponent::StaticClass(),i?TEXT("Stop"):TEXT("Play"),1750,i*400);Wire(PG,i?TEXT("then"):TEXT("else"),Action,TEXT("execute"));Wire(AudioRef,TEXT("WarningAudio"),Action,TEXT("self"));Exec(Action,Draw);Wire(PG,i?TEXT("else"):TEXT("then"),Draw,TEXT("execute"));}
    }
    {
        FGraph B{BP,EventsGraph};auto* BeginPlay=B.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,0);auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),0,250);
        auto* Create=B.Add<UK2Node_CreateWidget>(250,0);Create->AllocateDefaultPins();Schema()->TrySetDefaultObject(*Create->GetClassPin(),W->GeneratedClass);Create->PinDefaultValueChanged(Create->GetClassPin());Exec(BeginPlay,Create);Link(Pin(PC,TEXT("ReturnValue")),Create->GetOwningPlayerPin());
        auto* Store=B.Set(TEXT("ThreatWidget"),500,0);Exec(Create,Store);Link(Create->GetResultPin(),Pin(Store,TEXT("ThreatWidget")));auto* Add=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),750,0);Exec(Store,Add);Link(Create->GetResultPin(),Pin(Add,TEXT("self")));Value(Add,TEXT("ZOrder"),TEXT("50"));
        auto* Tick=B.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,600);auto* Delta=B.Set(TEXT("FrameDelta"),250,600);Exec(Tick,Delta);Wire(Tick,TEXT("DeltaSeconds"),Delta,TEXT("FrameDelta"));auto* Update=B.SelfCall(TEXT("RefreshThreats"),500,600);Exec(Delta,Update);auto* Draw=B.SelfCall(TEXT("PresentThreat"),750,600);Exec(Update,Draw);
    }
    if(!Compile(BP))return 8;auto* Default=BP->GeneratedClass->GetDefaultObject<AActor>();Default->PrimaryActorTick.bCanEverTick=true;Default->PrimaryActorTick.bTickEvenWhenPaused=true;
    if(!Save(BP))return 9;UE_LOG(LogTemp,Display,TEXT("THREAT_WARNING built: 5s hidden/noncolliding spawn lead-in, clear footsteps, HIDE, latched RUN until actor destruction, 0.8s fade."));return bFailed?10:0;
}
