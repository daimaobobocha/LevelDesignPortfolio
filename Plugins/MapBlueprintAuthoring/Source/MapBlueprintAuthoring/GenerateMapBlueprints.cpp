// EDITOR-ONLY authoring. All generated gameplay nodes call stock Engine/UMG APIs.
#include "CoreMinimal.h"
#include "Brushes/SlateColorBrush.h"
#include "Animation/AnimNotifies/AnimNotify.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundAttenuation.h"
#include "Kismet/KismetArrayLibrary.h"
#include "K2Node_CallArrayFunction.h"
#include "Kismet/KismetStringLibrary.h"
#include "Kismet/KismetTextLibrary.h"
#include "EdGraphUtilities.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshAttributes.h"
#include "MeshDescription.h"
#include "Components/SpotLightComponent.h"
#include "Components/AudioComponent.h"
#include "Materials/MaterialExpressionConstant.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "K2Node_CustomEvent.h"
#include "K2Node_Message.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionConstant3Vector.h"
#include "Camera/PlayerCameraManager.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "K2Node_Self.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Blueprint/WidgetTree.h"
#include "Blueprint/WidgetBlueprintGeneratedClass.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Blueprint/UserWidget.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/CapsuleComponent.h"
#include "Components/Image.h"
#include "Components/WidgetComponent.h"
#include "Engine/PointLight.h"
#include "Components/ScaleBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/TextRenderComponent.h"
#include "Components/WidgetSwitcher.h"
#include "EdGraph/EdGraph.h"
#include "EdGraphSchema_K2.h"
#include "Engine/Blueprint.h"
#include "Engine/SCS_Node.h"
#include "Engine/SimpleConstructionScript.h"
#include "Engine/Level.h"
#include "Engine/Texture2D.h"
#include "Factories/TextureFactory.h"
#include "FileHelpers.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "K2Node_CallFunction.h"
#include "K2Node_ComponentBoundEvent.h"
#include "K2Node_Event.h"
#include "K2Node_FunctionEntry.h"
#include "K2Node_FunctionResult.h"
#include "K2Node_IfThenElse.h"
#include "K2Node_InputKey.h"
#include "K2Node_VariableGet.h"
#include "K2Node_VariableSet.h"
#include "K2Node_DynamicCast.h"
#include "K2Node_MacroInstance.h"
#include "K2Node_GetArrayItem.h"
#include "K2Node_MakeArray.h"
#include "UObject/UnrealType.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetInputLibrary.h"
#include "Kismet/KismetMathLibrary.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "KismetCompiler.h"
#include "Nodes/K2Node_CreateWidget.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/SavePackage.h"
#include "WidgetBlueprint.h"

