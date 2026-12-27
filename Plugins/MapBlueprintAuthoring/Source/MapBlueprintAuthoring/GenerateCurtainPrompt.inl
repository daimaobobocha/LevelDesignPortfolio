// Editor-only authoring for the existing curtain. Keep the original E action.
static int32 BuildCurtainPrompt()
{
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/Build/BP_Curtains.BP_Curtains"));
    auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText"));
    if(!BP || !BP->SimpleConstructionScript || !Material)return 1;
    USimpleConstructionScript* SCS=BP->SimpleConstructionScript;
    auto* Root=SCS->GetDefaultSceneRootNode();
    if(!Root)return 2;
    const TCHAR* Names[]={TEXT("CurtainPrompt"),TEXT("CurtainPromptBack")};
    for(int I=0;I<2;++I)
    {
        auto* Node=SCS->FindSCSNode(Names[I]);
        if(!Node)
        {
            Node=SCS->CreateNode(UTextRenderComponent::StaticClass(),Names[I]);
            Root->AddChildNode(Node);
        }
        // Parent to the root, not the extremely thin scaled mesh.
        auto* T=CastChecked<UTextRenderComponent>(Node->ComponentTemplate);
        T->SetText(FText::FromString(TEXT("press e")));
        T->SetTextMaterial(Material);
        T->SetTextRenderColor(FColor::Black);
        T->SetWorldSize(5.5f);
        T->HorizontalAlignment=EHTA_Center;
        T->VerticalAlignment=EVRTA_TextCenter;
        // Offset toward the bathroom entry so the prompt is in view along the approach.
        T->SetRelativeLocation(FVector(60,I?1.0:-1.0,10));
        T->SetRelativeRotation(FRotator(0,I?90:-90,0));
        T->SetCastShadow(false);
        T->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        T->SetVisibility(false);
        T->SetHiddenInGame(false);
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(!Compile(BP))return 3;
    UK2Node_CallFunction* Enable=nullptr;
    UK2Node_Event* End=nullptr;
    for(UEdGraph* G:BP->UbergraphPages)for(UEdGraphNode* N:G->Nodes)
    {
        if(auto* C=Cast<UK2Node_CallFunction>(N); C && C->GetFunctionName()==TEXT("EnableInput"))Enable=C;
        if(auto* E=Cast<UK2Node_Event>(N); E && E->EventReference.GetMemberName()==TEXT("ReceiveActorEndOverlap"))End=E;
    }
    if(!Enable || Pin(Enable,TEXT("execute"))->LinkedTo.Num()!=1)return 4;
    if(!End)
    {
        if(!Pin(Enable,TEXT("then"))->LinkedTo.IsEmpty())return 5;
        FGraph B{BP,Enable->GetGraph()};
        int X=Enable->NodePosX,Y=Enable->NodePosY;
        auto Show=[&](UEdGraphNode* Start,bool Visible,int Row)
        {
            for(int I=0;I<2;++I)
            {
                auto* Text=B.Get(Names[I],X+380+I*340,Row+230);
                auto* Set=B.Call(USceneComponent::StaticClass(),TEXT("SetVisibility"),X+380+I*340,Row);
                Wire(Text,Names[I],Set,TEXT("self"));
                Value(Set,TEXT("bNewVisibility"),Visible?TEXT("true"):TEXT("false"));
                Exec(Start,Set);Start=Set;
            }
        };
        Show(Enable,true,Y);
        Y+=1200;
        End=B.Event(AActor::StaticClass(),TEXT("ReceiveActorEndOverlap"),X-950,Y);
        auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),X-950,Y+260);
        auto* Same=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_ObjectObject"),X-610,Y+180);
        Wire(End,TEXT("OtherActor"),Same,TEXT("A"));Wire(Player,TEXT("ReturnValue"),Same,TEXT("B"));
        auto* Gate=B.Branch(X-320,Y);Exec(End,Gate);Wire(Same,TEXT("ReturnValue"),Gate,TEXT("Condition"));
        auto* PC=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),X-240,Y+300);
        auto* Disable=B.Call(AActor::StaticClass(),TEXT("DisableInput"),X,Y);
        Wire(PC,TEXT("ReturnValue"),Disable,TEXT("PlayerController"));Exec(Gate,Disable);
        Show(Disable,false,Y);
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    if(bFailed || !Compile(BP) || !Save(BP))return 6;
    return 0;
}
