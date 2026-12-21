#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "StaticMeshAttributes.h"
#include "MeshDescription.h"
#include "UObject/SavePackage.h"
#include "Misc/PackageName.h"

static UStaticMesh* MakeWindowBoard(ABrush* Source,int32 Index)
{
    FString Path=FString::Printf(TEXT("/Game/Architecture/WindowBoards/SM_WindowBoard_%d"),Index);
    if (auto* Existing=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+FPackageName::GetShortName(Path)))) return Existing;
    UPackage* Package=CreatePackage(*Path);
    UStaticMesh* Mesh=NewObject<UStaticMesh>(Package,*FPackageName::GetShortName(Path),RF_Public|RF_Standalone);
    FMeshDescription Desc;
    FStaticMeshAttributes Attributes(Desc); Attributes.Register();
    auto Positions=Attributes.GetVertexPositions();
    auto Normals=Attributes.GetVertexInstanceNormals();
    auto UVs=Attributes.GetVertexInstanceUVs(); UVs.SetNumChannels(1);
    auto Colors=Attributes.GetVertexInstanceColors();
    TMap<UMaterialInterface*,FPolygonGroupID> Groups;
    for (const FPoly& Poly:Source->Brush->Polys->Element)
    {
        if (Poly.Vertices.Num()<3) continue;
        FPolygonGroupID Group;
        if (auto* Found=Groups.Find(Poly.Material)) Group=*Found;
        else {
            Group=Desc.CreatePolygonGroup(); Groups.Add(Poly.Material,Group);
            FName Slot(*FString::Printf(TEXT("Surface%d"),Group.GetValue()));
            Mesh->GetStaticMaterials().Add(FStaticMaterial(Poly.Material,Slot));
            Attributes.GetPolygonGroupMaterialSlotNames()[Group]=Slot;
        }
        TArray<FVertexInstanceID> Corners;
        for (const FVector3f& V:Poly.Vertices) {
            FVertexID Vertex=Desc.CreateVertex(); Positions[Vertex]=V;
            FVertexInstanceID Corner=Desc.CreateVertexInstance(Vertex);
            Normals[Corner]=Poly.Normal; Colors[Corner]=FVector4f(1,1,1,1);
            UVs.Set(Corner,0,FVector2f(FVector3f::DotProduct(V-Poly.Base,Poly.TextureU)/128.f,FVector3f::DotProduct(V-Poly.Base,Poly.TextureV)/128.f));
            Corners.Add(Corner);
        }
        Desc.CreatePolygon(Group,Corners);
    }
    UStaticMesh::FBuildMeshDescriptionsParams Params;
    Params.bFastBuild=true; Params.bBuildSimpleCollision=true; Params.bAllowCpuAccess=true;
    Mesh->BuildFromMeshDescriptions({&Desc},Params);
    FSavePackageArgs Save; Save.TopLevelFlags=RF_Public|RF_Standalone; Save.SaveFlags=SAVE_NoError;
    if (!UPackage::SavePackage(Package,Mesh,*FPackageName::LongPackageNameToFilename(Path,FPackageName::GetAssetPackageExtension()),Save)) return nullptr;
    return Mesh;
}
// Reuse the user's three existing board shapes without rebuilding the map BSP.
static int32 BoardExteriorWindows()
{
    struct FWindow { const TCHAR* Id; FVector Center; float Yaw; };
    const FWindow Windows[] = {
        {TEXT("F1_West_570"), {20,570,360}, 0},
        {TEXT("F1_West_1050"), {20,1050,360}, 0},
        {TEXT("F1_West_M70"), {20,-70,360}, 0},
        {TEXT("F1_West_M550"), {20,-550,360}, 0},
        {TEXT("F2_West_1250"), {-180,1250,660}, 0},
        {TEXT("F2_North_960"), {960,1680,660}, -90},
        {TEXT("F2_North_1450"), {1450,1680,660}, -90},
        {TEXT("F2_North_1950"), {1950,1680,660}, -90},
        {TEXT("F2_North_610"), {610,1480,660}, -90},
        {TEXT("F2_North_210"), {210,1480,660}, -90}
    };
    const FVector SourceCenter(-180,590,660);
    for (const TCHAR* Map : {TEXT("LVL_LevelBuild"), TEXT("LVL_LevelBuild_Graybox")})
    {
        const FString Path=FString(TEXT("/Game/"))+Map;
        UWorld* World=UEditorLoadingAndSavingUtils::LoadMap(Path);
        if (!World) return 1;
        TArray<AActor*> Sources;
        for (const TCHAR* Label : {TEXT("Box Brush344"), TEXT("Box Brush345"), TEXT("Box Brush346")})
        {
            AActor* Found=nullptr;
            for (AActor* A:World->PersistentLevel->Actors)
                if (A && A->GetActorLabel()==Label) { Found=A; break; }
            if (!Found || !Cast<ABrush>(Found)) return 2;
            Sources.Add(Found);
        }
        int32 Added=0;
        for (const auto& W:Windows)
            for (int32 I=0; I<3; ++I)
            {
                const FName Tag(*FString::Printf(TEXT("WindowBoards_%s_%d"),W.Id,I));
                bool Exists=false;
                for (AActor* A:World->PersistentLevel->Actors)
                    if (A && A->Tags.Contains(Tag)) { Exists=true; break; }
                if (Exists) continue;
                AActor* Source=Sources[I];
                UStaticMesh* Mesh=MakeWindowBoard(CastChecked<ABrush>(Source),I);
                if (!Mesh) return 5;
                AStaticMeshActor* New=World->SpawnActor<AStaticMeshActor>();
                if (!New) return 3;
                New->GetStaticMeshComponent()->SetStaticMesh(Mesh);
                New->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
                New->SetActorScale3D(Source->GetActorScale3D());
                const FQuat Turn=FRotator(0,W.Yaw,0).Quaternion();
                New->SetActorLocation(W.Center+Turn.RotateVector(Source->GetActorLocation()-SourceCenter));
                New->SetActorRotation(Turn*Source->GetActorQuat());
                New->SetActorLabel(FString::Printf(TEXT("Window Boards - %s - %d"),W.Id,I+1));
                New->SetFolderPath(TEXT("Exterior Window Boards"));
                New->Tags.AddUnique(Tag);
                ++Added;
            }
        if (!UEditorLoadingAndSavingUtils::SaveMap(World,Path)) return 4;
        UE_LOG(LogTemp,Display,TEXT("WINDOW_BOARDS_SAVED %s added=%d; 3 existing boarded windows preserved"),Map,Added);
    }
    return 0;
}
