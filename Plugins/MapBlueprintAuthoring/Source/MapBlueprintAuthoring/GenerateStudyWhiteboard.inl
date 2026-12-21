// Author a reusable decoration Blueprint. No runtime C++ logic.
static UMaterial* WhiteboardMaterial(const TCHAR* Name,FLinearColor Color,float Metallic)
{
    FString Path=FString(TEXT("/Game/Gameplay/StudyWhiteboard/"))+Name;
    if(auto* Existing=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn)) return Existing;
    auto* M=NewObject<UMaterial>(CreatePackage(*Path),Name,RF_Public|RF_Standalone);
    auto* C=NewObject<UMaterialExpressionConstant3Vector>(M);C->Constant=Color;M->GetExpressionCollection().AddExpression(C);M->GetEditorOnlyData()->BaseColor.Expression=C;
    auto* E=NewObject<UMaterialExpressionConstant3Vector>(M);E->Constant=Color*.12f;M->GetExpressionCollection().AddExpression(E);M->GetEditorOnlyData()->EmissiveColor.Expression=E;
    auto* Metal=NewObject<UMaterialExpressionConstant>(M);Metal->R=Metallic;M->GetExpressionCollection().AddExpression(Metal);M->GetEditorOnlyData()->Metallic.Expression=Metal;
    auto* Rough=NewObject<UMaterialExpressionConstant>(M);Rough->R=.5f;M->GetExpressionCollection().AddExpression(Rough);M->GetEditorOnlyData()->Roughness.Expression=Rough;
    M->PostEditChange();FAssetRegistryModule::AssetCreated(M);bFailed|=!Save(M);return M;
}
static int32 GenerateStudyWhiteboard()
{
    bFailed=false;
    if(auto* Existing=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/StudyWhiteboard/BP_StudyWhiteboard.BP_StudyWhiteboard"),nullptr,LOAD_NoWarn))
    {
        CastChecked<USceneComponent>(Existing->SimpleConstructionScript->GetDefaultSceneRootNode()->ComponentTemplate)->SetMobility(EComponentMobility::Static);
        return Compile(Existing)&&Save(Existing)?0:1;
    }
    auto* BP=Blueprint(TEXT("BP_StudyWhiteboard"),AActor::StaticClass(),false,TEXT("/Game/Gameplay/StudyWhiteboard/"));
    auto* Root=BP->SimpleConstructionScript->GetDefaultSceneRootNode();
    CastChecked<USceneComponent>(Root->ComponentTemplate)->SetMobility(EComponentMobility::Static);
    auto* White=WhiteboardMaterial(TEXT("M_WhiteboardSurface"),FLinearColor(.88,.9,.87),0);
    auto* Silver=WhiteboardMaterial(TEXT("M_WhiteboardFrame"),FLinearColor(.32,.35,.37),.65f);
    auto* Black=WhiteboardMaterial(TEXT("M_WhiteboardMarker"),FLinearColor(.008,.012,.018),0);
    auto Cube=[&](const TCHAR* Name,FVector Pos,FVector Size,UMaterial* Mat){auto* N=SafeCube(BP,Root,Name,Pos,Size,Mat,false);CastChecked<UStaticMeshComponent>(N->ComponentTemplate)->SetMobility(EComponentMobility::Static);};
    Cube(TEXT("Backing"),FVector::ZeroVector,FVector(3,140,90),Silver);
    Cube(TEXT("WhiteSurface"),FVector(1.8,0,0),FVector(.8,135,85),White);
    Cube(TEXT("TopFrame"),FVector(2.2,0,44),FVector(2,140,2),Silver);
    Cube(TEXT("BottomFrame"),FVector(2.2,0,-44),FVector(2,140,2),Silver);
    Cube(TEXT("LeftFrame"),FVector(2.2,-69,0),FVector(2,2,86),Silver);
    Cube(TEXT("RightFrame"),FVector(2.2,69,0),FVector(2,2,86),Silver);
    Cube(TEXT("PenTray"),FVector(5,0,-45),FVector(9,95,1.5),Silver);
    Cube(TEXT("Marker"),FVector(5,-25,-43),FVector(1.5,16,1.5),Black);
    Cube(TEXT("MarkerCap"),FVector(5,-16.5,-43),FVector(1.8,3,1.8),Black);
    auto* N=BP->SimpleConstructionScript->CreateNode(UTextRenderComponent::StaticClass(),TEXT("PasswordText"));Root->AddChildNode(N);
    auto* T=CastChecked<UTextRenderComponent>(N->ComponentTemplate);
    T->SetRelativeLocation(FVector(2.9,0,0));T->SetText(FText::FromString(TEXT("0000")));T->SetWorldSize(29);
    T->HorizontalAlignment=EHTA_Center;T->VerticalAlignment=EVRTA_TextCenter;
    T->SetTextRenderColor(FColor(12,17,23));T->SetTextMaterial(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/UI/Prompt/M_DoorPromptText.M_DoorPromptText")));
    T->SetMobility(EComponentMobility::Static);
    if(!Compile(BP)) return 1;
    BP->GeneratedClass->GetDefaultObject<AActor>()->PrimaryActorTick.bCanEverTick=false;
    return Save(BP)&&!bFailed?0:2;
}
