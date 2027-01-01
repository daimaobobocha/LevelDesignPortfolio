// A rolling whiteboard prop with actual layered paper geometry and a pinned chess diagram.
static UStaticMesh* MobileWhiteboardNotes(TArray<UMaterialInterface*> Materials, bool bPaperOnly=false)
{
    for(const TCHAR* Asset:{TEXT("M_EvidencePhotos"),TEXT("M_EvidenceFiles")})
    {
        const FString AssetPath=FString(TEXT("/Game/Gameplay/StudyWhiteboard/"))+Asset+TEXT(".")+Asset;
        auto* Material=LoadObject<UMaterialInterface>(nullptr,*AssetPath);
        if(!Material){bFailed=true;return nullptr;}
        Materials.Add(Material);
    }
    // The black pins and their strings share one section. Keep the chess print in slot 6.
    constexpr int32 PinAndStringSlot=5;
    constexpr float HalfBoard=32.5f,HalfWidth=HalfBoard+3.f,HalfHeight=HalfBoard+4.5f;
    constexpr float PinY=HalfWidth-5.f,PinZ=HalfBoard+2.25f;
    const float Tilt=FMath::DegreesToRadians(-2.2f);
    auto ChessPoint=[Tilt](float Y,float Z,float X)
    {
        return FVector3f(X,-50+Y*FMath::Cos(Tilt)-Z*FMath::Sin(Tilt),
                          133.5f+Y*FMath::Sin(Tilt)+Z*FMath::Cos(Tilt));
    };
    const FString Name=bPaperOnly?TEXT("SM_WhiteboardFullPaper"):TEXT("SM_WhiteboardChessNotes");
    const FString Path=TEXT("/Game/Gameplay/StudyWhiteboard/")+Name;
    auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(Path+TEXT(".")+Name),nullptr,LOAD_NoWarn);
    const bool bNew=!Mesh;
    if(bNew)Mesh=NewObject<UStaticMesh>(CreatePackage(*Path),*Name,RF_Public|RF_Standalone);
    else Mesh->GetStaticMaterials().Reset();
    FMeshDescription D;FStaticMeshAttributes A(D);A.Register();
    auto Pos=A.GetVertexPositions();auto Norm=A.GetVertexInstanceNormals();auto UV=A.GetVertexInstanceUVs();UV.SetNumChannels(1);auto Color=A.GetVertexInstanceColors();
    TArray<FPolygonGroupID> Groups;
    for(int I=0;I<Materials.Num();++I){auto G=D.CreatePolygonGroup();Groups.Add(G);FName Slot(*FString::Printf(TEXT("Surface%d"),I));Mesh->GetStaticMaterials().Add(FStaticMaterial(Materials[I],Slot));A.GetPolygonGroupMaterialSlotNames()[G]=Slot;}
    if(!bPaperOnly)UV.SetNumChannels(2);
    auto Poly=[&](TArray<FVector3f> Points,int Slot,TArray<FVector2f> SheetCoords={},bool bInk=false)
    {
        TArray<FVertexInstanceID> V;
        auto N=FVector3f::CrossProduct(Points[1]-Points[0],Points[2]-Points[0]).GetSafeNormal();
        // From the writing side (+X), local +Y is left. Keep h1 in the upper-left.
        for(int K=Points.Num()-1;K>=0;--K)
        {
            auto P=Points[K];auto I=D.CreateVertex();Pos[I]=P;
            auto C=D.CreateVertexInstance(I);Norm[C]=N;
            const bool bPage=!SheetCoords.IsEmpty();
            UV.Set(C,0,bPage?SheetCoords[K]:FVector2f(P.Y/180,P.Z/115));
            if(!bPaperOnly)
                UV.Set(C,1,Slot==6?(SheetCoords[K]-.5f*FVector2f(1,1))*FVector2f(HalfWidth/HalfBoard,HalfHeight/HalfBoard)+FVector2f(.5f,.5f):FVector2f(0,0));
            Color[C]=FVector4f(Slot==6&&!bInk?0.f:1.f,1,1,1);V.Add(C);
        }
        D.CreatePolygon(Groups[Slot],V);
    };
    // Collage coordinates in cm from the viewer's left to right, with Z up.
    // Tiles 0..8 are the map/photo sheet, 9..17 the dossier/sticky sheet.
    struct FClipping
    {
        int Tile;
        float U,Z,W,H,Degrees;
        float PinU,PinZ; // fractions relative to the centre of the paper
    };
    TArray<FClipping> Papers;
    TArray<FIntPoint> Ties;
    if(!bPaperOnly)
    {
        // Leave a clear patch at the bottom for the playable key and chess print.
        Papers={
            {10,-65,182,31,39,  9,-.23f,.34f}, // newspaper
            { 9,-26,182,31,41, -7, .18f,.38f},
            {11, 35,189,22,29, 11, .10f,.41f},
            { 3,  6,188,37,27,  6,-.35f,.38f},
            { 5, 57,189,37,26, -9,-.32f,.31f},
            {12,-70,119,26,37, -6,-.32f,.38f},
            { 1,-54,158,52,36,-10, .04f,.04f}, // house plan
            { 7,-53,111,28,22, 11, .29f,.35f},
            {16,-74,144,18,17,-17, .08f,.38f},
            {15,-32,162,19,19, 12, .08f,.38f},
            {17, 75,183,19,18, 10, .10f,.38f}
        };
        // Leave the marker note clear. Pin 11 holds the top left of the chess sheet.
        Ties={{0,6},{0,9},{1,6},{1,3},{3,9},{3,4},{4,10},
              {5,7},{8,6},{6,7},{3,11},{4,11}};
    }
    else
    {
        Papers={
            { 9,-65,177,32,46,  8,-.27f,.38f},
            {11,-29,185,29,37, -8, .07f,.39f},
            { 2, 53,181,54,36, -9, .23f,.18f},
            {12, 63,131,33,46,  6, .26f,.38f},
            { 6,-61,117,43,32,  9, .26f,.28f},
            {10, 18,119,30,42,-11, .25f,.39f},
            {14,-20,119,30,37,  5,-.23f,.38f},
            { 4,-56,151,32,27, -9,-.29f,.37f},
            { 0, -6,154,61,45, -7, .01f,.02f}, // street map
            { 8, 12,189,33,23, 14, .28f,.36f},
            { 3, 42,154,33,26,  9,-.28f,.38f},
            {13, 47,116,27,25,-15, .12f,.38f},
            {17,-74,133,19,18, -7,-.14f,.39f},
            {16,-44,181,17,17, 14, .07f,.36f},
            {15, 75,162,19,18, 12, .09f,.39f},
            { 7,-10,111,23,19, 10,-.24f,.38f}
        };
        Ties={{0,7},{0,8},{1,7},{1,9},{2,9},{2,10},{3,11},{4,7},{4,6},
              {5,10},{5,15},{6,8},{7,8},{8,9},{8,11},{8,13},{9,14},{10,14},{12,13},{11,15}};
    }

    auto Front=[](FVector2f Q,float X){return FVector3f(X,-Q.X,Q.Y);};
    TArray<FVector3f> Pins;
    for(int I=0; I<Papers.Num(); ++I)
    {
        const auto& Sheet=Papers[I];
        const float Depth=2.50f+.10f*I;
        auto Local=[&](float U,float Z)
        {
            return FVector2f(Sheet.U,Sheet.Z)+FVector2f(U,Z).GetRotated(Sheet.Degrees);
        };
        const float W=.5f*Sheet.W,H=.5f*Sheet.H;
        // Inset the UVs inside each cell to keep adjacent images out of the mip border.
        const int Cell=Sheet.Tile%9;
        auto Tex=[Cell](float U,float V)
        {
            return FVector2f((Cell%3+.016f+.968f*U)/3.f,(Cell/3+.016f+.968f*V)/3.f);
        };
        TArray<FVector3f> Page={Front(Local(-W,-H),Depth+.04f),Front(Local(-W,H),Depth),
                              Front(Local(W,H),Depth),Front(Local(W,-H),Depth+.02f)};
        auto Edge=Page;
        for(auto& V:Edge)V+=FVector3f(-.045f,-.22f,-.32f);
        Poly(Edge,Sheet.Tile>=15?3:4);
        Poly(Page,Sheet.Tile<9?7:8,{Tex(0,1),Tex(0,0),Tex(1,0),Tex(1,1)});
        if(Sheet.Tile>=9 && Sheet.Tile<15 && I%2==0)
        {
            // A dog-eared corner exposes the warm underside of the file.
            Poly({Front(Local(W-3,-H),Depth+.05f),Front(Local(W,-H+3),Depth+.05f),
                  Front(Local(W,-H),Depth+.075f)},1);
        }
        if(I%3==1 && Sheet.Tile<15)
        {
            auto Tape=[&](float U,float Z){return Front(Local(U-W*.42f,H+Z+.17f*U),Depth+.035f);};
            Poly({Tape(-4,-1.4f),Tape(-4,1.4f),Tape(4,1.4f),Tape(4,-1.4f)},2);
        }
        Pins.Add(Front(Local(Sheet.W*Sheet.PinU,Sheet.H*Sheet.PinZ),Depth+.05f));
    }

    // The shaft rises through the layers. Run string under the flanged heads.
    const float StringX=Pins.Last().X+.28f;
    for(const FVector3f& Pin:Pins)
    {
        auto Ring=[&](int I,float R,float X)
        {
            const float T=I*(2.f*PI/12);
            return FVector3f(X,Pin.Y+R*FMath::Cos(T),Pin.Z+R*FMath::Sin(T));
        };
        for(int I=0;I<12;++I)
        {
            auto Rim=[&](float R0,float X0,float R1,float X1,int Slot)
            {
                Poly({Ring(I,R0,X0),Ring(I+1,R0,X0),Ring(I+1,R1,X1),Ring(I,R1,X1)},Slot);
            };
            Rim(.49f,Pin.X,.49f,StringX,bPaperOnly?6:4);
            Rim(1.35f,StringX,1.28f,StringX+.22f,PinAndStringSlot);
            Rim(1.28f,StringX+.22f,.91f,StringX+.72f,PinAndStringSlot);
            Poly({Ring(I,.91f,StringX+.72f),Ring(I+1,.91f,StringX+.72f),
                  FVector3f(StringX+.9f,Pin.Y,Pin.Z)},PinAndStringSlot);
        }
        const FVector3f Glint(StringX+.89f,Pin.Y+.32f,Pin.Z+.37f);
        Poly({Glint+FVector3f(0,-.27f,0),Glint+FVector3f(0,.19f,-.16f),Glint+FVector3f(0,.22f,.28f)},0);
    }
    if(!bPaperOnly)Pins.Add(ChessPoint(PinY,PinZ,3.1f));
    for(auto Link:Ties)
    {
        FVector3f Start=Pins[Link.X],End=Pins[Link.Y];
        Start.X=StringX;
        if(Link.Y<Papers.Num())End.X=StringX;
        const FVector3f Span=End-Start;
        const FVector3f Offset=FVector3f(0,-Span.Z,Span.Y).GetSafeNormal()*.25f;
        auto Strand=[&](float T)
        {
            auto V=Start+Span*T;
            V.Z-=4*T*(1-T)*FMath::Abs(Span.Y)*.017f;
            return V;
        };
        for(int I=0;I<6;++I)
        {
            const auto From=Strand(I/6.f),To=Strand((I+1)/6.f);
            Poly({From-Offset,To-Offset,To+Offset,From+Offset},PinAndStringSlot);
        }
    }
    if(!bPaperOnly)
    {
        // One continuous paper UV across the print and unprinted margins.
        // UV1 carries the square chess diagram. Red marks the inked faces.
        const float Ys[]={-HalfWidth,-HalfBoard,0,HalfBoard,HalfWidth};
        const float Zs[]={-HalfHeight,-HalfBoard,0,HalfBoard,HalfHeight};
        auto Page=[&](int I,int J)
        {
            // Upper edge held against the board, lower corners curl out slightly.
            float Lift=J==0?(I==0?1.35f:I==4?.75f:.34f):J==1?.18f:J==2?.10f:0.f;
            return ChessPoint(Ys[I],Zs[J],2.55f+Lift);
        };
        auto PaperUV=[&](int I,int J){return FVector2f(.5f-Ys[I]/(2*HalfWidth),.5f-Zs[J]/(2*HalfHeight));};
        for(int I=0;I<4;++I)for(int J=0;J<4;++J)
        {
            Poly({Page(I,J),Page(I+1,J),Page(I+1,J+1),Page(I,J+1)},6,
                 {PaperUV(I,J),PaperUV(I+1,J),PaperUV(I+1,J+1),PaperUV(I,J+1)},
                 I>0 && I<3 && J>0 && J<3);
        }
        // Marker strokes in a 6 x 10 pen grid, with +V down. Keep the writing in the
        // static mesh so it follows the board, with no extra colliders or text actors.
        auto Letter=[&](char Glyph, float Weight, auto Point)
        {
            auto Pen=[&](TArray<FVector2f> PathPoints)
            {
                for(int K=1;K<PathPoints.Num();++K)
                {
                    const FVector2f Delta=(PathPoints[K]-PathPoints[K-1]).GetSafeNormal();
                    const FVector2f Across=FVector2f(-Delta.Y,Delta.X)*Weight*.5f;
                    const auto Start=PathPoints[K-1]-Delta*Weight*.31f;
                    const auto End=PathPoints[K]+Delta*Weight*.31f;
                    Poly({Point(Start-Across),Point(End-Across),Point(End+Across),Point(Start+Across)},PinAndStringSlot);
                }
            };
            switch(Glyph)
            {
            case '1': Pen({{.6f,2.6f},{3.5f,0},{3.4f,10}});Pen({{1,10},{6,10}});break;
            case '2': Pen({{0,2},{1,0.5f},{3,0},{5,.5f},{6,2},{5.7f,4},{0,10},{6,10}});break;
            case '3': Pen({{0,0},{6,0},{2,4.4f},{4.5f,4.5f},{6,6},{6,8},{4.5f,10},{1.5f,10},{0,8.5f}});break;
            case '4': Pen({{5,10},{5,0},{0,6.7f},{6.5f,6.7f}});break;
            case '5': Pen({{6,0},{.6f,0},{0,4.6f},{2,4},{4,4},{6,5.5f},{6,8},{4.5f,10},{1.5f,10},{0,8.7f}});break;
            case '6': Pen({{5,.1f},{3,.6f},{1,2.5f},{0,5},{0,8},{1.6f,10},{4.4f,10},{6,8.2f},{6,6},{4.5f,4.5f},{2,4.5f},{0,6}});break;
            case '7': Pen({{0,0},{6,0},{2,10}});break;
            case '8': Pen({{3,4.7f},{.5f,3},{.5f,1.5f},{2,0},{4,0},{5.5f,1.5f},{5.5f,3},{3,4.7f},{0,6.5f},{0,8.5f},{1.6f,10},{4.4f,10},{6,8.5f},{6,6.5f},{3,4.7f}});break;
            case 'a': Pen({{6,4.5f},{4,3},{1.8f,3},{0,5},{0,8},{1.5f,10},{4,10},{6,8}});Pen({{6,3},{6,10}});break;
            case 'b': Pen({{0,0},{0,10}});Pen({{0,5},{2,3},{4,3},{6,5},{6,8},{4,10},{2,10},{0,8.5f}});break;
            case 'c': Pen({{6,4.3f},{4,3},{2,3},{0,5},{0,8},{2,10},{4,10},{6,8.7f}});break;
            case 'd': Pen({{6,0},{6,10}});Pen({{6,5},{4,3},{2,3},{0,5},{0,8},{2,10},{4,10},{6,8.5f}});break;
            case 'e': Pen({{0,6.4f},{6,6.4f},{5.6f,4.5f},{4,3},{2,3},{0,5},{0,8},{2,10},{4,10},{6,9}});break;
            case 'f': Pen({{6,0},{4,0},{2.4f,1.5f},{2.4f,10}});Pen({{0,4.2f},{5.4f,4.2f}});break;
            case 'g': Pen({{5.9f,3.6f},{4,2.6f},{2,2.8f},{.3f,4.6f},{0,7},{1.2f,8.5f},{3.3f,8.6f},{5.8f,6.6f}});
                      Pen({{6,2.6f},{5.8f,9.5f},{5,11.6f},{3,12.6f},{1.2f,12.4f},{0,11.4f}});break;
            case 'h': Pen({{.3f,0},{0,10}});Pen({{0,6},{1.5f,4},{3.6f,3},{5.4f,3.5f},{6,5},{6,10}});break;
            case 'W': Pen({{0,0},{1.5f,10},{4.3f,4},{6.5f,10},{9,0}});break;
            case 'B': Pen({{0,10},{0,0},{4,0},{6,1.3f},{6,3},{4,4.7f},{0,4.7f}});
                      Pen({{4,4.7f},{6.5f,6},{6.5f,8.4f},{4.5f,10},{0,10}});break;
            case 'i': Pen({{1,3.4f},{1,10}});Pen({{1,0},{1,.5f}});break;
            case 't': Pen({{2,1},{2,9},{3,10},{5,9.6f}});Pen({{0,4},{5,4}});break;
            case 'l': Pen({{1,0},{1,9},{2,10}});break;
            case 'k': Pen({{0,0},{0,10}});Pen({{5.7f,3},{0,7},{2.4f,5.4f},{6,10}});break;
            case ':': Pen({{0,3},{0,3.7f}});Pen({{0,8.7f},{0,9.4f}});break;
            case '?': Pen({{0,2},{1,.5f},{3,0},{5,.5f},{6,2},{5.5f,4},{3,6},{3,7}});
                      Pen({{3,9.5f},{3,10}});break;
            }
        };

        // Black's perspective: h1 at top left. Place labels at the centres of the
        // squares, following the same slight lower-edge curl as the printed sheet.
        constexpr float Step=HalfBoard/4;
        for(int I=0;I<8;++I)
        {
            const float Centre=HalfBoard-(I+.5f)*Step;
            Letter("12345678"[I],1.45f,[&](FVector2f Q)
            {
                const float Z=Centre-(Q.Y-5)*.315f;
                const float Lift=Z>0?.10f*(1-Z/HalfBoard):.10f-.08f*Z/HalfBoard;
                return ChessPoint(HalfBoard+1.5f-(Q.X-3)*.31f,Z,2.61f+Lift);
            });
            Letter("hgfedcba"[I],1.4f,[&](FVector2f Q)
            {
                const float Drop=2.02f+(Q.Y-5)*.285f;
                const float Lift=.18f+.16f*Drop/(HalfHeight-HalfBoard);
                return ChessPoint(Centre-(Q.X-3)*.32f,-HalfBoard-Drop,2.61f+Lift);
            });
        }

        // Write directly on the exposed board above the key. Slight baseline
        // variations and a rightward slant give the two lines a marker finish.
        auto Note=[&](char Glyph,float U,float Z,float Size,float Weight)
        {
            Letter(Glyph,Weight,[&](FVector2f Q)
            {
                const float X=U+Size*(Q.X+.12f*(10-Q.Y));
                return Front({X,Z+X*.065f-Size*Q.Y},2.29f);
            });
        };
        auto Line=[&](const char* Label,const char* Move,float Top)
        {
            float U=-19.f;
            for(int I=0;Label[I];++I)
            {
                const char C=Label[I];
                Note(C,U,Top+.12f*FMath::Sin(2.f*I),.373f,1.22f);
                U+=C=='W'?4.3f:(C=='i'||C=='l')?1.52f:3.15f;
            }
            for(int I=0;Move[I];++I)
                Note(Move[I],-2.f+3.57f*I,Top+.3f+.11f*FMath::Sin(2.f*I),.426f,1.24f);
        };
        Line("White:","g1h1",157.f);
        Line("Black:","?",150.f);

        // Flanged thumbtacks in the paper margin, clear of the diagram.
        for(float Y:{-PinY,PinY})
        {
            auto Ring=[&](int I,float Radius,float X)
            {
                float T=I*(2.f*PI/16);
                return ChessPoint(Y+Radius*FMath::Cos(T),PinZ+Radius*FMath::Sin(T),X);
            };
            for(int I=0;I<16;++I)
            {
                auto Rim=[&](float R0,float X0,float R1,float X1,int Slot)
                {
                    Poly({Ring(I,R0,X0),Ring(I+1,R0,X0),Ring(I+1,R1,X1),Ring(I,R1,X1)},Slot);
                };
                Rim(1.32f,2.57f,1.15f,2.78f,PinAndStringSlot);
                Rim(1.15f,2.78f,1.04f,3.43f,PinAndStringSlot);
                Rim(1.04f,3.43f,.74f,3.72f,PinAndStringSlot);
                Poly({Ring(I,.74f,3.72f),Ring(I+1,.74f,3.72f),ChessPoint(Y,PinZ,3.78f)},PinAndStringSlot);
            }
        }
    }
    // Fast-build skips empty sections. Keep the existing board slot numbers stable on reload.
    for(auto Group:Groups)
    {
        if(D.GetNumPolygonGroupPolygons(Group)==0)
        {
            UE_LOG(LogTemp,Error,TEXT("%s has an empty paper material section %d"),*Name,Group.GetValue());
            bFailed=true;
            return nullptr;
        }
    }
    UStaticMesh::FBuildMeshDescriptionsParams Params;Params.bFastBuild=true;Params.bBuildSimpleCollision=false;Params.bAllowCpuAccess=true;
    if(!Mesh->BuildFromMeshDescriptions({&D},Params)){bFailed=true;return nullptr;}
    if(bNew)FAssetRegistryModule::AssetCreated(Mesh);
    bFailed|=!Save(Mesh);return Mesh;
}
static int32 GenerateStudyCompanion()
{
    bFailed=false;
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Gameplay/StudyWhiteboard/BP_StudyPaperBoard.BP_StudyPaperBoard"));
    if(!BP) return 1;
    TArray<UMaterialInterface*> Materials;
    for(const TCHAR* Name:{TEXT("M_NotesPaper"),TEXT("M_NotesAgedPaper"),TEXT("M_NotesTape"),TEXT("M_NotesSticky"),TEXT("M_NotesPrint"),TEXT("M_EvidenceBlackString"),TEXT("M_MarkerInk")})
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
    if(FParse::Param(FCommandLine::Get(),TEXT("NotesOnly")))
    {
        auto* Notes=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Gameplay/StudyWhiteboard/SM_WhiteboardChessNotes.SM_WhiteboardChessNotes"));
        if(!Notes || Notes->GetStaticMaterials().Num()!=9)return 1;
        // The generator appends the two evidence sheets after the seven board materials.
        TArray<UMaterialInterface*> Materials;
        for(int I=0;I<7;++I)Materials.Add(Notes->GetMaterial(I));
        return MobileWhiteboardNotes(Materials) && !bFailed ? 0 : 2;
    }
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
    auto* Black=WhiteboardMaterial(TEXT("M_EvidenceBlackString"),FLinearColor(.002f,.002f,.002f),0);
    auto* Chess=LoadObject<UMaterial>(nullptr,TEXT("/Game/Gameplay/StudyWhiteboard/M_ChessClue.M_ChessClue"));
    if(!Chess)return 3;
    for(auto* Mat:{Paper,Warm,Tape,Sticky,Print,Black})
        if(!Mat->TwoSided){Mat->TwoSided=true;Mat->PostEditChange();bFailed|=!Save(Mat);}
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
    Details->SetStaticMesh(MobileWhiteboardNotes({Paper,Warm,Tape,Sticky,Print,Black,Chess}));Details->OverrideMaterials.Reset();Details->SetCastShadow(false);
    if(auto* N=BP->SimpleConstructionScript->FindSCSNode(TEXT("PasswordText")))
    {
        auto* T=CastChecked<UTextRenderComponent>(N->ComponentTemplate);T->SetRelativeLocation(FVector(2.9,0,150));T->SetText(FText::GetEmpty());T->SetVisibility(false);T->SetHiddenInGame(true);
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
    return Compile(BP)&&Save(BP)&&!bFailed?0:2;
}
