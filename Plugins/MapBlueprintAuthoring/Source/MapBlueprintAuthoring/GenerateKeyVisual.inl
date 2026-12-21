// Visual-only replacement of the shared BP_Key mesh; its event graphs are preserved.
static int32 GenerateKeyVisual()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Actors/BP_Key.BP_Key"));
    if(!BP||!BP->SimpleConstructionScript) return 1;
    const FString Folder=TEXT("/Game/Gameplay/Keys/");
    const FString MatPath=Folder+TEXT("M_KeyBrass");
    auto* Material=LoadObject<UMaterial>(nullptr,*(MatPath+TEXT(".M_KeyBrass")),nullptr,LOAD_NoWarn);
    if(!Material)
    {
        Material=NewObject<UMaterial>(CreatePackage(*MatPath),TEXT("M_KeyBrass"),RF_Public|RF_Standalone);
        auto Color=[&](FLinearColor Value){auto* N=NewObject<UMaterialExpressionConstant3Vector>(Material);N->Constant=Value;Material->GetExpressionCollection().AddExpression(N);return N;};
        auto Scalar=[&](float Value){auto* N=NewObject<UMaterialExpressionConstant>(Material);N->R=Value;Material->GetExpressionCollection().AddExpression(N);return N;};
        Material->GetEditorOnlyData()->BaseColor.Expression=Color(FLinearColor(.55,.32,.07));
        Material->GetEditorOnlyData()->Metallic.Expression=Scalar(.7);
        Material->GetEditorOnlyData()->Roughness.Expression=Scalar(.28);
        Material->GetEditorOnlyData()->EmissiveColor.Expression=Color(FLinearColor(.06,.035,.007));
        Material->PostEditChange();FAssetRegistryModule::AssetCreated(Material);if(!Save(Material)) return 2;
    }
    const FString MeshPath=Folder+TEXT("SM_BrassKey");
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(MeshPath+TEXT(".SM_BrassKey")),nullptr,LOAD_NoWarn);
    if(!Mesh)
    {
        Mesh=NewObject<UStaticMesh>(CreatePackage(*MeshPath),TEXT("SM_BrassKey"),RF_Public|RF_Standalone);
        FMeshDescription D;FStaticMeshAttributes A(D);A.Register();
        auto Positions=A.GetVertexPositions();auto Normals=A.GetVertexInstanceNormals();auto UV=A.GetVertexInstanceUVs();UV.SetNumChannels(1);auto Colors=A.GetVertexInstanceColors();
        auto Group=D.CreatePolygonGroup();FName Slot(TEXT("Brass"));Mesh->GetStaticMaterials().Add(FStaticMaterial(Material,Slot));A.GetPolygonGroupMaterialSlotNames()[Group]=Slot;
        auto Polygon=[&](TArray<FVector3f> Points)
        {
            FVector3f Normal=FVector3f::CrossProduct(Points[1]-Points[0],Points[2]-Points[0]).GetSafeNormal();
            TArray<FVertexInstanceID> Corners;
            for(const auto& P:Points){auto V=D.CreateVertex();Positions[V]=P;auto C=D.CreateVertexInstance(V);Normals[C]=Normal;UV.Set(C,0,FVector2f(P.X/30,P.Y/12));Colors[C]=FVector4f(1,1,1,1);Corners.Add(C);}
            D.CreatePolygon(Group,Corners);
        };
        // Hollow circular bow, with bevels on both outer and inner edges.
        const TArray<FVector2f> Ring={{5,-.35f},{5,.35f},{4.75f,.6f},{3.05f,.6f},{2.8f,.35f},{2.8f,-.35f},{3.05f,-.6f},{4.75f,-.6f}};
        constexpr int Segments=48;
        for(int I=0;I<Ring.Num();++I) for(int S=0;S<Segments;++S)
        {
            auto P=[&](int R,int T){auto V=Ring[R%Ring.Num()];float Angle=2*PI*T/Segments;return FVector3f(-9+V.X*FMath::Cos(Angle),V.X*FMath::Sin(Angle),V.Y);};
            Polygon({P(I,S),P(I,S+1),P(I+1,S+1),P(I+1,S)});
        }
        // Flat shaft with three different tooth depths and a chamfered tip.
        TArray<FVector2f> Outline={{-5,1.15f},{12.4f,1.15f},{13,.55f},{13,-3.6f},{11,-3.6f},{11,-1.15f},{9.5f,-1.15f},{9.5f,-4.1f},{7.5f,-4.1f},{7.5f,-2.5f},{6,-2.5f},{6,-1.15f},{-5,-1.15f}};
        TArray<FVector3f> Top,Bottom;
        for(int I=Outline.Num()-1;I>=0;--I) Top.Add(FVector3f(Outline[I].X,Outline[I].Y,.5f));
        for(auto P:Outline) Bottom.Add(FVector3f(P.X,P.Y,-.5f));
        Polygon(Top);Polygon(Bottom);
        for(int I=0;I<Outline.Num();++I){auto P=Outline[I],Q=Outline[(I+1)%Outline.Num()];Polygon({FVector3f(P.X,P.Y,-.5f),FVector3f(P.X,P.Y,.5f),FVector3f(Q.X,Q.Y,.5f),FVector3f(Q.X,Q.Y,-.5f)});}
        UStaticMesh::FBuildMeshDescriptionsParams Params;Params.bFastBuild=true;Params.bBuildSimpleCollision=true;Params.bAllowCpuAccess=true;
        Mesh->BuildFromMeshDescriptions({&D},Params);FAssetRegistryModule::AssetCreated(Mesh);if(!Save(Mesh)) return 3;
    }
    auto* Node=BP->SimpleConstructionScript->FindSCSNode(TEXT("Cube"));if(!Node) return 4;
    auto* Component=CastChecked<UStaticMeshComponent>(Node->ComponentTemplate);
    Component->SetStaticMesh(Mesh);Component->OverrideMaterials.Reset();Component->SetRelativeScale3D(FVector::OneVector);
    Component->SetRelativeRotation(FRotator::ZeroRotator);
    Component->SetRelativeLocation(FVector(0,0,40.7));
    Component->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    if(auto* TextNode=BP->SimpleConstructionScript->FindSCSNode(TEXT("KeyPromptText")))
        CastChecked<UTextRenderComponent>(TextNode->ComponentTemplate)->SetRelativeLocation(FVector(0,0,54));
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP)&&Save(BP)?0:5;
}
