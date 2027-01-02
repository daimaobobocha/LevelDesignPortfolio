static UMaterial* FlashlightMaterial(const TCHAR* Name,FLinearColor Color,float Metallic,float Roughness,bool Unlit=false,bool Beam=false)
{
    FString Path=FString(TEXT("/Game/Gameplay/Flashlight/"))+Name;
    if(auto* Existing=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name))) return Existing;
    auto* M=NewObject<UMaterial>(CreatePackage(*Path),Name,RF_Public|RF_Standalone);
    auto* C=NewObject<UMaterialExpressionConstant3Vector>(M); C->Constant=Color; M->GetExpressionCollection().AddExpression(C);
    auto Scalar=[&](float V){auto* S=NewObject<UMaterialExpressionConstant>(M);S->R=V;M->GetExpressionCollection().AddExpression(S);return S;};
    if(Unlit){M->SetShadingModel(MSM_Unlit);M->GetEditorOnlyData()->EmissiveColor.Expression=C;}
    else {M->GetEditorOnlyData()->BaseColor.Expression=C;M->GetEditorOnlyData()->Metallic.Expression=Scalar(Metallic);M->GetEditorOnlyData()->Roughness.Expression=Scalar(Roughness);}
    if(Beam){M->BlendMode=BLEND_Additive;M->TwoSided=true;auto* V=NewObject<UMaterialExpressionVertexColor>(M);M->GetExpressionCollection().AddExpression(V);M->GetEditorOnlyData()->Opacity.Expression=V;M->GetEditorOnlyData()->Opacity.OutputIndex=4;}
    M->PostEditChange();FAssetRegistryModule::AssetCreated(M);bFailed|=!Save(M);return M;
}

static UStaticMesh* FlashlightLathe(const TCHAR* Name,const TArray<FVector2f>& Profile,const TArray<int32>& Slots,const TArray<UMaterialInterface*>& Materials,bool Beam=false)
{
    FString Path=FString(TEXT("/Game/Gameplay/Flashlight/"))+Name;
    if(auto* Existing=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+Name))) return Existing;
    auto* Mesh=NewObject<UStaticMesh>(CreatePackage(*Path),Name,RF_Public|RF_Standalone);
    FMeshDescription D;FStaticMeshAttributes A(D);A.Register();
    auto Pos=A.GetVertexPositions();auto Norm=A.GetVertexInstanceNormals();auto UV=A.GetVertexInstanceUVs();UV.SetNumChannels(1);auto Color=A.GetVertexInstanceColors();
    TArray<FPolygonGroupID> Groups;
    for(int I=0;I<Materials.Num();++I){auto G=D.CreatePolygonGroup();Groups.Add(G);FName Slot(*FString::Printf(TEXT("Surface%d"),I));Mesh->GetStaticMaterials().Add(FStaticMaterial(Materials[I],Slot));A.GetPolygonGroupMaterialSlotNames()[G]=Slot;}
    constexpr int Sides=48;
    for(int I=0;I<Profile.Num()-1;++I) for(int S=0;S<Sides;++S)
    {
        TArray<FVertexInstanceID> Corners;
        for(int K=0;K<4;++K)
        {
            int P=I+(K>=2?1:0),T=S+((K==1||K==2)?1:0);float Angle=2.f*PI*T/Sides;
            FVector2f V=Profile[P];FVector3f Point(V.X,V.Y*FMath::Cos(Angle),V.Y*FMath::Sin(Angle));
            auto Vertex=D.CreateVertex();Pos[Vertex]=Point;auto C=D.CreateVertexInstance(Vertex);
            FVector2f Delta=Profile[I+1]-Profile[I];Norm[C]=FVector3f(-Delta.Y,Delta.X*FMath::Cos(Angle),Delta.X*FMath::Sin(Angle)).GetSafeNormal();
            UV.Set(C,0,FVector2f(float(T)/Sides,float(P)/(Profile.Num()-1)));
            const float Alpha=Beam?(.07f*FMath::Square(1.f-float(P)/(Profile.Num()-1))):1.f;
            Color[C]=FVector4f(1,1,1,Alpha);Corners.Add(C);
        }
        D.CreatePolygon(Groups[Slots[I]],Corners);
    }
    UStaticMesh::FBuildMeshDescriptionsParams Params;Params.bFastBuild=true;Params.bBuildSimpleCollision=!Beam;Params.bAllowCpuAccess=true;
    Mesh->BuildFromMeshDescriptions({&D},Params);FAssetRegistryModule::AssetCreated(Mesh);bFailed|=!Save(Mesh);return Mesh;
}

