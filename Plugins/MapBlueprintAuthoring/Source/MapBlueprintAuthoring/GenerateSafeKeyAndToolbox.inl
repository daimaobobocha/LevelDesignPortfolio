// Editor authoring: existing keys gain an optional safe prerequisite; no native runtime dependency.
static UMaterial* ToolboxMaterial(const TCHAR* Name,FLinearColor Color,float Metallic)
{
    const FString Path=FString(TEXT("/Game/Props/Toolbox/"))+Name;
    if(auto* M=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn))return M;
    auto* M=NewObject<UMaterial>(CreatePackage(*Path),Name,RF_Public|RF_Standalone);
    auto* C=NewObject<UMaterialExpressionConstant3Vector>(M);C->Constant=Color;M->GetExpressionCollection().AddExpression(C);M->GetEditorOnlyData()->BaseColor.Expression=C;
    auto* Metal=NewObject<UMaterialExpressionConstant>(M);Metal->R=Metallic;M->GetExpressionCollection().AddExpression(Metal);M->GetEditorOnlyData()->Metallic.Expression=Metal;
    auto* Rough=NewObject<UMaterialExpressionConstant>(M);Rough->R=.5f;M->GetExpressionCollection().AddExpression(Rough);M->GetEditorOnlyData()->Roughness.Expression=Rough;
    M->PostEditChange();FAssetRegistryModule::AssetCreated(M);bFailed|=!Save(M);return M;
}
static UBlueprint* CreateToolbox()
{
    if(auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/Toolbox/BP_Toolbox.BP_Toolbox"),nullptr,LOAD_NoWarn))return BP;
    auto* BP=Blueprint(TEXT("BP_Toolbox"),AActor::StaticClass(),false,TEXT("/Game/Props/Toolbox/"));
    auto* Root=BP->SimpleConstructionScript->GetDefaultSceneRootNode();
    auto* Red=ToolboxMaterial(TEXT("M_ToolboxRed"),FLinearColor(.28,.025,.015),.45f);
    auto* Dark=ToolboxMaterial(TEXT("M_ToolboxRubber"),FLinearColor(.015,.02,.023),0);
    auto* Metal=ToolboxMaterial(TEXT("M_ToolboxSteel"),FLinearColor(.42,.45,.46),.8f);
    auto Cube=[&](const TCHAR* Name,FVector Pos,FVector Size,UMaterial* Mat,bool Block=false)
    {
        auto* N=SafeCube(BP,Root,Name,Pos,Size,Mat,Block);return CastChecked<UStaticMeshComponent>(N->ComponentTemplate);
    };
    Cube(TEXT("ToolChestBody"),FVector(0,0,12),FVector(29,52,21),Red,true);
    Cube(TEXT("LidSeam"),FVector(0,0,22.8),FVector(30,53,1.4),Dark);
    Cube(TEXT("ToolChestLid"),FVector(0,0,26),FVector(31,54,5),Red,true);
    Cube(TEXT("LidRaisedTop"),FVector(0,0,29),FVector(22,43,2),Red);
    for(int I=0;I<2;++I)
    {
        float Y=I?17:-17;
        Cube(*FString::Printf(TEXT("LatchPlate%d"),I),FVector(15.1,Y,20),FVector(.8,5.5,10),Metal);
        Cube(*FString::Printf(TEXT("LatchLoop%d"),I),FVector(16.5,Y,21),FVector(2,3.2,6),Dark);
        Cube(*FString::Printf(TEXT("LatchLever%d"),I),FVector(17.8,Y,19),FVector(.7,3,5.5),Metal);
        Cube(*FString::Printf(TEXT("RearHinge%d"),I),FVector(-15.6,Y,23),FVector(2,7,3),Metal);
        Cube(*FString::Printf(TEXT("HandleMount%d"),I),FVector(0,I?11:-11,30.5),FVector(6,5,2),Metal);
        Cube(*FString::Printf(TEXT("HandleUpright%d"),I),FVector(0,I?11:-11,34),FVector(3,3,7),Dark);
        for(int S=0;S<2;++S)
        {
            Cube(*FString::Printf(TEXT("RubberFoot%d%d"),I,S),FVector(S?11:-11,Y,1),FVector(6,7,2),Dark);
            Cube(*FString::Printf(TEXT("CornerGuard%d%d"),I,S),FVector(S?14.8:-14.8,I?25:-25,10),FVector(1.5,3,16),Dark);
        }
    }
    Cube(TEXT("CarryHandle"),FVector(0,0,37),FVector(3.5,25,4),Dark);
    Cube(TEXT("FrontBadge"),FVector(14.8,0,13),FVector(.4,18,6),Dark);
    SafeTextComponent(BP,Root,TEXT("ToolboxLabel"),TEXT("TOOLS"),FVector(15.1,0,13),3.7);
    for(auto* N:BP->SimpleConstructionScript->GetAllNodes())if(auto* C=Cast<USceneComponent>(N->ComponentTemplate))C->SetMobility(EComponentMobility::Static);
    if(!Compile(BP))return nullptr;BP->GeneratedClass->GetDefaultObject<AActor>()->PrimaryActorTick.bCanEverTick=false;
    return Save(BP)?BP:nullptr;
}
static int32 GenerateSafeKeyAndToolbox()
{
    bFailed=false;
    if(!CreateToolbox())return 1;
    auto* Key=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Key.BP_Key"));
    auto* Safe=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/CodeSafe/BP_CodeSafe.BP_CodeSafe"));if(!Key||!Safe)return 2;
    for(UEdGraph* G:Key->FunctionGraphs)if(G->GetFName()==TEXT("RefreshSafePickupPermission"))
    {
        FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Key,TEXT("RequiredSafe"),false);
        FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Key,TEXT("bRequiresSafeUnlock"),false);
        return Compile(Key)&&Save(Key)?0:3;
    }
    UEdGraph* Refresh=nullptr;for(UEdGraph* G:Key->FunctionGraphs)if(G->GetFName()==TEXT("RefreshKeyPrompt"))Refresh=G;
    if(!Refresh)return 4;
    UK2Node_VariableSet* SetFocused=nullptr;
    for(UEdGraphNode* N:Refresh->Nodes)if(auto* Set=Cast<UK2Node_VariableSet>(N))if(Set->VariableReference.GetMemberName()==TEXT("KeyPromptFocused"))SetFocused=Set;
    if(!SetFocused||Pin(SetFocused,TEXT("KeyPromptFocused"))->LinkedTo.Num()!=1)return 5;
    Var(Key,TEXT("bRequiresSafeUnlock"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(Key,TEXT("RequiredSafe"),UEdGraphSchema_K2::PC_Object,TEXT(""),Safe->GeneratedClass);
    Var(Key,TEXT("bSafePickupAllowed"),UEdGraphSchema_K2::PC_Boolean,TEXT("true"));
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Key,TEXT("RequiredSafe"),false);
    FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Key,TEXT("bRequiresSafeUnlock"),false);
    auto* Permission=Function(Key,TEXT("RefreshSafePickupPermission"));if(!Compile(Key))return 6;
    {
        FGraph B{Key,Permission};auto* Reset=B.Set(TEXT("bSafePickupAllowed"),200,0);Exec(B.Entry(),Reset);Value(Reset,TEXT("bSafePickupAllowed"),TEXT("false"));
        auto* Required=B.Get(TEXT("bRequiresSafeUnlock"),200,300);auto* Gate=B.Branch(450,0);Exec(Reset,Gate);Wire(Required,TEXT("bRequiresSafeUnlock"),Gate,TEXT("Condition"));
        auto* Allow=B.Set(TEXT("bSafePickupAllowed"),700,400);Wire(Gate,TEXT("else"),Allow,TEXT("execute"));Value(Allow,TEXT("bSafePickupAllowed"),TEXT("true"));
        auto* Ref=B.Get(TEXT("RequiredSafe"),450,700);auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),700,700);Wire(Ref,TEXT("RequiredSafe"),Valid,TEXT("Object"));
        auto* ValidGate=B.Branch(950,0);Wire(Gate,TEXT("then"),ValidGate,TEXT("execute"));Wire(Valid,TEXT("ReturnValue"),ValidGate,TEXT("Condition"));
        auto* Unlocked=B.Get(TEXT("bUnlocked"),950,400,Safe->GeneratedClass);Wire(Ref,TEXT("RequiredSafe"),Unlocked,TEXT("self"));
        auto* Result=B.Set(TEXT("bSafePickupAllowed"),1200,0);Wire(ValidGate,TEXT("then"),Result,TEXT("execute"));Wire(Unlocked,TEXT("bUnlocked"),Result,TEXT("bSafePickupAllowed"));
    }
    {
        FGraph B{Key,Refresh};auto* Entry=B.Entry();auto Links=Pin(Entry,TEXT("then"))->LinkedTo;Pin(Entry,TEXT("then"))->BreakAllPinLinks();
        auto* Call=B.SelfCall(TEXT("RefreshSafePickupPermission"),300,-250);Exec(Entry,Call);for(auto* P:Links)Link(Pin(Call,TEXT("then")),P);
        auto* Original=Pin(SetFocused,TEXT("KeyPromptFocused"))->LinkedTo[0];Pin(SetFocused,TEXT("KeyPromptFocused"))->BreakAllPinLinks();
        auto* Allowed=B.Get(TEXT("bSafePickupAllowed"),1900,1050);auto* Both=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),2150,900);Link(Original,Pin(Both,TEXT("A")));Wire(Allowed,TEXT("bSafePickupAllowed"),Both,TEXT("B"));Wire(Both,TEXT("ReturnValue"),SetFocused,TEXT("KeyPromptFocused"));
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Key);
    return Compile(Key)&&Save(Key)&&!bFailed?0:7;
}
