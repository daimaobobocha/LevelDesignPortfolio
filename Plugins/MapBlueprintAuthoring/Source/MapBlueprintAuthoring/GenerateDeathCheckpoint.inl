// Editor-only generator. Runtime behavior is ordinary editable Blueprint nodes.
static UEdGraphPin* CheckpointReference(FGraph& B, UClass* Class, UEdGraphPin* Execution, int Y)
{
    auto* Find=B.Call(UGameplayStatics::StaticClass(),TEXT("GetActorOfClass"),300,Y);
    Schema()->TrySetDefaultObject(*Pin(Find,TEXT("ActorClass")),Class);
    Find->PinDefaultValueChanged(Pin(Find,TEXT("ActorClass")));
    Link(Execution,Pin(Find,TEXT("execute")));
    return Pin(Find,TEXT("ReturnValue"));
}

static void CheckpointHealth(FGraph& B,UEdGraphNode*& Tail,UEdGraphPin* Player,UClass* PlayerClass,bool Alive)
{
    auto* HP=B.Set(TEXT("Current HP"),600,0,PlayerClass); Exec(Tail,HP); Link(Player,Pin(HP,TEXT("self")));
    if(Alive) { auto* Max=B.Get(TEXT("Max HP"),300,250,PlayerClass); Link(Player,Pin(Max,TEXT("self"))); Wire(Max,TEXT("Max HP"),HP,TEXT("Current HP")); }
    else Value(HP,TEXT("Current HP"),TEXT("0"));
    auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),600,300);
    auto* Interface=LoadObject<UClass>(nullptr,TEXT("/Game/Variant_Shooter/Blueprints/BPI_Shooter.BPI_Shooter_C"));
    auto* UI=B.Add<UK2Node_Message>(900,0); UI->FunctionReference.SetExternalMember(TEXT("Update Health UI"),Interface); UI->AllocateDefaultPins();
    Exec(HP,UI); Wire(PC,TEXT("ReturnValue"),UI,TEXT("self")); Value(UI,TEXT("Percentage"),Alive?TEXT("1"):TEXT("0")); Tail=UI;
}

static UMaterial* CheckpointMaterial(const TCHAR* Name,FLinearColor Color)
{
    FString Path=FString(TEXT("/Game/Gameplay/Checkpoint/"))+Name;
    auto* M=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn);
    if(!M) { M=NewObject<UMaterial>(CreatePackage(*Path),Name,RF_Public|RF_Standalone); FAssetRegistryModule::AssetCreated(M); }
    M->GetExpressionCollection().Empty();
    auto* C=NewObject<UMaterialExpressionConstant3Vector>(M); C->Constant=Color; M->GetExpressionCollection().AddExpression(C);
    M->SetShadingModel(MSM_Unlit); M->GetEditorOnlyData()->EmissiveColor.Expression=C; M->PostEditChange(); Save(M); return M;
}