namespace MapAuthoring
{
static bool bFailed = false;
static const UEdGraphSchema_K2* Schema() { return GetDefault<UEdGraphSchema_K2>(); }
static UEdGraphPin* Pin(UEdGraphNode* Node, const TCHAR* Name)
{
    UEdGraphPin* P = Node->FindPin(FName(Name));
    if (!P)
    {
        FString Names;
        for (UEdGraphPin* Existing : Node->Pins) Names += Existing->PinName.ToString() + TEXT(" ");
        UE_LOG(LogTemp, Fatal, TEXT("Missing pin %s on %s; available: %s"), Name, *Node->GetName(), *Names);
    }
    return P;
}
static void Link(UEdGraphPin* A, UEdGraphPin* B)
{
    if (!Schema()->TryCreateConnection(A, B))
    {
        UE_LOG(LogTemp, Error, TEXT("Cannot connect %s.%s -> %s.%s"), *A->GetOwningNode()->GetName(), *A->PinName.ToString(), *B->GetOwningNode()->GetName(), *B->PinName.ToString());
        bFailed = true;
    }
}
static void Wire(UEdGraphNode* A, const TCHAR* AP, UEdGraphNode* B, const TCHAR* BP) { Link(Pin(A,AP), Pin(B,BP)); }
static void Exec(UEdGraphNode* A, UEdGraphNode* B) { Wire(A,TEXT("then"),B,TEXT("execute")); }
static void Value(UEdGraphNode* N, const TCHAR* P, const FString& V) { Schema()->TrySetDefaultValue(*Pin(N,P),V); }

struct FGraph
{
    UBlueprint* BP;
    UEdGraph* Graph;
    template<class T> T* Add(int X, int Y)
    {
        T* N = NewObject<T>(Graph);
        Graph->AddNode(N,false,false); N->CreateNewGuid(); N->NodePosX=X; N->NodePosY=Y;
        return N;
    }
    UK2Node_CallFunction* Call(UClass* Class, const TCHAR* Name, int X, int Y)
    {
        UFunction* F = Class->FindFunctionByName(Name);
        checkf(F, TEXT("Missing engine function %s::%s"), *Class->GetName(), Name);
        auto* N=Add<UK2Node_CallFunction>(X,Y); N->SetFromFunction(F); N->AllocateDefaultPins(); return N;
    }
    UK2Node_CallFunction* SelfCall(const TCHAR* Name,int X,int Y)
    {
        auto* N=Add<UK2Node_CallFunction>(X,Y); N->FunctionReference.SetSelfMember(Name); N->AllocateDefaultPins(); return N;
    }
    UK2Node_VariableGet* Get(const TCHAR* Name,int X,int Y,UClass* Owner=nullptr)
    {
        auto* N=Add<UK2Node_VariableGet>(X,Y);
        if (Owner) N->VariableReference.SetExternalMember(Name,Owner); else N->VariableReference.SetSelfMember(Name);
        N->AllocateDefaultPins(); return N;
    }
    UK2Node_VariableSet* Set(const TCHAR* Name,int X,int Y,UClass* Owner=nullptr)
    {
        auto* N=Add<UK2Node_VariableSet>(X,Y);
        if (Owner) N->VariableReference.SetExternalMember(Name,Owner); else N->VariableReference.SetSelfMember(Name);
        N->AllocateDefaultPins(); return N;
    }
    UK2Node_IfThenElse* Branch(int X,int Y) { auto* N=Add<UK2Node_IfThenElse>(X,Y); N->AllocateDefaultPins(); return N; }
    UK2Node_Event* Event(UClass* Class,const TCHAR* Name,int X,int Y)
    {
        auto* N=Add<UK2Node_Event>(X,Y); N->EventReference.SetExternalMember(Name,Class); N->bOverrideFunction=true; N->AllocateDefaultPins(); return N;
    }
    UK2Node_FunctionEntry* Entry()
    {
        for (UEdGraphNode* N:Graph->Nodes) if (auto* E=Cast<UK2Node_FunctionEntry>(N)) return E;
        return nullptr;
    }
};

static UEdGraph* Function(UBlueprint* BP,const TCHAR* Name,UFunction* Signature=nullptr)
{
    UEdGraph* G=FBlueprintEditorUtils::CreateNewGraph(BP,Name,UEdGraph::StaticClass(),UEdGraphSchema_K2::StaticClass());
    FBlueprintEditorUtils::AddFunctionGraph<UClass>(BP,G,Signature==nullptr,Signature ? Signature->GetOwnerClass() : nullptr);
    FGraph B{BP,G}; if(!Signature && B.Entry()) B.Entry()->AddExtraFlags(FUNC_Public|FUNC_BlueprintCallable);
    return G;
}
static UEdGraph* Events(UBlueprint* BP)
{
    UEdGraph* G=FBlueprintEditorUtils::CreateNewGraph(BP,TEXT("EventGraph"),UEdGraph::StaticClass(),UEdGraphSchema_K2::StaticClass());
    FBlueprintEditorUtils::AddUbergraphPage(BP,G); return G;
}
static void Var(UBlueprint* BP,const TCHAR* Name,const FName Category,const FString& Default,UObject* Type=nullptr)
{
    if(FBlueprintEditorUtils::FindNewVariableIndex(BP,Name)!=INDEX_NONE) return;
    FEdGraphPinType P; P.PinCategory=Category; P.PinSubCategoryObject=Type;
    if(Category==UEdGraphSchema_K2::PC_Real) P.PinSubCategory=UEdGraphSchema_K2::PC_Double;
    FBlueprintEditorUtils::AddMemberVariable(BP,Name,P,Default);
}
static bool Compile(UBlueprint* BP)
{
    FCompilerResultsLog Log;
    FKismetEditorUtilities::CompileBlueprint(BP,EBlueprintCompileOptions::SkipGarbageCollection,&Log);
    UE_LOG(LogTemp,Display,TEXT("MAP_COMPILE %s errors=%d warnings=%d"),*BP->GetName(),Log.NumErrors,Log.NumWarnings);
    bFailed |= Log.NumErrors>0 || BP->Status==BS_Error;
    return !bFailed;
}
static bool Save(UObject* Asset)
{
    UPackage* P=Asset->GetOutermost(); P->MarkPackageDirty();
    FSavePackageArgs Args; Args.TopLevelFlags=RF_Public|RF_Standalone; Args.SaveFlags=SAVE_NoError;
    const FString Filename=FPackageName::LongPackageNameToFilename(P->GetName(),FPackageName::GetAssetPackageExtension());
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(Filename),true);
    const bool Saved=UPackage::SavePackage(P,Asset,*Filename,Args);
    if(!Saved) UE_LOG(LogTemp,Error,TEXT("MAP_SAVE failed: %s"),*Filename);
    return Saved;
}
static UBlueprint* Blueprint(const TCHAR* Name,UClass* Parent,bool bWidget,const TCHAR* Folder=TEXT("/Game/UI/Map/"))
{
    const FString Path=FString(Folder)+Name;
    UPackage* Package=CreatePackage(*Path);
    if(UBlueprint* Existing=LoadObject<UBlueprint>(nullptr,*(Path+TEXT(".")+Name)))
    {
        // Only assets created by this authoring tool are rebuilt here.
        TArray<UEdGraph*> Old; Existing->GetAllGraphs(Old);
        for(UEdGraph* G:Old) G->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
        Existing->UbergraphPages.Reset(); Existing->FunctionGraphs.Reset();
        return Existing;
    }
    UBlueprint* BP=FKismetEditorUtilities::CreateBlueprint(Parent,Package,Name,BPTYPE_Normal,
        bWidget ? UWidgetBlueprint::StaticClass() : UBlueprint::StaticClass(),
        bWidget ? UWidgetBlueprintGeneratedClass::StaticClass() : UBlueprintGeneratedClass::StaticClass());
    FAssetRegistryModule::AssetCreated(BP); return BP;
}
static UTexture2D* Texture(const TCHAR* AssetName,const FString& File)
{
    const FString Path=FString(TEXT("/Game/UI/Map/"))+AssetName;
    // Exploration no longer references full-floor images. Load their existing
    // packages explicitly before overwriting; an unloaded package cannot save.
    auto* Existing=LoadObject<UTexture2D>(nullptr,*(Path+TEXT(".")+AssetName),nullptr,LOAD_NoWarn);
    UPackage* P=Existing?Existing->GetOutermost():CreatePackage(*Path);
    P->FullyLoad();
    TArray<uint8> Data; check(FFileHelper::LoadFileToArray(Data,*File));
    UTextureFactory* Factory=NewObject<UTextureFactory>(); Factory->SuppressImportOverwriteDialog();
    const uint8* Start=Data.GetData();
    UTexture2D* T=CastChecked<UTexture2D>(Factory->FactoryCreateBinary(UTexture2D::StaticClass(),P,AssetName,RF_Public|RF_Standalone,nullptr,TEXT("png"),Start,Start+Data.Num(),GWarn));
    T->LODGroup=TEXTUREGROUP_UI; T->CompressionSettings=TC_EditorIcon; T->MipGenSettings=TMGS_NoMipmaps; T->NeverStream=true; T->SRGB=true;
    T->UpdateResource(); FAssetRegistryModule::AssetCreated(T); bFailed |= !Save(T); return T;
}
static UCanvasPanelSlot* Place(UCanvasPanel* Canvas,UWidget* Widget,float X,float Y,float W,float H)
{
    auto* S=Canvas->AddChildToCanvas(Widget); S->SetPosition(FVector2D(X,Y)); S->SetSize(FVector2D(W,H)); return S;
}
static UTextBlock* Text(UWidgetTree* Tree,const TCHAR* Name,const FString& Value,int Size,FLinearColor Color=FLinearColor(0.8,0.88,0.9,1))
{
    auto* T=Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(),Name); T->SetText(FText::FromString(Value));
    T->SetFont(FSlateFontInfo(LoadObject<UObject>(nullptr,TEXT("/Engine/EngineFonts/Roboto.Roboto")),Size,TEXT("Regular"))); T->SetColorAndOpacity(FSlateColor(Color)); T->SetVisibility(ESlateVisibility::HitTestInvisible); return T;
}
static UButton* Button(UWidgetTree* Tree,const TCHAR* Name,const FString& Label)
{
    auto* B=Tree->ConstructWidget<UButton>(UButton::StaticClass(),Name); B->bIsVariable=true;
    B->IsFocusable=false; B->SetBackgroundColor(FLinearColor(0.12,0.21,0.26,1));
    UTextBlock* T=Text(Tree,*FString::Printf(TEXT("%s_Label"),Name),Label,20); T->SetJustification(ETextJustify::Center); B->AddChild(T); return B;
}

