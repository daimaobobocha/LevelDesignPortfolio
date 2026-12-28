// Expand the existing fuse event, with no per-frame searches or extra runtime module.
static bool MakeSessionCode(UBlueprint* Safe)
{
    auto* G=Safe->UbergraphPages[0].Get();
    auto* Library=LoadClass<UObject>(nullptr,TEXT("/Script/RE01.StudyBirthday"));
    if(!Library)return false;
    UK2Node_Event* Start=nullptr;
    UK2Node_VariableSet* Store=nullptr;
    for(UEdGraphNode* N:G->Nodes)
    {
        if(auto* Set=Cast<UK2Node_VariableSet>(N);Set && Set->VariableReference.GetMemberName()==TEXT("CorrectCode"))Store=Set;
        if(auto* Event=Cast<UK2Node_Event>(N);Event && Event->EventReference.GetMemberName()==TEXT("ReceiveBeginPlay"))Start=Event;
    }
    FGraph B{Safe,G};
    if(Store)
    {
        // Replace the previous random number -> string -> last four digits chain only.
        auto Source=[](UEdGraphNode* Node,const TCHAR* Name)->UK2Node_CallFunction*
        {
            auto* Input=Node ? Node->FindPin(Name) : nullptr;
            return Input && Input->LinkedTo.Num()==1 ? Cast<UK2Node_CallFunction>(Input->LinkedTo[0]->GetOwningNode()) : nullptr;
        };
        auto* Suffix=Source(Store,TEXT("CorrectCode"));
        if(Suffix && Suffix->GetFunctionName()==TEXT("BirthdayCode"))return true;
        auto* Digits=Source(Suffix,TEXT("SourceString"));
        auto* OldRandom=Source(Digits,TEXT("InInt"));
        if(!Suffix || Suffix->GetFunctionName()!=TEXT("Right") ||
           !Digits || Digits->GetFunctionName()!=TEXT("Conv_IntToString") ||
           !OldRandom || OldRandom->GetFunctionName()!=TEXT("RandomIntegerInRange"))return false;
        for(auto* Node:{Suffix,Digits,OldRandom})FBlueprintEditorUtils::RemoveNode(Safe,Node,true);
    }
    else
    {
        if(!Start)Start=B.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,-1050);
        Start->SetEnabledState(ENodeEnabledState::Enabled);
        auto* Out=Pin(Start,TEXT("then"));
        auto* Next=Out->LinkedTo.IsEmpty()?nullptr:Out->LinkedTo[0];
        if(Next)Out->BreakLinkTo(Next);
        Store=B.Set(TEXT("CorrectCode"),950,-1050);Exec(Start,Store);
        if(Next)Link(Pin(Store,TEXT("then")),Next);
    }
    auto* Random=B.Call(UKismetMathLibrary::StaticClass(),TEXT("RandomIntegerInRange"),0,-810);
    Value(Random,TEXT("Min"),TEXT("0"));Value(Random,TEXT("Max"),TEXT("364"));
    auto* Date=B.Call(Library,TEXT("BirthdayCode"),420,-810);
    Wire(Random,TEXT("ReturnValue"),Date,TEXT("DayIndex"));
    Wire(Date,TEXT("ReturnValue"),Store,TEXT("CorrectCode"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Safe);
    return Compile(Safe)&&Save(Safe);
}

