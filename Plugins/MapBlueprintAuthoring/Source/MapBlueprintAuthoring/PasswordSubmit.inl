// The existing submit handlers clear failed attempts immediately. Snapshot the
// text on the Enter path only, and discard that snapshot on the first edit.
static bool BindEnterFeedback(UWidgetBlueprint* W,bool Study)
{
    const TCHAR* Attempt=TEXT("EnterAttempt");
    if(FBlueprintEditorUtils::FindNewVariableIndex(W,Attempt)!=INDEX_NONE)return true;
    Var(W,Attempt,UEdGraphSchema_K2::PC_String,TEXT(""));
    if(!Compile(W))return false;
    const FName Submit=Study?TEXT("VerifyMove"):TEXT("SubmitCode");
    const TCHAR* Input=Study?TEXT("MoveInput"):TEXT("EnteredCode");
    int Captures=0,Edits=0;
    TArray<UEdGraph*> Graphs;
    W->GetAllGraphs(Graphs);
    for(UEdGraph* G:Graphs)
    {
        FGraph B{W,G};
        const FName Name=G->GetFName();
        if(Name==(Study?TEXT("TypeMove"):TEXT("AppendDigit")) ||
           Name==(Study?TEXT("EraseCharacter"):TEXT("BackspaceCode")))
        {
            auto* Entry=B.Entry();
            auto* Start=Pin(Entry,TEXT("then"));
            if(Start->LinkedTo.Num()!=1)return false;
            auto* Next=Start->LinkedTo[0];
            Start->BreakAllPinLinks();
            auto* Clear=B.Set(Attempt,Entry->NodePosX,Entry->NodePosY);
            Entry->NodePosX-=300;
            Exec(Entry,Clear);
            Link(Pin(Clear,TEXT("then")),Next);
            ++Edits;
        }
        if(Name!=TEXT("OnKeyDown") && !W->UbergraphPages.Contains(G))continue;
        const auto Nodes=G->Nodes;
        for(UEdGraphNode* N:Nodes)
        {
            auto* Call=Cast<UK2Node_CallFunction>(N);
            if(!Call)continue;
            const FName Action=Call->FunctionReference.GetMemberName();
            if(Action!=Submit && (Study || Action!=TEXT("ClearCode")))continue;
            auto* In=Pin(Call,TEXT("execute"));
            if(In->LinkedTo.Num()!=1)return false;
            auto* Prev=In->LinkedTo[0];
            In->BreakAllPinLinks();
            auto* Set=B.Set(Attempt,Call->NodePosX,Call->NodePosY);
            Call->NodePosX+=330;
            Link(Prev,Pin(Set,TEXT("execute")));
            Exec(Set,Call);
            if(Action==Submit && Name==TEXT("OnKeyDown"))
            {
                Wire(B.Get(Input,Set->NodePosX-100,Set->NodePosY+110),Input,Set,Attempt);
                ++Captures;
            }
        }
    }
    return Captures==1 && Edits==2 && Compile(W);
}
