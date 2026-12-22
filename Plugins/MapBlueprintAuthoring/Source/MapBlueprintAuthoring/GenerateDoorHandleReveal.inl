// Authoring only: runtime behavior consists entirely of standard Blueprint nodes.
static int32 BuildDoorHandleReveal()
{
    auto* Black=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial"));
    if(!Black) return 1;
    for(const TCHAR* Name:{TEXT("BP_Door"),TEXT("BP_Door2"),TEXT("BP_Door_OneSide"),TEXT("BP_Door_WithKey")})
    {
        auto* BP=LoadObject<UBlueprint>(nullptr,*FString::Printf(TEXT("/Game/Actors/%s.%s"),Name,Name));
        if(!BP || !BP->SimpleConstructionScript) return 2;
        bool Existing=false;
        for(UEdGraph* G:BP->FunctionGraphs) Existing|=G->GetFName()==TEXT("RevealHandleColors");
        if(Existing) continue;
        TArray<FName> Handles;
        for(auto* Node:BP->SimpleConstructionScript->GetAllNodes())
            if(Cast<UStaticMeshComponent>(Node->ComponentTemplate) &&
               (Node->GetVariableName()==TEXT("Cube1") || Node->GetVariableName()==TEXT("Cube2") || Node->GetVariableName()==TEXT("Cube3")))
                Handles.Add(Node->GetVariableName());
        if(Handles.IsEmpty()) return 3;
        UK2Node_InputKey* Key=nullptr;
        UK2Node_Event* Begin=nullptr;
        int32 KeyCount=0;
        for(UEdGraph* Graph:BP->UbergraphPages) for(UEdGraphNode* Node:Graph->Nodes)
        {
            if(auto* K=Cast<UK2Node_InputKey>(Node)) if(K->InputKey==EKeys::E){Key=K;++KeyCount;}
            if(auto* E=Cast<UK2Node_Event>(Node)) if(E->EventReference.GetMemberName()==TEXT("ReceiveBeginPlay")) Begin=E;
        }
        if(KeyCount!=1 || !Key || Pin(Key,TEXT("Pressed"))->LinkedTo.IsEmpty()) return 4;
        Var(BP,TEXT("bHandleColorsRevealed"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
        Var(BP,TEXT("bHandleColorsInitialized"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
        for(auto Handle:Handles)
            Var(BP,*(TEXT("OriginalHandleMaterial_")+Handle.ToString()),UEdGraphSchema_K2::PC_Object,TEXT(""),UMaterialInterface::StaticClass());
        auto* Init=Function(BP,TEXT("InitializeHandleColors"));
        auto* Reveal=Function(BP,TEXT("RevealHandleColors"));
        if(!Compile(BP)) return 5;
        for(int Mode=0;Mode<2;++Mode)
        {
            FGraph B{BP,Mode?Reveal:Init};
            const TCHAR* Flag=Mode?TEXT("bHandleColorsRevealed"):TEXT("bHandleColorsInitialized");
            auto* Gate=B.Branch(250,0);Exec(B.Entry(),Gate);
            auto* State=B.Get(Flag,0,200);Wire(State,Flag,Gate,TEXT("Condition"));
            UEdGraphPin* Tail=Pin(Gate,TEXT("else"));
            int X=500;
            for(auto Handle:Handles)
            {
                const FString H=Handle.ToString(), Saved=TEXT("OriginalHandleMaterial_")+H;
                auto* Ref=B.Get(*H,X,400);
                if(!Mode)
                {
                    auto* Get=B.Call(UMeshComponent::StaticClass(),TEXT("GetMaterial"),X,200);
                    Wire(Ref,*H,Get,TEXT("self"));Value(Get,TEXT("ElementIndex"),TEXT("0"));
                    auto* Cache=B.Set(*Saved,X,0);Link(Tail,Pin(Cache,TEXT("execute")));
                    Wire(Get,TEXT("ReturnValue"),Cache,*Saved);Tail=Pin(Cache,TEXT("then"));
                    X+=280;
                }
                auto* Set=B.Call(UMeshComponent::StaticClass(),TEXT("SetMaterial"),X,0);
                Link(Tail,Pin(Set,TEXT("execute")));Wire(Ref,*H,Set,TEXT("self"));Value(Set,TEXT("ElementIndex"),TEXT("0"));
                if(Mode)
                {
                    auto* SavedMaterial=B.Get(*Saved,X,200);Wire(SavedMaterial,*Saved,Set,TEXT("Material"));
                }
                else Pin(Set,TEXT("Material"))->DefaultObject=Black;
                Tail=Pin(Set,TEXT("then"));X+=350;
            }
            auto* Mark=B.Set(Flag,X,0);Value(Mark,Flag,TEXT("true"));Link(Tail,Pin(Mark,TEXT("execute")));
        }
        if(!Begin)
        {
            FGraph B{BP,BP->UbergraphPages[0]};Begin=B.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,5000);
        }
        auto Prepend=[&](UEdGraphNode* Event,const TCHAR* Output,const TCHAR* FunctionName,int Y)
        {
            auto* Out=Pin(Event,Output);auto Old=Out->LinkedTo;
            Out->BreakAllPinLinks();
            FGraph B{BP,Event->GetGraph()};auto* Call=B.SelfCall(FunctionName,600,Y);
            Call->NodeComment=TEXT("DoorHandleRevealV1");
            Link(Out,Pin(Call,TEXT("execute")));
            for(auto* Previous:Old) Link(Pin(Call,TEXT("then")),Previous);
        };
        Prepend(Begin,TEXT("then"),TEXT("InitializeHandleColors"),5000);
        // Before permission checks, so a denied attempt also reveals the actual color.
        Prepend(Key,TEXT("Pressed"),TEXT("RevealHandleColors"),5400);
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
        if(!Compile(BP) || !Save(BP)) return 6;
        UE_LOG(LogTemp,Display,TEXT("DOOR_HANDLES %s: %d components; black until first E interaction"),Name,Handles.Num());
    }
    return 0;
}