static int32 GenerateFlashlightPickup()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_FlashLight.BP_FlashLight"));
    auto* KeyBP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Key.BP_Key"));
    auto* ControlClass=LoadClass<UActorComponent>(nullptr,TEXT("/Script/RE01.DarkAreaFlashlightComponent"));
    if(!BP||!KeyBP||!ControlClass||!BP->SimpleConstructionScript) return 1;
    for(UEdGraph* G:BP->FunctionGraphs) if(G->GetName()==TEXT("RefreshKeyPrompt")) return 0;
    auto* Rubber=FlashlightMaterial(TEXT("M_FlashlightGrip"),FLinearColor(.018,.023,.028),.12,.78);
    auto* Steel=FlashlightMaterial(TEXT("M_FlashlightMetal"),FLinearColor(.19,.23,.25),.82,.28);
    auto* Lens=FlashlightMaterial(TEXT("M_FlashlightLens"),FLinearColor(7,4.088f,0),0,0,true);
    auto* BeamMat=FlashlightMaterial(TEXT("M_FlashlightBeam"),FLinearColor(.1f,.0584f,0),0,0,true,true);
    TArray<FVector2f> P={{-16,0.01f},{-16,2.25f},{-15.5f,2.6f},{-13.5f,2.6f},{-13.2f,2.2f}};
    TArray<int32> Slots={1,1,1,0};
    auto Add=[&](float X,float R,int Slot){P.Add(FVector2f(X,R));Slots.Add(Slot);};
    for(int I=0;I<7;++I){float X=-12.5f+I*1.8f;Add(X,2.2f,0);Add(X+.15f,2.45f,0);Add(X+.65f,2.45f,0);Add(X+.8f,2.2f,0);}
    Add(1.1,2.2,0);Add(1.5,2.8,1);Add(3,2.8,1);Add(7,4.4,1);Add(9.5,4.4,1);Add(10,4.1,1);Add(10,3.6,1);Add(9.7,3.6,1);Add(9.7,.01,2);
    auto* Body=FlashlightLathe(TEXT("SM_Flashlight"),P,Slots,{Rubber,Steel,Lens});
    auto* Cone=FlashlightLathe(TEXT("SM_FlashlightBeam"),{{10.3f,3.3f},{45,9},{100,17},{180,27}}, {0,0,0},{BeamMat},true);
    auto* Root=BP->SimpleConstructionScript->GetDefaultSceneRootNode();
    auto* BodyNode=BP->SimpleConstructionScript->FindSCSNode(TEXT("Sphere"));
    if(!Root||!BodyNode) return 2;
    auto* Shape=CastChecked<UStaticMeshComponent>(BodyNode->ComponentTemplate);
    Shape->SetStaticMesh(Body);Shape->OverrideMaterials.Reset();Shape->SetRelativeLocation(FVector::ZeroVector);Shape->SetRelativeScale3D(FVector::OneVector);
    Shape->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Shape->SetCollisionResponseToAllChannels(ECR_Ignore);Shape->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Shape->SetGenerateOverlapEvents(false);
    auto* BeamNode=BP->SimpleConstructionScript->CreateNode(UStaticMeshComponent::StaticClass(),TEXT("PickupLightBeam"));Root->AddChildNode(BeamNode);
    auto* Beam=CastChecked<UStaticMeshComponent>(BeamNode->ComponentTemplate);Beam->SetStaticMesh(Cone);Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);Beam->SetCastShadow(false);
    auto* LightNode=BP->SimpleConstructionScript->CreateNode(USpotLightComponent::StaticClass(),TEXT("PickupSpotLight"));Root->AddChildNode(LightNode);
    auto* Light=CastChecked<USpotLightComponent>(LightNode->ComponentTemplate);Light->SetRelativeLocation(FVector(11,0,0));Light->SetMobility(EComponentMobility::Movable);
    Light->SetIntensity(10111.23f);Light->SetLightColor(FLinearColor::FromSRGBColor(FColor(255,201,0)));Light->SetAttenuationRadius(1000);Light->SetOuterConeAngle(39.576f);Light->SetInnerConeAngle(21.224f);Light->SetCastShadows(true);
    auto* ButtonNode=BP->SimpleConstructionScript->CreateNode(UStaticMeshComponent::StaticClass(),TEXT("PowerButton"));Root->AddChildNode(ButtonNode);
    auto* Button=CastChecked<UStaticMeshComponent>(ButtonNode->ComponentTemplate);Button->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));Button->SetRelativeLocation(FVector(-1,0,2.35));Button->SetRelativeScale3D(FVector(.018,.018,.006));Button->SetMaterial(0,Steel);Button->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    auto* TextNode=BP->SimpleConstructionScript->CreateNode(UTextRenderComponent::StaticClass(),TEXT("KeyPromptText"));Root->AddChildNode(TextNode);
    auto* Text=CastChecked<UTextRenderComponent>(TextNode->ComponentTemplate);Text->SetText(FText::FromString(TEXT("press E")));Text->SetRelativeLocation(FVector(0,0,13));Text->SetWorldSize(4);Text->HorizontalAlignment=EHTA_Center;Text->VerticalAlignment=EVRTA_TextCenter;Text->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));Text->SetVisibility(false);
    Var(BP,TEXT("KeyPromptFocused"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));Var(BP,TEXT("KeyCollected"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    UEdGraph* Source=nullptr;for(UEdGraph* G:KeyBP->FunctionGraphs) if(G->GetName()==TEXT("RefreshKeyPrompt")) Source=G;
    if(!Source) return 3;
    auto* Refresh=FEdGraphUtilities::CloneGraph(Source,BP);Refresh->Rename(TEXT("RefreshKeyPrompt"),BP);BP->FunctionGraphs.Add(Refresh);
    for(UEdGraphNode* N:Refresh->Nodes) if(auto* V=Cast<UK2Node_Variable>(N))
    { const FName Name=V->VariableReference.GetMemberName();V->VariableReference.SetSelfMember(Name);V->ReconstructNode(); }
    if(!Compile(BP)) return 4;
    FGraph E{BP,BP->UbergraphPages[0]};UK2Node_Event* Tick=nullptr;
    for(UEdGraphNode* N:E.Graph->Nodes) if(auto* Event=Cast<UK2Node_Event>(N)) if(Event->EventReference.GetMemberName()==TEXT("ReceiveTick")) Tick=Event;
    if(!Tick) Tick=E.Event(AActor::StaticClass(),TEXT("ReceiveTick"),0,0);
    if(Pin(Tick,TEXT("then"))->LinkedTo.Num()) return 5;
    auto* Update=E.SelfCall(TEXT("RefreshKeyPrompt"),300,0);Exec(Tick,Update);
    auto* Key=E.Add<UK2Node_InputKey>(0,600);Key->InputKey=EKeys::E;Key->bConsumeInput=true;Key->AllocateDefaultPins();
    auto* Recheck=E.SelfCall(TEXT("RefreshKeyPrompt"),300,600);Wire(Key,TEXT("Pressed"),Recheck,TEXT("execute"));
    auto* Focus=E.Get(TEXT("KeyPromptFocused"),500,900);auto* Gate=E.Branch(700,600);Exec(Recheck,Gate);Wire(Focus,TEXT("KeyPromptFocused"),Gate,TEXT("Condition"));
    auto* Player=E.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),700,1100);
    auto* Component=E.Call(AActor::StaticClass(),TEXT("GetComponentByClass"),950,1100);Wire(Player,TEXT("ReturnValue"),Component,TEXT("self"));Pin(Component,TEXT("ComponentClass"))->DefaultObject=ControlClass;
    auto* Cast=E.Add<UK2Node_DynamicCast>(1000,600);Cast->TargetType=ControlClass;Cast->AllocateDefaultPins();Wire(Gate,TEXT("then"),Cast,TEXT("execute"));Wire(Component,TEXT("ReturnValue"),Cast,TEXT("Object"));
    auto* Request=E.Call(ControlClass,TEXT("RequestFlashlightPickup"),1300,600);Exec(Cast,Request);Link(Cast->GetCastResultPin(),Pin(Request,TEXT("self")));
    auto* Self=E.Add<UK2Node_Self>(1100,1450);Self->AllocateDefaultPins();Wire(Self,TEXT("self"),Request,TEXT("Pickup"));
    auto* Accepted=E.Branch(1600,600);Exec(Request,Accepted);Wire(Request,TEXT("ReturnValue"),Accepted,TEXT("Condition"));
    auto* Once=E.Set(TEXT("KeyCollected"),1850,600);Wire(Accepted,TEXT("then"),Once,TEXT("execute"));Value(Once,TEXT("KeyCollected"),TEXT("true"));
    auto* Hide=E.SelfCall(TEXT("RefreshKeyPrompt"),2100,600);Exec(Once,Hide);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);if(!Compile(BP)) return 6;
    auto* CDO=BP->GeneratedClass->GetDefaultObject<AActor>();CDO->Tags.AddUnique(TEXT("FlashlightInteractPickup"));CDO->PrimaryActorTick.bCanEverTick=true;CDO->PrimaryActorTick.bStartWithTickEnabled=true;CDO->PrimaryActorTick.TickInterval=.03f;
    FindFProperty<FIntProperty>(AActor::StaticClass(),TEXT("InputPriority"))->SetPropertyValue_InContainer(CDO,10);
    return Save(BP)&&!bFailed?0:7;
}
