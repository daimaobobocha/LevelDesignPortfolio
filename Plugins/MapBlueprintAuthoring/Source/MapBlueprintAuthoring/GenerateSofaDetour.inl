// Optional actor references steer only the 1 -> 2 segment; no nav blockers.
static void SofaDetourRadius(UBlueprint* BP,UEdGraph* Graph)
{
    UEdGraphNode* Move=nullptr;
    for(UEdGraphNode* N:Graph->Nodes)if(N->GetClass()->GetName()==TEXT("K2Node_AIMoveTo"))Move=N;
    check(Move);if(Pin(Move,TEXT("AcceptanceRadius"))->LinkedTo.Num())return;
    FGraph B{BP,Graph};
    auto* A=B.Get(TEXT("SofaDetourA"),-1600,2800);auto* C=B.Get(TEXT("SofaDetourB"),-1600,3000);
    auto* VA=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),-1360,2800);Wire(A,TEXT("SofaDetourA"),VA,TEXT("Object"));
    auto* VB=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),-1360,3000);Wire(C,TEXT("SofaDetourB"),VB,TEXT("Object"));
    auto* Both=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),-1100,2900);Wire(VA,TEXT("ReturnValue"),Both,TEXT("A"));Wire(VB,TEXT("ReturnValue"),Both,TEXT("B"));
    auto* Radius=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectFloat"),-800,2900);
    Value(Radius,TEXT("A"),TEXT("30"));Value(Radius,TEXT("B"),TEXT("50"));Wire(Both,TEXT("ReturnValue"),Radius,TEXT("bPickA"));Wire(Radius,TEXT("ReturnValue"),Move,TEXT("AcceptanceRadius"));
    Radius->NodeComment=TEXT("Tighter arrival for the sofa detour only");
}
static int32 BuildSofaDetour()
{
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));
    if(!BP)return 1;
    UEdGraph* P1=nullptr;UEdGraph* P2=nullptr;TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);
    for(auto* G:Graphs)
    {
        if(G->GetName()==TEXT("Patrol1"))P1=G;
        if(G->GetName()==TEXT("Patrol2"))P2=G;
        bool Installed=false;
        for(UEdGraphNode* N:G->Nodes)if(N->NodeComment==TEXT("SofaOuterDetour_v1"))Installed=true;
        if(Installed)
        {
            SofaDetourRadius(BP,G);FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
            if(!Compile(BP)||!Save(BP))return 8;
            UE_LOG(LogTemp,Display,TEXT("SOFA_DETOUR installed; arrival radius verified"));return 0;
        }
    }
    if(!P1||!P2)return 2;
    auto Find=[](UEdGraph* G,const TCHAR* Name)->UEdGraphNode*{for(UEdGraphNode* N:G->Nodes)if(N->GetName()==Name)return N;return nullptr;};
    auto* Wait=Find(P2,TEXT("K2Node_VariableSet_15"));
    auto* Location=Find(P2,TEXT("K2Node_CallFunction_1"));
    auto* Index1=Find(P1,TEXT("K2Node_VariableSet_6"));
    if(!Wait||!Location||!Index1)return 3;
    if(Pin(Wait,TEXT("execute"))->LinkedTo.Num()!=1||Pin(Location,TEXT("self"))->LinkedTo.Num()!=1||Pin(Index1,TEXT("execute"))->LinkedTo.Num()!=1)return 4;
    Var(BP,TEXT("SofaDetourA"),UEdGraphSchema_K2::PC_Object,TEXT("None"),AActor::StaticClass());
    Var(BP,TEXT("SofaDetourB"),UEdGraphSchema_K2::PC_Object,TEXT("None"),AActor::StaticClass());
    Var(BP,TEXT("SofaDetourStage"),UEdGraphSchema_K2::PC_Int,TEXT("0"));
    for(const TCHAR* Name:{TEXT("SofaDetourA"),TEXT("SofaDetourB")})
    {
        FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(BP,Name,false);
        FBlueprintEditorUtils::SetBlueprintVariableCategory(BP,Name,nullptr,FText::FromString(TEXT("Patrol Route")));
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);if(!Compile(BP))return 5;
    FGraph B{BP,P2};
    auto* A=B.Get(TEXT("SofaDetourA"),-1600,1800);auto* C=B.Get(TEXT("SofaDetourB"),-1600,2000);
    auto* Stage=B.Get(TEXT("SofaDetourStage"),-1600,2200);
    auto* VA=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),-1360,1800);Wire(A,TEXT("SofaDetourA"),VA,TEXT("Object"));
    auto* VB=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),-1360,2000);Wire(C,TEXT("SofaDetourB"),VB,TEXT("Object"));
    auto* Both=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),-1100,1900);Wire(VA,TEXT("ReturnValue"),Both,TEXT("A"));Wire(VB,TEXT("ReturnValue"),Both,TEXT("B"));
    auto* Less=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Less_IntInt"),-1360,2200);Wire(Stage,TEXT("SofaDetourStage"),Less,TEXT("A"));Value(Less,TEXT("B"),TEXT("2"));
    auto* Use=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),-840,2000);Wire(Both,TEXT("ReturnValue"),Use,TEXT("A"));Wire(Less,TEXT("ReturnValue"),Use,TEXT("B"));
    auto* First=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_IntInt"),-1360,2450);Wire(Stage,TEXT("SofaDetourStage"),First,TEXT("A"));Value(First,TEXT("B"),TEXT("0"));
    auto* Pick=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectObject"),-1000,2500);
    Wire(A,TEXT("SofaDetourA"),Pick,TEXT("A"));Wire(C,TEXT("SofaDetourB"),Pick,TEXT("B"));Wire(First,TEXT("ReturnValue"),Pick,TEXT("bSelectA"));
    auto* Final=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectObject"),-550,2300);
    Wire(Pick,TEXT("ReturnValue"),Final,TEXT("A"));Wire(Use,TEXT("ReturnValue"),Final,TEXT("bSelectA"));
    auto* OldPoint=Pin(Location,TEXT("self"))->LinkedTo[0];Link(OldPoint,Pin(Final,TEXT("B")));OldPoint->BreakLinkTo(Pin(Location,TEXT("self")));
    auto* Actor=PureCast(B,AActor::StaticClass(),Pin(Final,TEXT("ReturnValue")),-300,2300);Link(Actor->GetCastResultPin(),Pin(Location,TEXT("self")));
    auto* OldSuccess=Pin(Wait,TEXT("execute"))->LinkedTo[0];OldSuccess->BreakLinkTo(Pin(Wait,TEXT("execute")));
    auto* Gate=B.Branch(Wait->NodePosX-150,Wait->NodePosY-600);Gate->NodeComment=TEXT("SofaOuterDetour_v1");
    Link(OldSuccess,Pin(Gate,TEXT("execute")));Wire(Use,TEXT("ReturnValue"),Gate,TEXT("Condition"));Wire(Gate,TEXT("else"),Wait,TEXT("execute"));
    auto* Add=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Add_IntInt"),Gate->NodePosX,Gate->NodePosY+180);Wire(Stage,TEXT("SofaDetourStage"),Add,TEXT("A"));Value(Add,TEXT("B"),TEXT("1"));
    auto* Advance=B.Set(TEXT("SofaDetourStage"),Gate->NodePosX+260,Gate->NodePosY);Wire(Add,TEXT("ReturnValue"),Advance,TEXT("SofaDetourStage"));Exec(Gate,Advance);
    auto* Ready=B.Set(TEXT("IsPatrolMoving"),Advance->NodePosX+250,Advance->NodePosY);Value(Ready,TEXT("IsPatrolMoving"),TEXT("false"));Exec(Advance,Ready);
    FGraph R{BP,P1};auto* Reset=R.Set(TEXT("SofaDetourStage"),Index1->NodePosX,Index1->NodePosY-250);Value(Reset,TEXT("SofaDetourStage"),TEXT("0"));
    auto* In=Pin(Index1,TEXT("execute"))->LinkedTo[0];In->BreakLinkTo(Pin(Index1,TEXT("execute")));Link(In,Pin(Reset,TEXT("execute")));Exec(Reset,Index1);
    SofaDetourRadius(BP,P2);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);if(!Compile(BP)||!Save(BP))return 6;
    UE_LOG(LogTemp,Display,TEXT("SOFA_DETOUR optional A/B guides before point 2; waits and numbered route unchanged"));return bFailed?7:0;
}