static void WidgetLayout(UWidgetBlueprint* BP,UTexture2D* Floor1,UTexture2D* Floor2,const TSharedPtr<FJsonObject>& Layout)
{
    if(BP->WidgetTree) BP->WidgetTree->Rename(nullptr,GetTransientPackage(),REN_DontCreateRedirectors|REN_NonTransactional);
    auto* Tree=NewObject<UWidgetTree>(BP,TEXT("WidgetTree"),RF_Transactional); BP->WidgetTree=Tree;
    auto* Root=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Root")); Tree->RootWidget=Root;
    auto* BG=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("Backdrop")); BG->SetBrushColor(FLinearColor(0.009,0.015,0.021,1));
    auto* BGSlot=Place(Root,BG,0,0,0,0); BGSlot->SetAnchors(FAnchors(0,0,1,1)); BGSlot->SetOffsets(FMargin(0));
    auto* Scale=Tree->ConstructWidget<UScaleBox>(UScaleBox::StaticClass(),TEXT("ResponsiveScale")); Scale->SetStretch(EStretch::ScaleToFit);
    auto* ScaleSlot=Place(Root,Scale,0,0,0,0); ScaleSlot->SetAnchors(FAnchors(0,0,1,1)); ScaleSlot->SetOffsets(FMargin(0));
    auto* Frame=Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass(),TEXT("Frame")); Frame->SetWidthOverride(1440); Frame->SetHeightOverride(980); Scale->AddChild(Frame);
    auto* Canvas=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("Layout")); Frame->AddChild(Canvas);
    Place(Canvas,Text(Tree,TEXT("Eyebrow"),TEXT("RESIDENCE / FLOOR PLAN"),17,FLinearColor(0.3,0.66,0.62,1)),70,48,650,30);
    Place(Canvas,Text(Tree,TEXT("Title"),TEXT("HOUSE MAP"),48),70,82,700,70);
    Place(Canvas,Text(Tree,TEXT("Paused"),TEXT("GAME PAUSED"),16,FLinearColor(0.3,0.8,0.7,1)),1160,70,230,30);
    auto* FloorTitle=Text(Tree,TEXT("FloorTitle"),TEXT("1F"),38); FloorTitle->bIsVariable=true; Place(Canvas,FloorTitle,70,205,280,60);
    Place(Canvas,Button(Tree,TEXT("Floor1Button"),TEXT("1F   FIRST FLOOR")),70,295,260,70);
    Place(Canvas,Button(Tree,TEXT("Floor2Button"),TEXT("2F   SECOND FLOOR")),70,385,260,70);
    auto* YourFloor=Text(Tree,TEXT("YourFloor"),TEXT("YOUR FLOOR: 1F"),18,FLinearColor(0.3,0.8,0.7,1)); YourFloor->bIsVariable=true; Place(Canvas,YourFloor,70,495,300,40);
    Place(Canvas,Text(Tree,TEXT("Description"),TEXT("Explore both levels.\n\nYour marker appears\non your current floor."),19,FLinearColor(0.45,0.58,0.63,1)),70,565,300,220);
    auto* Switch=Tree->ConstructWidget<UWidgetSwitcher>(UWidgetSwitcher::StaticClass(),TEXT("FloorSwitcher")); Switch->bIsVariable=true; Place(Canvas,Switch,370,155,696,780);
    const auto& Floors=Layout->GetArrayField(TEXT("floors"));
    for(int Floor=0;Floor<2;++Floor)
    {
        auto* Layer=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),*FString::Printf(TEXT("Floor%dLayer"),Floor+1)); Switch->AddChild(Layer);
        auto* Map=Tree->ConstructWidget<UImage>(UImage::StaticClass(),*FString::Printf(TEXT("Floor%dImage"),Floor+1)); Map->SetBrushFromTexture(Floor==0?Floor1:Floor2); Map->SetVisibility(ESlateVisibility::HitTestInvisible); Place(Layer,Map,0,0,696,780);
        int Index=0;
        for(const auto& Item:Floors[Floor]->AsObject()->GetArrayField(TEXT("rooms")))
        {
            auto Room=Item->AsObject(); const FString Name=Room->GetStringField(TEXT("name"));
            const float X=(2250-Room->GetNumberField(TEXT("x")))*0.24f;
            const float Y=(1800-Room->GetNumberField(TEXT("y")))*0.24f;
            auto* Label=Text(Tree,*FString::Printf(TEXT("RoomLabel_%d_%02d"),Floor+1,++Index),Name,13,FLinearColor(0.6,0.75,0.79,1));
            Label->SetJustification(ETextJustify::Center); Place(Layer,Label,X-55,Y-12,110,28);
            if(Name==TEXT("GALLERY") && Room->GetNumberField(TEXT("x"))<0) Label->SetRenderTransformAngle(-90);
        }
    }
    auto* Marker=Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(),TEXT("PlayerMarker")); Marker->bIsVariable=true;
    Marker->SetVisibility(ESlateVisibility::HitTestInvisible); Place(Canvas,Marker,370,155,1,1)->SetZOrder(10);
    auto* Dot=Tree->ConstructWidget<UBorder>(UBorder::StaticClass(),TEXT("PlayerDot")); Dot->SetBrushColor(FLinearColor(0.06,1,0.65,1)); Dot->SetRenderTransformAngle(45); Place(Marker,Dot,-7,-7,14,14);
    Place(Marker,Text(Tree,TEXT("YouLabel"),TEXT("YOU"),15,FLinearColor(0.06,1,0.65,1)),16,-13,80,28);
    Place(Canvas,Text(Tree,TEXT("Legend"),TEXT("LEGEND\n\nWALL SECTION\n\nOPENINGS / DOORS\n\nSTAIRS\n\nYOU"),17,FLinearColor(0.5,0.65,0.7,1)),1125,260,280,310);
    Place(Canvas,Text(Tree,TEXT("MapNotes"),TEXT("M / ESC\nCLOSE MAP\n\nSelect 1F or 2F\nto change floors."),18,FLinearColor(0.45,0.58,0.63,1)),1125,640,250,150);
    Place(Canvas,Button(Tree,TEXT("CloseButton"),TEXT("M   CLOSE")),1125,850,240,70);
}