static int32 BuildStudyPower()
{
    bFailed=false;
    auto* Safe=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/CodeSafe/BP_CodeSafe.BP_CodeSafe"));
    auto* Panel=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/ElectricalBox/BP_ElectricalBox.BP_ElectricalBox"));
    auto* PC=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/StudyPC/BP_StudyComputer.BP_StudyComputer"));
    if(!Safe||!PC||!Panel){UE_LOG(LogTemp,Error,TEXT("Missing safe, computer or panel"));return 1;}
    if(!MakeSessionCode(Safe) || GenerateCodeSafe()!=0)return 1;
    auto* Login=StudyLoginWidget();
    if(!Login||!Save(Login))return 2;
    if(FParse::Param(FCommandLine::Get(),TEXT("DesktopOnly")))return 0;
    USimpleConstructionScript* S=PC->SimpleConstructionScript;
    auto* Node=S->FindSCSNode(TEXT("PoweredScreen"));
    if(!Node)
    {
        Node=S->CreateNode(UWidgetComponent::StaticClass(),TEXT("PoweredScreen"));
        S->GetDefaultSceneRootNode()->AddChildNode(Node);
    }
    // The existing login widget has a transparent surround. Fit its 4:3 content
    // inside the CRT bezel, behind the inspection UI and clear of the curved glass.
    auto* Screen=CastChecked<UWidgetComponent>(Node->ComponentTemplate);
    auto* Prompt=CastChecked<UTextRenderComponent>(S->FindSCSNode(TEXT("ScreenPrompt"))->ComponentTemplate);
    Prompt->SetRelativeLocation(FVector(0,21.25,40.8));
    Prompt->SetWorldSize(3.4f);
    Screen->SetRelativeLocation(FVector(0,20.92,24.5));
    Screen->SetRelativeRotation(FRotator(0,90,0));
    Screen->SetRelativeScale3D(FVector(.053));
    Screen->SetWidgetClass(Login->GeneratedClass.Get());
    Screen->SetDrawSize(FVector2D(1280,720));
    Screen->SetBlendMode(EWidgetBlendMode::Transparent);
    Screen->SetWindowFocusable(false);
    Screen->SetCollisionProfileName(TEXT("NoCollision"));
    Screen->SetGenerateOverlapEvents(false);
    Screen->SetCastShadow(false);
    Screen->SetVisibility(false);
    Screen->SetManuallyRedraw(true);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(PC);
    if(!Compile(PC)||!Save(PC))return 3;

    UEdGraph* Restore=nullptr;
    for(UEdGraph* G:Panel->FunctionGraphs)if(G->GetFName()==TEXT("RestoreUpstairsPower"))Restore=G;
    if(!Restore)return 4;
    UK2Node_VariableSet* Power=nullptr;
    for(UEdGraphNode* N:Restore->Nodes)
        if(auto* V=Cast<UK2Node_VariableSet>(N);V && V->VariableReference.GetMemberName()==TEXT("bPowerRestored"))Power=V;
    if(!Power||Pin(Power,TEXT("self"))->LinkedTo.Num()!=1)return 5;
    if(!Pin(Power,TEXT("then"))->LinkedTo.IsEmpty())return Compile(Panel)?0:6;
    FGraph B{Panel,Restore};
    int Y=Power->NodePosY;
    auto* Monitor=B.Get(TEXT("PoweredScreen"),1540,Y+260,PC->GeneratedClass);
    Link(Pin(Power,TEXT("self"))->LinkedTo[0],Pin(Monitor,TEXT("self")));
    auto* Show=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),1880,Y);Exec(Power,Show);
    Wire(Monitor,TEXT("PoweredScreen"),Show,TEXT("self"));Value(Show,TEXT("bNewVisibility"),TEXT("true"));
    // Run on the Completed output of the PC loop, including levels with no PC.
    auto* Loop=Pin(Power,TEXT("execute"))->LinkedTo[0]->GetOwningNode();
    auto* Find=B.Call(UGameplayStatics::StaticClass(),TEXT("GetAllActorsOfClassWithTag"),1050,Y+850);
    Wire(Loop,TEXT("Completed"),Find,TEXT("execute"));
    Schema()->TrySetDefaultObject(*Pin(Find,TEXT("ActorClass")),APointLight::StaticClass());
    Value(Find,TEXT("Tag"),TEXT("UpstairsPowerFill"));
    auto* Lights=Each(B,1500,Y+850);
    Wire(Find,TEXT("then"),Lights,TEXT("Exec"));Wire(Find,TEXT("OutActors"),Lights,TEXT("Array"));
    auto* On=B.Call(AActor::StaticClass(),TEXT("SetActorHiddenInGame"),1900,Y+850);
    Wire(Lights,TEXT("LoopBody"),On,TEXT("execute"));Wire(Lights,TEXT("Array Element"),On,TEXT("self"));
    Value(On,TEXT("bNewHidden"),TEXT("false"));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Panel);
    return Compile(Panel)&&Save(Panel)?0:7;
}
