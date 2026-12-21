// Reusable scene decoration authored in the editor; no runtime power-system logic.
static UMaterial* ElectricalMaterial(const TCHAR* Name,FLinearColor Color,float Metallic=0.f)
{
    const FString Path=FString(TEXT("/Game/Props/ElectricalBox/"))+Name;
    if(auto* M=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn)) return M;
    auto* M=NewObject<UMaterial>(CreatePackage(*Path),Name,RF_Public|RF_Standalone);
    auto* C=NewObject<UMaterialExpressionConstant3Vector>(M);C->Constant=Color;M->GetExpressionCollection().AddExpression(C);M->GetEditorOnlyData()->BaseColor.Expression=C;
    auto* Metal=NewObject<UMaterialExpressionConstant>(M);Metal->R=Metallic;M->GetExpressionCollection().AddExpression(Metal);M->GetEditorOnlyData()->Metallic.Expression=Metal;
    auto* Rough=NewObject<UMaterialExpressionConstant>(M);Rough->R=.57f;M->GetExpressionCollection().AddExpression(Rough);M->GetEditorOnlyData()->Roughness.Expression=Rough;
    M->TwoSided=true;M->PostEditChange();FAssetRegistryModule::AssetCreated(M);bFailed|=!Save(M);return M;
}
static UStaticMesh* ElectricalWarning(UMaterial* Yellow,UMaterial* Black)
{
    const FString Path=TEXT("/Game/Props/ElectricalBox/SM_ElectricalWarning");
    if(auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".SM_ElectricalWarning")),nullptr,LOAD_NoWarn))return Mesh;
    auto* Mesh=NewObject<UStaticMesh>(CreatePackage(*Path),TEXT("SM_ElectricalWarning"),RF_Public|RF_Standalone);
    FMeshDescription D;FStaticMeshAttributes A(D);A.Register();auto Pos=A.GetVertexPositions();auto Norm=A.GetVertexInstanceNormals();auto UV=A.GetVertexInstanceUVs();UV.SetNumChannels(1);auto Color=A.GetVertexInstanceColors();
    TArray<FPolygonGroupID> Groups;
    for(auto* Mat:{Yellow,Black}){auto G=D.CreatePolygonGroup();Groups.Add(G);FName Slot(*FString::Printf(TEXT("Sign%d"),Groups.Num()));Mesh->GetStaticMaterials().Add(FStaticMaterial(Mat,Slot));A.GetPolygonGroupMaterialSlotNames()[G]=Slot;}
    auto Poly=[&](TArray<FVector2f> Points,float X,int Slot){TArray<FVertexInstanceID> V;for(int I=Points.Num()-1;I>=0;--I){auto ID=D.CreateVertex();Pos[ID]=FVector3f(X,Points[I].X,Points[I].Y);auto VI=D.CreateVertexInstance(ID);Norm[VI]=FVector3f(1,0,0);UV.Set(VI,0,FVector2f(Points[I].X/24,Points[I].Y/24));Color[VI]=FVector4f(1,1,1,1);V.Add(VI);}D.CreatePolygon(Groups[Slot],V);};
    Poly({{-12,-10},{12,-10},{0,11}},0,1);
    Poly({{-10.1f,-8.7f},{10.1f,-8.7f},{0,8.8f}},.04f,0);
    Poly({{-.7f,6.2f},{3.4f,6.2f},{.8f,.3f},{4,.3f},{-3.2f,-7.4f},{-1.1f,-1.3f},{-4.1f,-1.3f}},.08f,1);
    UStaticMesh::FBuildMeshDescriptionsParams P;P.bFastBuild=true;P.bBuildSimpleCollision=false;Mesh->BuildFromMeshDescriptions({&D},P);
    FAssetRegistryModule::AssetCreated(Mesh);bFailed|=!Save(Mesh);return Mesh;
}
static int32 GenerateElectricalBox()
{
    bFailed=false;
    if(auto* Existing=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Props/ElectricalBox/BP_ElectricalBox.BP_ElectricalBox"),nullptr,LOAD_NoWarn))return Compile(Existing)&&Save(Existing)?0:1;
    auto* BP=Blueprint(TEXT("BP_ElectricalBox"),AActor::StaticClass(),false,TEXT("/Game/Props/ElectricalBox/"));
    auto* Root=BP->SimpleConstructionScript->GetDefaultSceneRootNode();CastChecked<USceneComponent>(Root->ComponentTemplate)->SetMobility(EComponentMobility::Static);
    auto* Paint=ElectricalMaterial(TEXT("M_BoxPaint"),FLinearColor(.23,.27,.25),.35f);
    auto* DoorPaint=ElectricalMaterial(TEXT("M_DoorPaint"),FLinearColor(.35,.39,.36),.4f);
    auto* Metal=ElectricalMaterial(TEXT("M_Galvanized"),FLinearColor(.31,.34,.35),.8f);
    auto* Black=ElectricalMaterial(TEXT("M_RubberBlack"),FLinearColor(.012,.015,.014));
    auto* Yellow=ElectricalMaterial(TEXT("M_WarningYellow"),FLinearColor(.9,.57,.02));
    auto* Cream=ElectricalMaterial(TEXT("M_LabelIvory"),FLinearColor(.72,.72,.64));
    auto Cube=[&](const TCHAR* Name,FVector Pos,FVector Size,UMaterial* Mat,bool Block=false)
    {
        auto* N=SafeCube(BP,Root,Name,Pos,Size,Mat,Block);auto* C=CastChecked<UStaticMeshComponent>(N->ComponentTemplate);C->SetMobility(EComponentMobility::Static);return C;
    };
    auto Cyl=[&](const TCHAR* Name,FVector Pos,FVector Size,FRotator Rot,UMaterial* Mat)
    {
        auto* C=Cube(Name,Pos,Size,Mat);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));C->SetRelativeRotation(Rot);return C;
    };
    Cube(TEXT("Enclosure"),FVector(9,0,0),FVector(18,52,72),Paint,true);
    Cube(TEXT("DoorGasket"),FVector(18.2,0,0),FVector(.8,48.5,68.5),Black);
    Cube(TEXT("FrontCover"),FVector(19,0,0),FVector(1.2,47,67),DoorPaint);
    Cube(TEXT("RainHood"),FVector(10.5,0,36.8),FVector(22,55,2),Paint);
    for(int I=0;I<2;++I)
    {
        float Z=I?23:-23;
        Cyl(*FString::Printf(TEXT("Hinge%d"),I),FVector(19.2,24,Z),FVector(2.5,2.5,8),FRotator::ZeroRotator,Metal);
        Cube(*FString::Printf(TEXT("MountingTab%d"),I),FVector(1,0,I?39:-39),FVector(2,34,5),Metal);
        for(int S=0;S<2;++S)Cyl(*FString::Printf(TEXT("MountingBolt%d%d"),I,S),FVector(2.3,S?13:-13,I?39:-39),FVector(1.8,1.8,1),FRotator(90,0,0),Black);
    }
    Cube(TEXT("LatchPlate"),FVector(20,-17,-16),FVector(.8,5,11),Black);
    Cube(TEXT("LatchHandle"),FVector(22,-17,-16),FVector(3,2,8),Metal);
    Cyl(TEXT("LockCylinder"),FVector(22,-17,-23),FVector(2,2,.8),FRotator(90,0,0),Metal);
    Cube(TEXT("LockSlot"),FVector(22.5,-17,-23),FVector(.2,.25,1),Black);
    Cube(TEXT("NamePlate"),FVector(19.8,0,25),FVector(.35,35,8),Black);
    SafeTextComponent(BP,Root,TEXT("PanelLabel"),TEXT("ELECTRICAL"),FVector(20.1,0,25),3.5);
    Cube(TEXT("ServiceLabel"),FVector(19.85,2,-20),FVector(.2,23,5),Cream);
    SafeTextComponent(BP,Root,TEXT("CircuitLabel"),TEXT("MAIN SUPPLY"),FVector(20.05,2,-20),2);
    auto* Label=CastChecked<UTextRenderComponent>(BP->SimpleConstructionScript->FindSCSNode(TEXT("CircuitLabel"))->ComponentTemplate);Label->SetTextRenderColor(FColor(25,28,25));
    for(int I=0;I<4;++I)Cube(*FString::Printf(TEXT("VentSlot%d"),I),FVector(19.7,2,-26-I*1.5f),FVector(.2,25,.45),Black);
    auto* Sign=Cube(TEXT("ElectricalHazardSymbol"),FVector(19.8,1,3),FVector(100,100,100),Yellow);
    Sign->SetStaticMesh(ElectricalWarning(Yellow,Black));Sign->OverrideMaterials.Reset();Sign->SetCastShadow(false);
    for(int I=0;I<2;++I)
    {
        float Y=I?-13:13;
        Cyl(*FString::Printf(TEXT("CableGland%d"),I),FVector(7,Y,-37),FVector(5,5,5),FRotator::ZeroRotator,Black);
        Cyl(*FString::Printf(TEXT("Conduit%d"),I),FVector(7,Y,-63),FVector(2.8,2.8,50),FRotator::ZeroRotator,Metal);
        Cyl(*FString::Printf(TEXT("ConduitWallReturn%d"),I),FVector(3.5,Y,-88),FVector(2.8,2.8,7),FRotator(90,0,0),Metal);
        Cyl(*FString::Printf(TEXT("ConduitJoint%d"),I),FVector(7,Y,-88),FVector(3.7,3.7,4),FRotator::ZeroRotator,Metal);
        Cube(*FString::Printf(TEXT("ConduitClamp%d"),I),FVector(7,Y,-67),FVector(4.5,5,2),Black);
    }
    for(auto* N:BP->SimpleConstructionScript->GetAllNodes())if(auto* C=Cast<USceneComponent>(N->ComponentTemplate))C->SetMobility(EComponentMobility::Static);
    if(!Compile(BP))return 2;
    BP->GeneratedClass->GetDefaultObject<AActor>()->PrimaryActorTick.bCanEverTick=false;
    return Save(BP)&&!bFailed?0:3;
}