static void CloseFunction(UWidgetBlueprint* BP,UEdGraph* Graph)
{
    FGraph B{BP,Graph}; auto* E=B.Entry();
    auto* PC=B.Call(UUserWidget::StaticClass(),TEXT("GetOwningPlayer"),0,200);
    auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),260,0); Value(Pause,TEXT("bPaused"),TEXT("false")); Exec(E,Pause);
    auto* Remove=B.Call(UWidget::StaticClass(),TEXT("RemoveFromParent"),520,0); Exec(Pause,Remove);
    auto* Mode=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_GameOnly"),780,0); Exec(Remove,Mode); Wire(PC,TEXT("ReturnValue"),Mode,TEXT("PlayerController")); Value(Mode,TEXT("bFlushInput"),TEXT("true"));
    auto* Cursor=B.Set(TEXT("bShowMouseCursor"),1080,0,APlayerController::StaticClass()); Exec(Mode,Cursor); Wire(PC,TEXT("ReturnValue"),Cursor,TEXT("self")); Value(Cursor,TEXT("bShowMouseCursor"),TEXT("false"));
}

static void ShowFloor(UWidgetBlueprint* BP,UEdGraph* Graph,bool Second)
{
    FGraph B{BP,Graph};
    auto* Sw=B.Get(TEXT("FloorSwitcher"),0,180);
    auto* Set=B.Call(UWidgetSwitcher::StaticClass(),TEXT("SetActiveWidgetIndex"),260,0); Exec(B.Entry(),Set); Wire(Sw,TEXT("FloorSwitcher"),Set,TEXT("self")); Value(Set,TEXT("Index"),Second?TEXT("1"):TEXT("0"));
    auto* Title=B.Get(TEXT("FloorTitle"),300,180);
    auto* SetTitle=B.Call(UTextBlock::StaticClass(),TEXT("SetText"),560,0); Exec(Set,SetTitle); Wire(Title,TEXT("FloorTitle"),SetTitle,TEXT("self")); Pin(SetTitle,TEXT("InText"))->DefaultTextValue=FText::FromString(Second?TEXT("2F / UPPER"):TEXT("1F / GROUND"));
    auto* Floor=B.Get(TEXT("bPlayerOnSecondFloor"),600,230);
    auto* Branch=B.Branch(860,0); Exec(SetTitle,Branch); Wire(Floor,TEXT("bPlayerOnSecondFloor"),Branch,TEXT("Condition"));
    auto* Marker=B.Get(TEXT("PlayerMarker"),900,230);
    for(int i=0;i<2;++i)
    {
        bool bOnSecond=(i==0);
        auto* Vis=B.Call(UWidget::StaticClass(),TEXT("SetVisibility"),1140,i*180);
        Wire(Branch,i==0?TEXT("then"):TEXT("else"),Vis,TEXT("execute")); Wire(Marker,TEXT("PlayerMarker"),Vis,TEXT("self"));
        Value(Vis,TEXT("InVisibility"),bOnSecond==Second?TEXT("HitTestInvisible"):TEXT("Hidden"));
    }
}

