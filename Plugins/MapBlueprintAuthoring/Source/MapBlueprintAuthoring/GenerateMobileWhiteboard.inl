// A rolling whiteboard prop with actual layered paper geometry and freehand ink strokes.
static UStaticMesh* MobileWhiteboardNotes(const TArray<UMaterialInterface*>& Materials, bool bPaperOnly=false)
{
    const FString Name=bPaperOnly?TEXT("SM_WhiteboardFullPaper"):TEXT("SM_WhiteboardNotesAndInkV2");
    const FString Path=TEXT("/Game/Gameplay/StudyWhiteboard/")+Name;
    if(auto* Existing=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn)) return Existing;
    auto* Mesh=NewObject<UStaticMesh>(CreatePackage(*Path),*Name,RF_Public|RF_Standalone);
    FMeshDescription D;FStaticMeshAttributes A(D);A.Register();
    auto Pos=A.GetVertexPositions();auto Norm=A.GetVertexInstanceNormals();auto UV=A.GetVertexInstanceUVs();UV.SetNumChannels(1);auto Color=A.GetVertexInstanceColors();
    TArray<FPolygonGroupID> Groups;
    for(int I=0;I<Materials.Num();++I){auto G=D.CreatePolygonGroup();Groups.Add(G);FName Slot(*FString::Printf(TEXT("Surface%d"),I));Mesh->GetStaticMaterials().Add(FStaticMaterial(Materials[I],Slot));A.GetPolygonGroupMaterialSlotNames()[G]=Slot;}
    auto Poly=[&](TArray<FVector3f> Points,int Slot){TArray<FVertexInstanceID> V;auto N=FVector3f::CrossProduct(Points[1]-Points[0],Points[2]-Points[0]).GetSafeNormal();for(int K=Points.Num()-1;K>=0;--K){auto P=Points[K];auto I=D.CreateVertex();Pos[I]=P;auto C=D.CreateVertexInstance(I);Norm[C]=N;UV.Set(C,0,FVector2f(P.Y/180,P.Z/115));Color[C]=FVector4f(1,1,1,1);V.Add(C);}D.CreatePolygon(Groups[Slot],V);};
    auto Stroke=[&](FVector2f From,FVector2f To,float Width,int Slot,float X){auto V=(To-From).GetSafeNormal();auto N=FVector2f(-V.Y,V.X)*Width*.5f;Poly({FVector3f(X,From.X+N.X,From.Y+N.Y),FVector3f(X,From.X-N.X,From.Y-N.Y),FVector3f(X,To.X-N.X,To.Y-N.Y),FVector3f(X,To.X+N.X,To.Y+N.Y)},Slot);};
    struct Sheet {float Y,Z,W,H,Angle;int Kind;};
    TArray<Sheet> Sheets={{59,181,29,35,5,0},{24,187,27,31,-4,1},{61,138,32,37,-6,2},{23,148,29,36,4,0},{-15,188,25,30,7,1},{-54,185,25,34,-6,2},{43,109,22,23,-4,1},{-8,162,17,18,5,3}};
    if(bPaperOnly) Sheets={{65,185,30,34,5,0},{29,186,30,32,-4,2},{-8,186,30,33,3,1},{-46,184,31,35,-6,0},{65,145,30,36,-5,2},{28,145,30,35,6,0},{-9,145,32,36,-3,1},{-48,144,31,36,4,2},{65,110,28,24,4,1},{29,109,29,24,-5,0},{-8,109,30,25,3,2},{-47,109,30,24,-4,0},{-75,178,15,19,7,3},{-76,151,15,19,-5,3},{-76,123,15,19,4,3}};
    for(int I=0;I<Sheets.Num();++I)
    {
        auto S=Sheets[I];float Angle=FMath::DegreesToRadians(S.Angle),X=2.65f+I*.045f;
        auto P=[&](float Y,float Z){return FVector2f(S.Y+Y*FMath::Cos(Angle)-Z*FMath::Sin(Angle),S.Z+Y*FMath::Sin(Angle)+Z*FMath::Cos(Angle));};
        auto V=[&](float Y,float Z,float Lift=0.f){auto Q=P(Y,Z);return FVector3f(X+Lift,Q.X,Q.Y);};
        int Paper=S.Kind==3?3:(I%3==0?1:0);
        Poly({V(-S.W/2,-S.H/2,.22),V(S.W/2,-S.H/2,.4),V(S.W/2,S.H/2),V(-S.W/2,S.H/2)},Paper);
        // A small turned corner and two short pieces of translucent-looking paper tape.
        Poly({V(-S.W/2,-S.H/2,.24),V(-S.W/2+4,-S.H/2,.3),V(-S.W/2,-S.H/2+4,.7)},1);
        for(float Side:{-1.f,1.f}){float Y=Side*S.W*.32f,Z=S.H/2;Poly({V(Y-3.2f,Z-1.5f,.12),V(Y+3.2f,Z-1.5f,.12),V(Y+3.2f,Z+1.5f,.12),V(Y-3.2f,Z+1.5f,.12)},2);}
        auto L=[&](float Y1,float Z1,float Y2,float Z2,float W=.18f,int Slot=4){Stroke(P(Y1,Z1),P(Y2,Z2),W,Slot,X+.52f);};
        // Short printed headings and varied document content, without extra numeric clues.
        L(-S.W*.34f,S.H*.32f,S.W*.34f,S.H*.32f,.7f);
        if(S.Kind==2)
        {
            L(-S.W*.3f,-S.H*.25f,S.W*.3f,-S.H*.25f,.35f);L(-S.W*.3f,-S.H*.25f,-S.W*.3f,S.H*.17f,.35f);L(S.W*.3f,-S.H*.25f,S.W*.3f,S.H*.17f,.35f);L(-S.W*.3f,S.H*.17f,S.W*.3f,S.H*.17f,.35f);
            L(0,-S.H*.25f,0,S.H*.17f,.3f);L(0,0,S.W*.3f,0,.3f);
            L(-S.W*.28f,-S.H*.35f,S.W*.1f,-S.H*.35f,.2f,5);
        }
        else for(int R=0;R<(S.Kind==3?4:8);++R){float Z=S.H*.18f-R*(S.Kind==3?2.f:2.5f);float Length=S.W*(.52f+.12f*FMath::Sin(float(R*3+I)));L(-S.W*.34f,Z,-S.W*.34f+Length,Z);}
        if(S.Kind==1) {L(-S.W*.34f,-S.H*.34f,S.W*.25f,-S.H*.32f,.35f,5);}
    }
    // Four separate, slightly tilted and imperfect marker loops. No font glyphs.
    for(int Digit=0;Digit<(bPaperOnly?0:4);++Digit)
    {
        float CY=-16.f-Digit*17.5f,CZ=130.f+FMath::Sin(Digit*1.8f)*1.4f;
        auto P=[&](float T){float Y=5.8f*FMath::Cos(T)*(1+.055f*FMath::Sin(3*T+Digit)),Z=(11.5f+Digit*.35f)*FMath::Sin(T);Y+=.13f*Z;return FVector2f(CY+Y,CZ+Z+.3f*FMath::Sin(4*T));};
        for(int S=0;S<66;++S){float T=.3f+S*(2*PI+.14f)/66;Stroke(P(T),P(T+(2*PI+.14f)/66),1.3f+.24f*FMath::Sin(T*2+Digit),6,2.35f);}
    }
    if(!bPaperOnly) for(int I=0;I<25;++I){float Y=-8-I*2.9f;Stroke(FVector2f(Y,112+.35f*FMath::Sin(I*.25f)),FVector2f(Y-2.9f,112+.35f*FMath::Sin((I+1)*.25f)),.48f,6,2.35f);}
    UStaticMesh::FBuildMeshDescriptionsParams Params;Params.bFastBuild=true;Params.bBuildSimpleCollision=false;Params.bAllowCpuAccess=true;
    Mesh->BuildFromMeshDescriptions({&D},Params);FAssetRegistryModule::AssetCreated(Mesh);bFailed|=!Save(Mesh);return Mesh;
}
static int32 GenerateStudyCompanion()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/StudyWhiteboard/BP_StudyPaperBoard.BP_StudyPaperBoard"));
    if(!BP) return 1;
    TArray<UMaterialInterface*> Materials;
    for(const TCHAR* Name:{TEXT("M_NotesPaper"),TEXT("M_NotesAgedPaper"),TEXT("M_NotesTape"),TEXT("M_NotesSticky"),TEXT("M_NotesPrint"),TEXT("M_NotesRedPen"),TEXT("M_MarkerInk")})
    {
        FString Path=FString(TEXT("/Game/Gameplay/StudyWhiteboard/"))+Name+TEXT(".")+Name;
        auto* Mat=LoadObject<UMaterialInterface>(nullptr,*Path);if(!Mat)return 2;Materials.Add(Mat);
    }
    auto* Details=CastChecked<UStaticMeshComponent>(BP->SimpleConstructionScript->FindSCSNode(TEXT("NotesAndMarkerInk"))->ComponentTemplate);
    Details->SetStaticMesh(MobileWhiteboardNotes(Materials,true));Details->OverrideMaterials.Reset();
    auto* Text=CastChecked<UTextRenderComponent>(BP->SimpleConstructionScript->FindSCSNode(TEXT("PasswordText"))->ComponentTemplate);
    Text->SetText(FText::GetEmpty());Text->SetVisibility(false);Text->SetHiddenInGame(true);
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP)&&Save(BP)&&!bFailed?0:3;
}
static int32 GenerateMobileWhiteboard()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/StudyWhiteboard/BP_StudyWhiteboard.BP_StudyWhiteboard"));if(!BP) return 1;
    auto* Root=BP->SimpleConstructionScript->GetDefaultSceneRootNode();CastChecked<USceneComponent>(Root->ComponentTemplate)->SetMobility(EComponentMobility::Static);
    auto* White=WhiteboardMaterial(TEXT("M_WhiteboardSurface"),FLinearColor(.88,.9,.87),0);
    auto* Silver=WhiteboardMaterial(TEXT("M_WhiteboardFrame"),FLinearColor(.32,.35,.37),.65f);
    auto* Rubber=WhiteboardMaterial(TEXT("M_CasterRubber"),FLinearColor(.012,.016,.022),0);
    auto* Paper=WhiteboardMaterial(TEXT("M_NotesPaper"),FLinearColor(.88,.85,.77),0);
    auto* Warm=WhiteboardMaterial(TEXT("M_NotesAgedPaper"),FLinearColor(.7,.66,.54),0);
    auto* Tape=WhiteboardMaterial(TEXT("M_NotesTape"),FLinearColor(.59,.52,.35),0);
    auto* Sticky=WhiteboardMaterial(TEXT("M_NotesSticky"),FLinearColor(.68,.61,.24),0);
    auto* Print=WhiteboardMaterial(TEXT("M_NotesPrint"),FLinearColor(.13,.15,.16),0);
    auto* Red=WhiteboardMaterial(TEXT("M_NotesRedPen"),FLinearColor(.3,.035,.02),0);
    auto* Ink=WhiteboardMaterial(TEXT("M_MarkerInk"),FLinearColor(.009,.015,.018),0);
    for(auto* Mat:{Paper,Warm,Tape,Sticky,Print,Red,Ink}) {Mat->TwoSided=true;Mat->PostEditChange();bFailed|=!Save(Mat);}
    auto Cube=[&](const TCHAR* Name,FVector Pos,FVector Size,UMaterial* Mat,bool Block=false)
    {
        auto* N=BP->SimpleConstructionScript->FindSCSNode(Name);if(!N) N=SafeCube(BP,Root,Name,Pos,Size,Mat,Block);
        auto* C=CastChecked<UStaticMeshComponent>(N->ComponentTemplate);C->SetRelativeLocation(Pos);C->SetRelativeScale3D(Size/100);C->SetMaterial(0,Mat);C->SetMobility(EComponentMobility::Static);C->SetCollisionProfileName(Block?TEXT("BlockAll"):TEXT("NoCollision"));C->SetCanEverAffectNavigation(false);return C;
    };
    Cube(TEXT("Backing"),FVector(0,0,150),FVector(3,184,119),Silver,true);
    Cube(TEXT("WhiteSurface"),FVector(1.8,0,150),FVector(.8,179,114),White);
    Cube(TEXT("TopFrame"),FVector(2.2,0,208.5),FVector(2.2,184,2),Silver);
    Cube(TEXT("BottomFrame"),FVector(2.2,0,91.5),FVector(2.2,184,2),Silver);
    Cube(TEXT("LeftFrame"),FVector(2.2,-91,150),FVector(2.2,2,115),Silver);
    Cube(TEXT("RightFrame"),FVector(2.2,91,150),FVector(2.2,2,115),Silver);
    Cube(TEXT("PenTray"),FVector(6,0,90),FVector(11,166,1.5),Silver);
    Cube(TEXT("Marker"),FVector(6,-49,92),FVector(1.6,15,1.6),Rubber);
    Cube(TEXT("MarkerCap"),FVector(6,-40.5,92),FVector(1.8,3,1.8),Rubber);
    Cube(TEXT("Eraser"),FVector(6,48,92.2),FVector(5,11,2.4),Rubber);
    Cube(TEXT("LowerBrace"),FVector(-2,0,45),FVector(3.5,190,3.5),Silver);
    auto Cylinder=[&](const TCHAR* Name,FVector Pos,FVector Scale,FRotator Rot,UMaterial* Mat)
    {
        auto* C=Cube(Name,Pos,FVector(100,100,100),Mat);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));C->SetRelativeScale3D(Scale);C->SetRelativeRotation(Rot);return C;
    };
    for(int Side=0;Side<2;++Side)
    {
        float Y=Side==0?-97:97;
        Cube(*FString::Printf(TEXT("Stand%d"),Side),FVector(-2,Y,86),FVector(4,4,146),Silver,true);
        Cube(*FString::Printf(TEXT("Foot%d"),Side),FVector(0,Y,14),FVector(60,5,4),Silver,true);
        Cylinder(*FString::Printf(TEXT("PivotKnob%d"),Side),FVector(0,Y,150),FVector(.09,.09,.05),FRotator(0,0,90),Rubber);
        for(int End=0;End<2;++End)
        {
            int I=Side*2+End;float X=End==0?-24:24;
            Cylinder(*FString::Printf(TEXT("CasterWheel%d"),I),FVector(X,Y,5),FVector(.1,.1,.035),FRotator(0,0,90),Rubber);
            Cylinder(*FString::Printf(TEXT("CasterHub%d"),I),FVector(X,Y,5),FVector(.045,.045,.045),FRotator(0,0,90),Silver);
            Cube(*FString::Printf(TEXT("CasterForkA%d"),I),FVector(X,Y-2.8,8),FVector(2,1,7),Silver);
            Cube(*FString::Printf(TEXT("CasterForkB%d"),I),FVector(X,Y+2.8,8),FVector(2,1,7),Silver);
            Cube(*FString::Printf(TEXT("CasterMount%d"),I),FVector(X,Y,11),FVector(5,7,2),Silver);
            Cube(*FString::Printf(TEXT("CasterBrake%d"),I),FVector(X+3,Y,8),FVector(4,2.5,1),Rubber);
        }
    }
    auto* Details=Cube(TEXT("NotesAndMarkerInk"),FVector::ZeroVector,FVector(100,100,100),Paper);
    Details->SetStaticMesh(MobileWhiteboardNotes({Paper,Warm,Tape,Sticky,Print,Red,Ink}));Details->OverrideMaterials.Reset();Details->SetCastShadow(false);
    if(auto* N=BP->SimpleConstructionScript->FindSCSNode(TEXT("PasswordText")))
    {
        auto* T=CastChecked<UTextRenderComponent>(N->ComponentTemplate);T->SetRelativeLocation(FVector(2.9,0,150));T->SetText(FText::FromString(TEXT("0000")));T->SetVisibility(false);T->SetHiddenInGame(true);
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP)&&Save(BP)&&!bFailed?0:2;
}