static void CheckpointMesh(UBlueprint* BP,const TCHAR* Name,FVector Location,FVector Scale,UMaterial* Material,bool Hazard)
{
    USimpleConstructionScript* SCS=BP->SimpleConstructionScript; auto* Node=SCS->FindSCSNode(Name);
    if(!Node) { Node=SCS->CreateNode(UStaticMeshComponent::StaticClass(),Name); SCS->GetDefaultSceneRootNode()->AddChildNode(Node); }
    auto* Mesh=CastChecked<UStaticMeshComponent>(Node->ComponentTemplate);
    Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
    Mesh->SetRelativeLocation(Location); Mesh->SetRelativeScale3D(Scale); Mesh->SetMaterial(0,Material);
    Mesh->SetCollisionEnabled(Hazard?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    Mesh->SetCollisionResponseToAllChannels(ECR_Ignore); if(Hazard) Mesh->SetCollisionResponseToChannel(ECC_Pawn,ECR_Overlap);
    Mesh->SetGenerateOverlapEvents(Hazard); Mesh->SetCanEverAffectNavigation(false);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
}

static int32 BuildDeathCheckpoint()
{
    auto* Player=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter.BP_ShooterCharacter")); if(!Player) return 1;
    auto* Manager=Blueprint(TEXT("BP_CheckpointStart"),AActor::StaticClass(),false,TEXT("/Game/Gameplay/Checkpoint/"));
    Var(Manager,TEXT("bIsDead"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(Manager,TEXT("DeathWidget"),UEdGraphSchema_K2::PC_Object,TEXT(""),UUserWidget::StaticClass());
    auto* Die=Function(Manager,TEXT("HandleDeath")); auto* Respawn=Function(Manager,TEXT("RespawnAtCheckpoint"));
    CheckpointMesh(Manager,TEXT("CheckpointMarker"),FVector(0,0,-94),FVector(1.2,1.2,.025),CheckpointMaterial(TEXT("M_CheckpointGreen"),FLinearColor(.03,.7,.22)),false);
    if(!Compile(Manager)) return 2;

    auto* Widget=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_DeathScreen"),UUserWidget::StaticClass(),true,TEXT("/Game/UI/Death/")));
    GameMenuLayout(Widget);
    auto SetText=[&](const TCHAR* Name,const TCHAR* Label) { CastChecked<UTextBlock>(Widget->WidgetTree->FindWidget(Name))->SetText(FText::FromString(Label)); };
    SetText(TEXT("Eyebrow"),TEXT("CHECKPOINT 01 / START")); SetText(TEXT("MenuTitle"),TEXT("YOU DIED"));
    SetText(TEXT("MenuSubtitle"),TEXT("Continue from the starting point.")); SetText(TEXT("PrimaryButton_Label"),TEXT("Retry from Checkpoint"));
    SetText(TEXT("MenuHint"),TEXT("Enter or R to retry"));
    CastChecked<UBorder>(Widget->WidgetTree->FindWidget(TEXT("Backdrop")))->SetBrushColor(FLinearColor(.028,.008,.012,1));
    CastChecked<UBorder>(Widget->WidgetTree->FindWidget(TEXT("Accent")))->SetBrushColor(FLinearColor(.7,.08,.12,1));
    CastChecked<UButton>(Widget->WidgetTree->FindWidget(TEXT("PrimaryButton")))->SetBackgroundColor(FLinearColor(.35,.045,.06,1));
    auto* Retry=Function(Widget,TEXT("ReturnToCheckpoint")); auto* Quit=Function(Widget,TEXT("QuitGame"));
    auto* Key=Function(Widget,TEXT("OnKeyDown"),UUserWidget::StaticClass()->FindFunctionByName(TEXT("OnKeyDown"))); auto* WG=Events(Widget);
    if(!Compile(Widget)) return 3;
    {
        FGraph B{Widget,Retry}; auto* Ref=CheckpointReference(B,Manager->GeneratedClass,Pin(B.Entry(),TEXT("then")),0);
        auto* Cast=PureCast(B,Manager->GeneratedClass,Ref,600,250);
        auto* Call=B.Call(Manager->GeneratedClass,TEXT("RespawnAtCheckpoint"),900,0); Exec(Ref->GetOwningNode(),Call); Link(Cast->GetCastResultPin(),Pin(Call,TEXT("self")));
        FGraph Q{Widget,Quit}; auto* Exit=Q.Call(UKismetSystemLibrary::StaticClass(),TEXT("QuitGame"),300,0); Exec(Q.Entry(),Exit);
        FGraph K{Widget,Key}; auto* Result=MenuKeyResult(K); auto* Get=K.Call(UKismetInputLibrary::StaticClass(),TEXT("GetKey"),0,200); Wire(K.Entry(),TEXT("InKeyEvent"),Get,TEXT("Input"));
        auto* Or=K.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),600,200);
        Link(MenuIsKey(K,Pin(Get,TEXT("ReturnValue")),TEXT("Enter"),200),Pin(Or,TEXT("A")));
        Link(MenuIsKey(K,Pin(Get,TEXT("ReturnValue")),TEXT("R"),400),Pin(Or,TEXT("B")));
        auto* Branch=K.Branch(900,0); Exec(K.Entry(),Branch); Wire(Or,TEXT("ReturnValue"),Branch,TEXT("Condition"));
        auto* CallRetry=K.SelfCall(TEXT("ReturnToCheckpoint"),1200,0); Wire(Branch,TEXT("then"),CallRetry,TEXT("execute")); Exec(CallRetry,Result); Wire(Branch,TEXT("else"),Result,TEXT("execute"));
        FGraph E{Widget,WG}; const TCHAR* Names[]={TEXT("PrimaryButton"),TEXT("QuitButton")}; const TCHAR* Calls[]={TEXT("ReturnToCheckpoint"),TEXT("QuitGame")};
        for(int i=0;i<2;++i) { auto* Event=E.Add<UK2Node_ComponentBoundEvent>(0,i*300); Event->InitializeComponentBoundEventParams(FindFProperty<FObjectProperty>(Widget->SkeletonGeneratedClass,Names[i]),FindFProperty<FMulticastDelegateProperty>(UButton::StaticClass(),TEXT("OnClicked"))); Event->AllocateDefaultPins(); auto* CallButton=E.SelfCall(Calls[i],350,i*300); Exec(Event,CallButton); }
    }
    if(!Compile(Widget)) return 4;
    Widget->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true);
    for(int Mode=0;Mode<2;++Mode)
    {
        const bool Alive=Mode==1; FGraph B{Manager,Alive?Respawn:Die};
        auto* State=B.Get(TEXT("bIsDead"),0,200); auto* Guard=B.Branch(250,0); Exec(B.Entry(),Guard); Wire(State,TEXT("bIsDead"),Guard,TEXT("Condition"));
        auto* Set=B.Set(TEXT("bIsDead"),400,0); Wire(Guard,Alive?TEXT("then"):TEXT("else"),Set,TEXT("execute")); Value(Set,TEXT("bIsDead"),Alive?TEXT("false"):TEXT("true"));
        auto* GetPlayer=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),0,400); auto* Cast=PureCast(B,Player->GeneratedClass,Pin(GetPlayer,TEXT("ReturnValue")),300,400);
        UEdGraphNode* Tail=Set; CheckpointHealth(B,Tail,Cast->GetCastResultPin(),Player->GeneratedClass,Alive);
        auto* Movement=B.Get(TEXT("CharacterMovement"),900,400,ACharacter::StaticClass()); Wire(GetPlayer,TEXT("ReturnValue"),Movement,TEXT("self"));
        auto* Stop=B.Call(UMovementComponent::StaticClass(),TEXT("StopMovementImmediately"),1200,0); Exec(Tail,Stop); Wire(Movement,TEXT("CharacterMovement"),Stop,TEXT("self")); Tail=Stop;
        auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),1200,600);
        if(Alive)
        {
            auto* Loc=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),1200,200); auto* Rot=B.Call(AActor::StaticClass(),TEXT("K2_GetActorRotation"),1200,400);
            auto* Move=B.Call(AActor::StaticClass(),TEXT("K2_SetActorLocationAndRotation"),1500,0); Exec(Tail,Move); Wire(GetPlayer,TEXT("ReturnValue"),Move,TEXT("self")); Wire(Loc,TEXT("ReturnValue"),Move,TEXT("NewLocation")); Wire(Rot,TEXT("ReturnValue"),Move,TEXT("NewRotation")); Value(Move,TEXT("bTeleport"),TEXT("true"));
            auto* Look=B.Call(AController::StaticClass(),TEXT("SetControlRotation"),1800,0); Exec(Move,Look); Wire(PC,TEXT("ReturnValue"),Look,TEXT("self")); Wire(Rot,TEXT("ReturnValue"),Look,TEXT("NewRotation"));
            auto* Walk=B.Call(UCharacterMovementComponent::StaticClass(),TEXT("SetMovementMode"),2100,0); Exec(Look,Walk); Wire(Movement,TEXT("CharacterMovement"),Walk,TEXT("self")); Value(Walk,TEXT("NewMovementMode"),TEXT("MOVE_Walking"));
            auto* Ref=B.Get(TEXT("DeathWidget"),2100,200); auto* Remove=B.Call(UWidget::StaticClass(),TEXT("RemoveFromParent"),2400,0); Exec(Walk,Remove); Wire(Ref,TEXT("DeathWidget"),Remove,TEXT("self")); Tail=Remove;
        }
        else
        {
            auto* Disable=B.Call(UCharacterMovementComponent::StaticClass(),TEXT("DisableMovement"),1500,0); Exec(Tail,Disable); Wire(Movement,TEXT("CharacterMovement"),Disable,TEXT("self"));
            auto* Create=B.Add<UK2Node_CreateWidget>(1800,0); Create->AllocateDefaultPins(); Schema()->TrySetDefaultObject(*Create->GetClassPin(),Widget->GeneratedClass); Create->PinDefaultValueChanged(Create->GetClassPin()); Exec(Disable,Create); Link(Pin(PC,TEXT("ReturnValue")),Create->GetOwningPlayerPin());
            auto* Ref=B.Set(TEXT("DeathWidget"),2100,0); Exec(Create,Ref); Link(Create->GetResultPin(),Pin(Ref,TEXT("DeathWidget")));
            auto* Add=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),2400,0); Exec(Ref,Add); Link(Create->GetResultPin(),Pin(Add,TEXT("self"))); Value(Add,TEXT("ZOrder"),TEXT("500")); Tail=Add;
        }
        auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),2700,0); Exec(Tail,Pause); Value(Pause,TEXT("bPaused"),Alive?TEXT("false"):TEXT("true"));
        auto* Input=B.Call(UWidgetBlueprintLibrary::StaticClass(),Alive?TEXT("SetInputMode_GameOnly"):TEXT("SetInputMode_UIOnlyEx"),3000,0); Exec(Pause,Input); Wire(PC,TEXT("ReturnValue"),Input,TEXT("PlayerController")); Value(Input,TEXT("bFlushInput"),TEXT("true"));
        if(!Alive) { auto* Ref=B.Get(TEXT("DeathWidget"),2700,300); Wire(Ref,TEXT("DeathWidget"),Input,TEXT("InWidgetToFocus")); }
        auto* Cursor=B.Set(TEXT("bShowMouseCursor"),3300,0,APlayerController::StaticClass()); Exec(Input,Cursor); Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self")); Value(Cursor,TEXT("bShowMouseCursor"),Alive?TEXT("false"):TEXT("true"));
    }
    if(!Compile(Manager)) return 5;
    // Splice only the death event. Keep the original death sequence as fallback in other maps.
    for(UEdGraph* G:Player->UbergraphPages)
    {
        UK2Node_CustomEvent* DeathEvent=nullptr; UEdGraphPin* Old=nullptr;
        for(UEdGraphNode* N:G->Nodes) if(auto* C=Cast<UK2Node_CustomEvent>(N)) if(C->CustomFunctionName==TEXT("Die")) DeathEvent=C;
        if(!DeathEvent) continue;
        for(UEdGraphNode* N:G->Nodes) if(N->NodeComment==TEXT("CheckpointDeathGuard")) { UE_LOG(LogTemp,Display,TEXT("Checkpoint death splice already present")); DeathEvent=nullptr; break; }
        if(!DeathEvent) break;
        auto* Out=Pin(DeathEvent,TEXT("then")); if(Out->LinkedTo.Num()) Old=Out->LinkedTo[0]; Out->BreakAllPinLinks();
        FGraph B{Player,G}; auto* Ref=CheckpointReference(B,Manager->GeneratedClass,Out,-2400); Ref->GetOwningNode()->NodeComment=TEXT("CheckpointDeathGuard");
        auto* Cast=PureCast(B,Manager->GeneratedClass,Ref,600,-2200); auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),900,-2200); Link(Cast->GetCastResultPin(),Pin(Valid,TEXT("Object")));
        auto* Guard=B.Branch(900,-2400); Exec(Ref->GetOwningNode(),Guard); Wire(Valid,TEXT("ReturnValue"),Guard,TEXT("Condition"));
        auto* Call=B.Call(Manager->GeneratedClass,TEXT("HandleDeath"),1200,-2400); Wire(Guard,TEXT("then"),Call,TEXT("execute")); Link(Cast->GetCastResultPin(),Pin(Call,TEXT("self"))); if(Old) Link(Pin(Guard,TEXT("else")),Old);
    }
    if(!Compile(Player)) return 6;
    auto* Hazard=Blueprint(TEXT("BP_DeathCylinder"),AActor::StaticClass(),false,TEXT("/Game/Gameplay/Checkpoint/"));
    CheckpointMesh(Hazard,TEXT("LethalCylinder"),FVector::ZeroVector,FVector(.75,.75,1.8),CheckpointMaterial(TEXT("M_HazardRed"),FLinearColor(.85,.025,.04)),true);
    FGraph H{Hazard,Events(Hazard)}; auto* Overlap=H.Event(AActor::StaticClass(),TEXT("ReceiveActorBeginOverlap"),0,0);
    auto* Get=H.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),0,300); auto* Equal=H.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),300,200); Wire(Get,TEXT("ReturnValue"),Equal,TEXT("A")); Wire(Overlap,TEXT("OtherActor"),Equal,TEXT("B"));
    auto* Guard=H.Branch(600,0); Exec(Overlap,Guard); Wire(Equal,TEXT("ReturnValue"),Guard,TEXT("Condition"));
    auto* Damage=H.Call(UGameplayStatics::StaticClass(),TEXT("ApplyDamage"),900,0); Wire(Guard,TEXT("then"),Damage,TEXT("execute")); Wire(Overlap,TEXT("OtherActor"),Damage,TEXT("DamagedActor")); Value(Damage,TEXT("BaseDamage"),TEXT("1000000000"));
    if(!Compile(Hazard) || !Save(Hazard) || !Save(Widget) || !Save(Manager) || !Save(Player)) return 7;
    for(const TCHAR* Map:{TEXT("/Game/LVL_LevelBuild"),TEXT("/Game/LVL_LevelBuild_Graybox")})
    {
        auto* W=UEditorLoadingAndSavingUtils::LoadMap(Map); if(!W) return 8;
        AActor* Spawn=nullptr; AActor* ExistingCheckpoint=nullptr; AActor* ExistingHazard=nullptr;
        for(AActor* A:W->PersistentLevel->Actors) if(A) { if(A->IsA(Player->GeneratedClass)) Spawn=A; if(A->IsA(Manager->GeneratedClass)) ExistingCheckpoint=A; if(A->IsA(Hazard->GeneratedClass)) ExistingHazard=A; }
        if(!Spawn) { UE_LOG(LogTemp,Error,TEXT("No placed player in %s"),Map); return 9; }
        FActorSpawnParameters P; P.OverrideLevel=W->PersistentLevel;
        if(!ExistingCheckpoint) { auto* A=W->SpawnActor<AActor>(Manager->GeneratedClass,Spawn->GetActorTransform(),P); A->SetActorLabel(TEXT("Checkpoint 01 - Game Start")); A->SetFolderPath(TEXT("Gameplay/Checkpoints")); }
        if(!ExistingHazard) { FVector Position=Spawn->GetActorLocation()+Spawn->GetActorForwardVector()*300; Position.Z-=6; auto* A=W->SpawnActor<AActor>(Hazard->GeneratedClass,Position,FRotator::ZeroRotator,P); A->SetActorLabel(TEXT("Death Cylinder - Touch to Die")); A->SetFolderPath(TEXT("Gameplay/Hazards")); }
        W->MarkPackageDirty(); if(!UEditorLoadingAndSavingUtils::SaveMap(W,Map)) return 10;
        UE_LOG(LogTemp,Display,TEXT("CHECKPOINT_SYNC %s spawn=%s"),Map,*Spawn->GetActorLocation().ToString());
    }
    return bFailed?11:0;
}