static void RefreshFunction(UWidgetBlueprint* BP,UEdGraph* Graph)
{
    FGraph B{BP,Graph};
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerCharacter"),0,250);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),260,250); Wire(Player,TEXT("ReturnValue"),Valid,TEXT("Object"));
    auto* ValidBranch=B.Branch(260,0); Exec(B.Entry(),ValidBranch); Wire(Valid,TEXT("ReturnValue"),ValidBranch,TEXT("Condition"));
    auto* Location=B.Call(AActor::StaticClass(),TEXT("K2_GetActorLocation"),300,450); Wire(Player,TEXT("ReturnValue"),Location,TEXT("self"));
    auto* XYZ=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BreakVector"),560,450); Wire(Location,TEXT("ReturnValue"),XYZ,TEXT("InVec"));
    auto* MaxX=B.Get(TEXT("MapMaxX"),560,700); auto* MaxY=B.Get(TEXT("MapMaxY"),560,850); auto* Scale=B.Get(TEXT("MapScale"),850,900);
    auto* DX=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),850,400); Wire(MaxX,TEXT("MapMaxX"),DX,TEXT("A")); Wire(XYZ,TEXT("X"),DX,TEXT("B"));
    auto* DY=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),850,600); Wire(MaxY,TEXT("MapMaxY"),DY,TEXT("A")); Wire(XYZ,TEXT("Y"),DY,TEXT("B"));
    auto* SX=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Multiply_DoubleDouble"),1100,400); Wire(DX,TEXT("ReturnValue"),SX,TEXT("A")); Wire(Scale,TEXT("MapScale"),SX,TEXT("B"));
    auto* SY=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Multiply_DoubleDouble"),1100,600); Wire(DY,TEXT("ReturnValue"),SY,TEXT("A")); Wire(Scale,TEXT("MapScale"),SY,TEXT("B"));
    auto* XY=B.Call(UKismetMathLibrary::StaticClass(),TEXT("MakeVector2D"),1350,450); Wire(SX,TEXT("ReturnValue"),XY,TEXT("X")); Wire(SY,TEXT("ReturnValue"),XY,TEXT("Y"));
    auto* Marker=B.Get(TEXT("PlayerMarker"),1300,200);
    auto* Position=B.Call(UWidget::StaticClass(),TEXT("SetRenderTranslation"),1580,0); Wire(ValidBranch,TEXT("then"),Position,TEXT("execute")); Wire(Marker,TEXT("PlayerMarker"),Position,TEXT("self")); Wire(XY,TEXT("ReturnValue"),Position,TEXT("Translation"));
    auto* Capsule=B.Get(TEXT("CapsuleComponent"),300,1100,ACharacter::StaticClass()); Wire(Player,TEXT("ReturnValue"),Capsule,TEXT("self"));
    auto* HH=B.Call(UCapsuleComponent::StaticClass(),TEXT("GetScaledCapsuleHalfHeight"),570,1100); Wire(Capsule,TEXT("CapsuleComponent"),HH,TEXT("self"));
    auto* Feet=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),850,1100); Wire(XYZ,TEXT("Z"),Feet,TEXT("A")); Wire(HH,TEXT("ReturnValue"),Feet,TEXT("B"));
    auto* FloorZ=B.Get(TEXT("UpperFloorStartZ"),850,1300);
    auto* Above=B.Call(UKismetMathLibrary::StaticClass(),TEXT("GreaterEqual_DoubleDouble"),1120,1100); Wire(Feet,TEXT("ReturnValue"),Above,TEXT("A")); Wire(FloorZ,TEXT("UpperFloorStartZ"),Above,TEXT("B"));
    auto* SetFloor=B.Set(TEXT("bPlayerOnSecondFloor"),1870,0); Exec(Position,SetFloor); Wire(Above,TEXT("ReturnValue"),SetFloor,TEXT("bPlayerOnSecondFloor"));
    auto* Branch=B.Branch(2130,0); Exec(SetFloor,Branch); Wire(Above,TEXT("ReturnValue"),Branch,TEXT("Condition"));
    for(int i=0;i<2;++i)
    {
        auto* Call=B.SelfCall(i==0?TEXT("ShowSecondFloor"):TEXT("ShowFirstFloor"),2400,i*260); Wire(Branch,i==0?TEXT("then"):TEXT("else"),Call,TEXT("execute"));
        auto* Title=B.Get(TEXT("YourFloor"),2400,i*260+130);
        auto* Label=B.Call(UTextBlock::StaticClass(),TEXT("SetText"),2670,i*260); Exec(Call,Label); Wire(Title,TEXT("YourFloor"),Label,TEXT("self")); Pin(Label,TEXT("InText"))->DefaultTextValue=FText::FromString(i==0?TEXT("YOUR FLOOR: 2F"):TEXT("YOUR FLOOR: 1F"));
    }
}

static void WidgetEvents(UWidgetBlueprint* BP,UEdGraph* Graph,UEdGraph* KeyGraph)
{
    FGraph B{BP,Graph}; auto* Construct=B.Event(UUserWidget::StaticClass(),TEXT("Construct"),0,0);
    auto* Refresh=B.SelfCall(TEXT("RefreshMap"),300,0); Exec(Construct,Refresh);
    const TCHAR* Names[]={TEXT("Floor1Button"),TEXT("Floor2Button"),TEXT("CloseButton")};
    const TCHAR* Calls[]={TEXT("ShowFirstFloor"),TEXT("ShowSecondFloor"),TEXT("CloseMap")};
    for(int i=0;i<3;++i)
    {
        auto* Event=B.Add<UK2Node_ComponentBoundEvent>(0,350+i*230);
        Event->InitializeComponentBoundEventParams(FindFProperty<FObjectProperty>(BP->SkeletonGeneratedClass,Names[i]),FindFProperty<FMulticastDelegateProperty>(UButton::StaticClass(),TEXT("OnClicked")));
        Event->AllocateDefaultPins(); auto* Call=B.SelfCall(Calls[i],500,350+i*230); Exec(Event,Call);
    }
    FGraph K{BP,KeyGraph};
    UK2Node_FunctionResult* Result=nullptr;
    for(UEdGraphNode* N:KeyGraph->Nodes) if(auto* R=Cast<UK2Node_FunctionResult>(N)) Result=R;
    check(Result); Result->NodePosX=1300;
    auto* Key=K.Call(UKismetInputLibrary::StaticClass(),TEXT("GetKey"),0,250); Wire(K.Entry(),TEXT("InKeyEvent"),Key,TEXT("Input"));
    auto* M=K.Call(UKismetInputLibrary::StaticClass(),TEXT("EqualEqual_KeyKey"),300,200); Wire(Key,TEXT("ReturnValue"),M,TEXT("A")); Value(M,TEXT("B"),TEXT("M"));
    auto* Escape=K.Call(UKismetInputLibrary::StaticClass(),TEXT("EqualEqual_KeyKey"),300,400); Wire(Key,TEXT("ReturnValue"),Escape,TEXT("A")); Value(Escape,TEXT("B"),TEXT("Escape"));
    auto* Or=K.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanOR"),550,250); Wire(M,TEXT("ReturnValue"),Or,TEXT("A")); Wire(Escape,TEXT("ReturnValue"),Or,TEXT("B"));
    auto* Branch=K.Branch(760,0); Exec(K.Entry(),Branch); Wire(Or,TEXT("ReturnValue"),Branch,TEXT("Condition"));
    auto* Close=K.SelfCall(TEXT("CloseMap"),1020,0); Wire(Branch,TEXT("then"),Close,TEXT("execute")); Exec(Close,Result); Wire(Branch,TEXT("else"),Result,TEXT("execute"));
    auto* Handled=K.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("Handled"),1050,250); Wire(Handled,TEXT("ReturnValue"),Result,TEXT("ReturnValue"));
}

static UBlueprint* InputBlueprint(UWidgetBlueprint* Widget)
{
    auto* BP=Blueprint(TEXT("BP_FullMapInput"),AActor::StaticClass(),false);
    Var(BP,TEXT("MapWidget"),UEdGraphSchema_K2::PC_Object,TEXT(""),Widget->GeneratedClass);
    auto* Toggle=Function(BP,TEXT("ToggleMap")); auto* Graph=Events(BP); Compile(BP);
    FGraph E{BP,Graph};
    auto* Begin=E.Event(AActor::StaticClass(),TEXT("ReceiveBeginPlay"),0,0);
    auto* PC=E.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),0,200);
    auto* Enable=E.Call(AActor::StaticClass(),TEXT("EnableInput"),300,0); Exec(Begin,Enable); Wire(PC,TEXT("ReturnValue"),Enable,TEXT("PlayerController"));
    auto* Input=E.Add<UK2Node_InputKey>(0,500); Input->InputKey=EKeys::M; Input->bExecuteWhenPaused=true; Input->bConsumeInput=true; Input->AllocateDefaultPins();
    auto* CallToggle=E.SelfCall(TEXT("ToggleMap"),300,500); Link(Input->GetPressedPin(),Pin(CallToggle,TEXT("execute")));
    FGraph B{BP,Toggle};
    auto* Ref=B.Get(TEXT("MapWidget"),0,240);
    auto* Valid=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),250,240); Wire(Ref,TEXT("MapWidget"),Valid,TEXT("Object"));
    auto* Check=B.Branch(250,0); Exec(B.Entry(),Check); Wire(Valid,TEXT("ReturnValue"),Check,TEXT("Condition"));
    auto* InView=B.Call(UUserWidget::StaticClass(),TEXT("IsInViewport"),500,200); Wire(Ref,TEXT("MapWidget"),InView,TEXT("self"));
    auto* ViewCheck=B.Branch(760,0); Wire(Check,TEXT("then"),ViewCheck,TEXT("execute")); Wire(InView,TEXT("ReturnValue"),ViewCheck,TEXT("Condition"));
    auto* Close=B.Call(Widget->GeneratedClass,TEXT("CloseMap"),1030,-200); Wire(ViewCheck,TEXT("then"),Close,TEXT("execute")); Wire(Ref,TEXT("MapWidget"),Close,TEXT("self"));
    // Do not open over another pause menu and accidentally unpause it when closing.
    auto* Paused=B.Call(UGameplayStatics::StaticClass(),TEXT("IsGamePaused"),750,500);
    auto* CanOpen=B.Branch(1040,350); Wire(Check,TEXT("else"),CanOpen,TEXT("execute")); Wire(ViewCheck,TEXT("else"),CanOpen,TEXT("execute")); Wire(Paused,TEXT("ReturnValue"),CanOpen,TEXT("Condition"));
    auto* Player=B.Call(UGameplayStatics::StaticClass(),TEXT("GetPlayerController"),1050,700);
    auto* Create=B.Add<UK2Node_CreateWidget>(1320,350); Create->AllocateDefaultPins();
    Schema()->TrySetDefaultObject(*Create->GetClassPin(),Widget->GeneratedClass); Create->PinDefaultValueChanged(Create->GetClassPin());
    Wire(CanOpen,TEXT("else"),Create,TEXT("execute")); Link(Pin(Player,TEXT("ReturnValue")),Create->GetOwningPlayerPin());
    auto* SetRef=B.Set(TEXT("MapWidget"),1660,350); Exec(Create,SetRef); Link(Create->GetResultPin(),Pin(SetRef,TEXT("MapWidget")));
    auto* Add=B.Call(UUserWidget::StaticClass(),TEXT("AddToViewport"),1920,350); Exec(SetRef,Add); Link(Create->GetResultPin(),Pin(Add,TEXT("self"))); Value(Add,TEXT("ZOrder"),TEXT("100"));
    auto* Pause=B.Call(UGameplayStatics::StaticClass(),TEXT("SetGamePaused"),2200,350); Exec(Add,Pause); Value(Pause,TEXT("bPaused"),TEXT("true"));
    auto* Mode=B.Call(UWidgetBlueprintLibrary::StaticClass(),TEXT("SetInputMode_UIOnlyEx"),2500,350); Exec(Pause,Mode); Wire(Player,TEXT("ReturnValue"),Mode,TEXT("PlayerController")); Link(Create->GetResultPin(),Pin(Mode,TEXT("InWidgetToFocus"))); Value(Mode,TEXT("bFlushInput"),TEXT("true"));
    auto* Cursor=B.Set(TEXT("bShowMouseCursor"),2850,350,APlayerController::StaticClass()); Exec(Mode,Cursor); Wire(Player,TEXT("ReturnValue"),Cursor,TEXT("self")); Value(Cursor,TEXT("bShowMouseCursor"),TEXT("true"));
    Compile(BP); return BP;
}
#include "GenerateExploredMap.inl"
#include "MapKnowledge.inl"
#include "FixMapProjection.inl"
#include "GenerateDoorTextPrompt.inl"
#include "GenerateDoorHandleReveal.inl"
#include "GenerateKeyNames.inl"
static UClass* ItemAimClass()
{
    return FindObjectChecked<UClass>(nullptr,TEXT("/Script/RE01.ItemAim"));
}
#include "GenerateKeyPrompt.inl"
#include "GenerateFlashlightPickup.inl"
#include "GenerateKeyVisual.inl"
#include "GenerateGameMenus.inl"
#include "PasswordSubmit.inl"
#include "GenerateCodeSafe.inl"
#include "GenerateStudyWhiteboard.inl"
#include "GenerateMobileWhiteboard.inl"
#include "GenerateElectricalBox.inl"
#include "GenerateElectricalBoxInteraction.inl"
#include "GenerateSafeKeyAndToolbox.inl"
#include "GenerateToolboxInteraction.inl"
#include "GenerateFenceCover.inl"
#include "GenerateDeathCheckpoint.inl"
#include "GenerateCheckpointTriggers.inl"
#include "GenerateDeathShortcut.inl"
#include "InspectEnemyPatrol.inl"
#include "GenerateKitchenPatrol.inl"
#include "GenerateChaseDespawn.inl"
#include "GenerateSofaDetour.inl"
#include "GenerateEnemyFootsteps.inl"
#include "GenerateChaseAudio.inl"
#include "GenerateEscapeDoors.inl"
#include "GenerateEnemyContactDeath.inl"
#include "GenerateChaseTuning.inl"
#include "GenerateThreatWarning.inl"
#include "GenerateBathroomExitEncounter.inl"
#include "GenerateCurtainPrompt.inl"
#include "GenerateStudyComputer.inl"
#include "GenerateFusePower.inl"
#include "GenerateStudyLogin.inl"
#include "GenerateStudyPower.inl"
#include "GenerateInteractionKey.inl"
}

int32 GenerateInteractionKey() { return MapAuthoring::BuildInteractionKey(); }
int32 GenerateFusePower() { return MapAuthoring::BuildFusePower(); }
int32 GenerateStudyLogin() { return MapAuthoring::BuildStudyLogin(); }
int32 UpdatePasswordWidgets()
{
    using namespace MapAuthoring;
    auto* Login=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/Props/StudyPC/WBP_StudyLogin.WBP_StudyLogin"));
    auto* Safe=LoadObject<UWidgetBlueprint>(nullptr,TEXT("/Game/UI/CodeSafe/WBP_CodeSafe.WBP_CodeSafe"));
    if(!Login || !Safe || !BindEnterFeedback(Login,true) || !BindEnterFeedback(Safe,false))return 1;
    StudyLoginLayout(Login);
    return Compile(Login) && Save(Login) && Save(Safe) ? 0 : 2;
}
int32 GenerateStudyPower() { return MapAuthoring::BuildStudyPower(); }
int32 GenerateStudyComputerInteraction() { return MapAuthoring::BuildStudyComputerInteraction(); }

int32 FixMapProjection()
{
    return MapAuthoring::FixProjection();
}

int32 GenerateDeathCheckpoint() { return MapAuthoring::BuildDeathCheckpoint(); }
int32 GenerateCheckpointTriggers() { return MapAuthoring::BuildCheckpointTriggers(); }
int32 GenerateDeathShortcut() { return MapAuthoring::BuildDeathShortcut(); }
int32 InspectEnemyPatrol() { return MapAuthoring::InspectEnemyPatrol(); }
int32 GenerateKitchenPatrol() { return MapAuthoring::BuildKitchenPatrol(); }
int32 GenerateChaseDespawn() { return MapAuthoring::BuildChaseDespawn(); }
int32 GenerateChaseAudio() { return MapAuthoring::BuildChaseAudio(); }
int32 GenerateBalconyPassage() { return MapAuthoring::BuildBalconyPassage(); }
int32 GenerateEscapeDoors() { return MapAuthoring::BuildEscapeDoors(); }
int32 GenerateEnemyContactDeath() { return MapAuthoring::BuildEnemyContactDeath(); }
int32 GenerateChaseTuning() { return MapAuthoring::BuildChaseTuning(); }
int32 GenerateThreatWarning(bool ManagerOnly) { return MapAuthoring::BuildThreatWarning(ManagerOnly); }
int32 GenerateBathroomExitEncounter() { return MapAuthoring::BuildBathroomExitEncounter(); }
int32 GenerateCurtainPrompt() { return MapAuthoring::BuildCurtainPrompt(); }
int32 GenerateSofaDetour() { return MapAuthoring::BuildSofaDetour(); }
int32 GenerateEnemyFootsteps() { return MapAuthoring::BuildEnemyFootsteps(); }
int32 RefreshThreatSteps() { return MapAuthoring::BuildEnemyFootsteps(true); }
int32 BindEnemyFootstepAnimation() { return MapAuthoring::BindEnemyFootstepAnimation(); }
int32 GenerateGameMenus()
{
    return MapAuthoring::GenerateMenus();
}

int32 GenerateDoorTextPrompts()
{
    return MapAuthoring::GenerateDoorTextPrompts();
}

int32 GenerateKeyPrompt() { return MapAuthoring::GenerateKeyPrompt(); }

int32 UpdateItemAim()
{
    using namespace MapAuthoring;
    for (const TCHAR* Path : {TEXT("/Game/Actors/BP_Key"),TEXT("/Game/Actors/BP_FlashLight"),
        TEXT("/Game/Props/StudyPC/BP_StudyComputer"),TEXT("/Game/Props/Toolbox/BP_Toolbox"),
        TEXT("/Game/Gameplay/CodeSafe/BP_CodeSafe"),TEXT("/Game/Props/ElectricalBox/BP_ElectricalBox"),
        TEXT("/Game/Props/Yard/BP_FenceCover")})
    {
        auto* BP=LoadObject<UBlueprint>(nullptr,Path);
        if (!BP) return 1;
        int32 Count=0;
        bool Changed=false;
        for (UEdGraph* G:BP->FunctionGraphs)
        {
            for (UEdGraphNode* Node:G->Nodes)
            {
                auto* Call=Cast<UK2Node_CallFunction>(Node);
                if (!Call) continue;
                FName Name=Call->FunctionReference.GetMemberName();
                if (Name==TEXT("TraceItem"))
                {
                    if (auto* Old=Call->FindPin(TEXT("bIgnoreSelf")))
                    {
                        Call->RemovePin(Old);
                        Changed=true;
                    }
                    ++Count;
                    continue;
                }
                if (Name!=TEXT("LineTraceSingle")) continue;
                UE_LOG(LogTemp,Display,TEXT("ITEM %s %s"),Path,*G->GetName());
                if (auto* Old=Call->FindPin(TEXT("bIgnoreSelf"))) Old->DefaultValue=Old->AutogeneratedDefaultValue;
                Call->SetFromFunction(ItemAimClass()->FindFunctionByName(TEXT("TraceItem")));
                Call->ReconstructNode();
                for (FName Input:{FName("Start"),FName("End"),FName("ActorsToIgnore"),FName("OutHit"),FName("execute"),FName("then")})
                    if (!Call->FindPin(Input) || Call->FindPin(Input)->LinkedTo.IsEmpty()) return 2;
                Changed=true;
                ++Count;
            }
        }
        if (!Count) return 3;
        if (Changed && (!Compile(BP) || !Save(BP))) return 4;
    }
    return 0;
}
int32 GenerateDoorHandleReveal() { return MapAuthoring::BuildDoorHandleReveal(); }
int32 GenerateKeyNames() { return MapAuthoring::BuildKeyNames(); }
int32 GenerateMapKnowledge() { return MapAuthoring::BuildMapKnowledge(); }
int32 GuardMapDoors()
{
    auto* Doors=LoadObject<UBlueprint>(nullptr,TEXT("/Game/UI/Map/BP_MapDoorSide.BP_MapDoorSide"));
    return Doors && MapAuthoring::GuardDoorKnowledge(Doors) && MapAuthoring::Compile(Doors) && MapAuthoring::Save(Doors) ? 0 : 1;
}
int32 GenerateKeyInteraction() { return MapAuthoring::GenerateKeyInteraction(); }
int32 GenerateFlashlightPickup() { return MapAuthoring::GenerateFlashlightPickup(); }
int32 GenerateKeyVisual() { return MapAuthoring::GenerateKeyVisual(); }
int32 GenerateCodeSafe() { return MapAuthoring::GenerateCodeSafe(); }
int32 GenerateStudyWhiteboard() { return MapAuthoring::GenerateStudyWhiteboard(); }
int32 GenerateMobileWhiteboard() { return MapAuthoring::GenerateMobileWhiteboard(); }
int32 GenerateStudyCompanion() { return MapAuthoring::GenerateStudyCompanion(); }
int32 GenerateElectricalBox() { return MapAuthoring::GenerateElectricalBox(); }
int32 GenerateElectricalBoxInteraction() { return MapAuthoring::GenerateElectricalBoxInteraction(); }
int32 GenerateSafeKeyAndToolbox() { return MapAuthoring::GenerateSafeKeyAndToolbox(); }
int32 GenerateToolboxInteraction() { return MapAuthoring::GenerateToolboxInteraction(); }
int32 GenerateFenceCover() { return MapAuthoring::GenerateFenceCover(); }

int32 GenerateExploredMap()
{
    return MapAuthoring::GenerateExploration();
}

int32 GenerateMapBlueprints()
{
    using namespace MapAuthoring;
    const FString Dir=FPaths::ProjectDir()/TEXT("Tools/MapAuthoring/Generated");
    FString Json; check(FFileHelper::LoadFileToString(Json,*(Dir/TEXT("map_layout.json"))));
    TSharedPtr<FJsonObject> Layout; check(FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json),Layout));
    UTexture2D* T1=Texture(TEXT("T_MapFloor1"),Dir/TEXT("Floor1.png"));
    UTexture2D* T2=Texture(TEXT("T_MapFloor2"),Dir/TEXT("Floor2.png"));
    auto* BP=CastChecked<UWidgetBlueprint>(Blueprint(TEXT("WBP_FullMap"),UUserWidget::StaticClass(),true));
    WidgetLayout(BP,T1,T2,Layout);
    Var(BP,TEXT("bPlayerOnSecondFloor"),UEdGraphSchema_K2::PC_Boolean,TEXT("false"));
    Var(BP,TEXT("MapMaxX"),UEdGraphSchema_K2::PC_Real,TEXT("2250"));
    Var(BP,TEXT("MapMaxY"),UEdGraphSchema_K2::PC_Real,TEXT("1800"));
    Var(BP,TEXT("MapScale"),UEdGraphSchema_K2::PC_Real,TEXT("0.24"));
    Var(BP,TEXT("UpperFloorStartZ"),UEdGraphSchema_K2::PC_Real,TEXT("490"));
    auto* Close=Function(BP,TEXT("CloseMap")); auto* First=Function(BP,TEXT("ShowFirstFloor")); auto* Second=Function(BP,TEXT("ShowSecondFloor")); auto* Refresh=Function(BP,TEXT("RefreshMap"));
    auto* Key=Function(BP,TEXT("OnKeyDown"),UUserWidget::StaticClass()->FindFunctionByName(TEXT("OnKeyDown"))); auto* Graph=Events(BP);
    if(!Compile(BP)) return 2;
    CloseFunction(BP,Close); ShowFloor(BP,First,false); ShowFloor(BP,Second,true); RefreshFunction(BP,Refresh); WidgetEvents(BP,Graph,Key);
    if(!Compile(BP)) return 3;
    BP->GeneratedClass->GetDefaultObject<UUserWidget>()->SetIsFocusable(true);
    auto* Input=InputBlueprint(BP);
    if(bFailed) return 4;
    if(!Save(BP) || !Save(Input)) return 5;
    UWorld* World=UEditorLoadingAndSavingUtils::LoadMap(TEXT("/Game/LVL_LevelBuild"));
    if(!World) return 6;
    bool Found=false;
    for(AActor* A:World->PersistentLevel->Actors) if(A && A->IsA(Input->GeneratedClass)) Found=true;
    if(!Found)
    {
        FActorSpawnParameters Spawn; Spawn.OverrideLevel=World->PersistentLevel;
        AActor* A=World->SpawnActor<AActor>(Input->GeneratedClass,FVector(0,0,1200),FRotator::ZeroRotator,Spawn);
        if(!A) return 7;
        A->SetActorLabel(TEXT("Full Map - M key"));
        World->MarkPackageDirty();
        if(!UEditorLoadingAndSavingUtils::SaveMap(World,TEXT("/Game/LVL_LevelBuild"))) return 8;
    }
    UE_LOG(LogTemp,Display,TEXT("MAP_GENERATED: WBP_FullMap + BP_FullMapInput, pure Blueprint runtime, placed in LVL_LevelBuild."));
    return 0;
}
