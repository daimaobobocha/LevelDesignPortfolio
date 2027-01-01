static void SetEnemyStepRange(USoundAttenuation* Att)
{
    auto& S=Att->Attenuation;
    S.bAttenuate=true; S.bSpatialize=true; S.AttenuationShape=EAttenuationShape::Sphere;
    // Foot-to-ear height is already about 1.6 m. Keep the last few metres audible as an approach.
    S.AttenuationShapeExtents=FVector(160,0,0); S.FalloffDistance=2150;
    S.DistanceAlgorithm=EAttenuationDistanceModel::NaturalSound;
    S.dBAttenuationAtMax=-24.f;
    S.FalloffMode=ENaturalSoundFalloffMode::Silent;
    S.bEnableOcclusion=true; S.OcclusionTraceChannel=ECC_Visibility;
    S.OcclusionVolumeAttenuation=.85f; S.OcclusionLowPassFilterFrequency=5500; S.OcclusionInterpolationTime=.15f;
}

// Remove the legacy AI timer and reveal calls. Only animation contacts emit steps.
static bool RemoveSyntheticSteps(UBlueprint* Enemy)
{
    UEdGraphNode* Check=nullptr;
    UK2Node_CallFunction* Land=nullptr;
    for(UEdGraph* G:Enemy->UbergraphPages) for(UEdGraphNode* N:G->Nodes)
    {
        if(N->NodeComment==TEXT("ObserveFootsteps_v1"))Check=N;
        auto* Call=Cast<UK2Node_CallFunction>(N);
        if(!Call || Call->GetFunctionName()!=TEXT("PlayEnemyFootstep"))continue;
        auto* Then=Pin(Call,TEXT("then"));
        if(Then->LinkedTo.Num()!=1)continue;
        auto* Set=Cast<UK2Node_VariableSet>(Then->LinkedTo[0]->GetOwningNode());
        if(Set && Set->VariableReference.GetMemberName()==TEXT("bSpawnWarningPending"))Land=Call;
    }
    if(!Check && !Land)return true;
    if(!Check || !Land)return false;
    auto Source=[](UEdGraphNode* Node,const TCHAR* Name)->UEdGraphPin*
    {
        auto* P=Node ? Node->FindPin(Name) : nullptr;
        return P && P->LinkedTo.Num()==1 ? P->LinkedTo[0] : nullptr;
    };
    auto Owner=[&](UEdGraphNode* Node,const TCHAR* Name)->UEdGraphNode*
    {
        auto* P=Source(Node,Name);
        return P ? P->GetOwningNode() : nullptr;
    };
    auto* AI=Source(Check,TEXT("execute"));
    auto* Next=Source(Check,TEXT("else"));
    auto* Shift=Cast<UK2Node_CallFunction>(Owner(Check,TEXT("then")));
    auto* Prev=Source(Land,TEXT("execute"));
    auto* Reveal=Source(Land,TEXT("then"));
    if(!AI || !Next || !Prev || !Reveal || !Shift || Shift->GetFunctionName()!=TEXT("PlayEnemyFootstep")
        || Source(Shift,TEXT("then"))!=Next)return false;
    auto* Observe=Owner(Check,TEXT("Condition"));
    auto* Foot=Owner(Shift,TEXT("FootBone"));
    auto* Left=Owner(Foot,TEXT("bPickA"));
    TArray<UEdGraphNode*> Old={Check,Shift,Land,Observe,Owner(Observe,TEXT("A")),Foot,Left,Owner(Left,TEXT("A"))};
    if(Old.Contains(nullptr))return false;
    for(auto* Node:Old)FBlueprintEditorUtils::RemoveNode(Enemy,Node,true);
    Link(AI,Next);
    Link(Prev,Reveal);
    return true;
}


static int32 BuildEnemyFootsteps(bool RefreshSteps=false)
{
    auto* Enemy=LoadObject<UBlueprint>(nullptr,TEXT("/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2"));if(!Enemy)return 1;
    auto* Left=LoadObject<USoundBase>(nullptr,TEXT("/Game/SFX/EnemyFootsteps/S_EnemyStepLeft.S_EnemyStepLeft"));
    auto* Right=LoadObject<USoundBase>(nullptr,TEXT("/Game/SFX/EnemyFootsteps/S_EnemyStepRight.S_EnemyStepRight"));if(!Left||!Right)return 2;
    const TCHAR* AttPath=TEXT("/Game/SFX/EnemyFootsteps/SA_EnemyFootsteps");
    auto* Att=LoadObject<USoundAttenuation>(nullptr,TEXT("/Game/SFX/EnemyFootsteps/SA_EnemyFootsteps.SA_EnemyFootsteps"),nullptr,LOAD_NoWarn);
    if(!Att){Att=NewObject<USoundAttenuation>(CreatePackage(AttPath),TEXT("SA_EnemyFootsteps"),RF_Public|RF_Standalone);FAssetRegistryModule::AssetCreated(Att);}
    SetEnemyStepRange(Att);
    Var(Enemy,TEXT("EnemyFootstepVolume"),UEdGraphSchema_K2::PC_Real,TEXT("1.25"));
    Var(Enemy,TEXT("LastEnemyFootstepTime"),UEdGraphSchema_K2::PC_Real,TEXT("-10"));
    Var(Enemy,TEXT("LastEnemyFootstepBone"),UEdGraphSchema_K2::PC_Name,TEXT("None"));
    UEdGraph* G=nullptr;for(UEdGraph* F:Enemy->FunctionGraphs)if(F->GetName()==TEXT("PlayEnemyFootstep"))G=F;
    if(!G || RefreshSteps)
    {
        G=MenuFunction(Enemy,TEXT("PlayEnemyFootstep"));FGraph B{Enemy,G};
        if(!B.Entry()->FindPin(TEXT("FootBone")))
        {
            FEdGraphPinType Name;Name.PinCategory=UEdGraphSchema_K2::PC_Name;B.Entry()->CreateUserDefinedPin(TEXT("FootBone"),Name,EGPD_Output);
        }
        FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Enemy);if(!Compile(Enemy))return 4;
        auto* Velocity=B.Call(AActor::StaticClass(),TEXT("GetVelocity"),0,300);
        auto* Speed=B.Call(UKismetMathLibrary::StaticClass(),TEXT("VSizeXY"),220,300);Wire(Velocity,TEXT("ReturnValue"),Speed,TEXT("A"));
        auto* Moving=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),450,300);Wire(Speed,TEXT("ReturnValue"),Moving,TEXT("A"));Value(Moving,TEXT("B"),TEXT("20"));
        auto* Movement=B.Get(TEXT("CharacterMovement"),0,500);
        auto* Ground=B.Call(UCharacterMovementComponent::StaticClass(),TEXT("IsMovingOnGround"),250,500);Wire(Movement,TEXT("CharacterMovement"),Ground,TEXT("self"));
        auto* Health=B.Get(TEXT("Health"),0,700);auto* Alive=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),250,700);Wire(Health,TEXT("Health"),Alive,TEXT("A"));Value(Alive,TEXT("B"),TEXT("0"));
        auto* Time=B.Call(UKismetSystemLibrary::StaticClass(),TEXT("GetGameTimeInSeconds"),0,900);
        auto* Last=B.Get(TEXT("LastEnemyFootstepTime"),0,1100);
        auto* Since=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Subtract_DoubleDouble"),250,900);Wire(Time,TEXT("ReturnValue"),Since,TEXT("A"));Wire(Last,TEXT("LastEnemyFootstepTime"),Since,TEXT("B"));
        auto* Ready=B.Call(UKismetMathLibrary::StaticClass(),TEXT("Greater_DoubleDouble"),480,900);Wire(Since,TEXT("ReturnValue"),Ready,TEXT("A"));Value(Ready,TEXT("B"),TEXT("0.18"));
        UEdGraphPin* Conditions=Pin(Moving,TEXT("ReturnValue"));int I=0;
        for(auto* Node:{Ground,Alive,Ready}){auto* And=B.Call(UKismetMathLibrary::StaticClass(),TEXT("BooleanAND"),750+220*I,350+100*I);Link(Conditions,Pin(And,TEXT("A")));Wire(Node,TEXT("ReturnValue"),And,TEXT("B"));Conditions=Pin(And,TEXT("ReturnValue"));++I;}
        auto* Gate=B.Branch(1400,0);Exec(B.Entry(),Gate);Link(Conditions,Pin(Gate,TEXT("Condition")));
        auto* Stamp=B.Set(TEXT("LastEnemyFootstepTime"),1660,0);Wire(Time,TEXT("ReturnValue"),Stamp,TEXT("LastEnemyFootstepTime"));Exec(Gate,Stamp);
        auto* Bone=B.Set(TEXT("LastEnemyFootstepBone"),1900,0);Wire(B.Entry(),TEXT("FootBone"),Bone,TEXT("LastEnemyFootstepBone"));Exec(Stamp,Bone);
        auto* IsLeft=B.Call(UKismetMathLibrary::StaticClass(),TEXT("EqualEqual_NameName"),1500,800);Wire(B.Entry(),TEXT("FootBone"),IsLeft,TEXT("A"));Value(IsLeft,TEXT("B"),TEXT("foot_l"));
        auto* Select=B.Call(UKismetMathLibrary::StaticClass(),TEXT("SelectObject"),1750,700);Schema()->TrySetDefaultObject(*Pin(Select,TEXT("A")),Left);Schema()->TrySetDefaultObject(*Pin(Select,TEXT("B")),Right);Wire(IsLeft,TEXT("ReturnValue"),Select,TEXT("bSelectA"));
        auto* Sound=PureCast(B,USoundBase::StaticClass(),Pin(Select,TEXT("ReturnValue")),2000,700);
        auto* Mesh=B.Get(TEXT("Mesh"),2000,1000);auto* Volume=B.Get(TEXT("EnemyFootstepVolume"),2200,1100);
        auto* Pitch=B.Call(UKismetMathLibrary::StaticClass(),TEXT("RandomFloatInRange"),2200,1300);Value(Pitch,TEXT("Min"),TEXT("0.96"));Value(Pitch,TEXT("Max"),TEXT("1.04"));
        auto* Play=B.Call(UGameplayStatics::StaticClass(),TEXT("SpawnSoundAttached"),2500,0);Exec(Bone,Play);
        Link(Sound->GetCastResultPin(),Pin(Play,TEXT("Sound")));Wire(Mesh,TEXT("Mesh"),Play,TEXT("AttachToComponent"));Wire(B.Entry(),TEXT("FootBone"),Play,TEXT("AttachPointName"));
        Wire(Volume,TEXT("EnemyFootstepVolume"),Play,TEXT("VolumeMultiplier"));Wire(Pitch,TEXT("ReturnValue"),Play,TEXT("PitchMultiplier"));
        Value(Play,TEXT("bStopWhenAttachedToDestroyed"),TEXT("true"));Value(Play,TEXT("bAutoDestroy"),TEXT("true"));Schema()->TrySetDefaultObject(*Pin(Play,TEXT("AttenuationSettings")),Att);
        Play->NodeComment=TEXT("Enemy foot contact: positional one-shot, stops with owner; never a walking loop");
    }
    if(!RemoveSyntheticSteps(Enemy))return 8;
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Enemy);if(!Compile(Enemy))return 5;
    auto* GainProperty=FindFProperty<FDoubleProperty>(Enemy->GeneratedClass,TEXT("EnemyFootstepVolume"));
    if(!GainProperty)return 9;
    GainProperty->SetPropertyValue_InContainer(Enemy->GeneratedClass->GetDefaultObject(),1.25);
    if(!Save(Att)||!Save(Enemy))return 5;
    if(RefreshSteps)return 0;
    auto* Notify=Blueprint(TEXT("BP_AN_EnemyFootstep"),UAnimNotify::StaticClass(),false,TEXT("/Game/Gameplay/EnemyFootsteps/"));
    Var(Notify,TEXT("FootBone"),UEdGraphSchema_K2::PC_Name,TEXT("foot_l"));FBlueprintEditorUtils::SetBlueprintOnlyEditableFlag(Notify,TEXT("FootBone"),false);
    auto* Receive=Function(Notify,TEXT("Received_Notify"),UAnimNotify::StaticClass()->FindFunctionByName(TEXT("Received_Notify")));
    if(!Compile(Notify))return 6;
    FGraph N{Notify,Receive};
    auto* Owner=N.Call(UActorComponent::StaticClass(),TEXT("GetOwner"),0,250);Wire(N.Entry(),TEXT("MeshComp"),Owner,TEXT("self"));
    auto* EnemyCast=PureCast(N,Enemy->GeneratedClass,Pin(Owner,TEXT("ReturnValue")),260,250);
    auto* Valid=N.Call(UKismetSystemLibrary::StaticClass(),TEXT("IsValid"),520,250);Link(EnemyCast->GetCastResultPin(),Pin(Valid,TEXT("Object")));
    auto* Gate=N.Branch(750,0);Exec(N.Entry(),Gate);Wire(Valid,TEXT("ReturnValue"),Gate,TEXT("Condition"));
    auto* Call=N.Call(Enemy->GeneratedClass,TEXT("PlayEnemyFootstep"),1000,0);Exec(Gate,Call);Link(EnemyCast->GetCastResultPin(),Pin(Call,TEXT("self")));
    auto* Bone=N.Get(TEXT("FootBone"),750,450);Wire(Bone,TEXT("FootBone"),Call,TEXT("FootBone"));
    for(UEdGraphNode* Node:Receive->Nodes)if(auto* Result=Cast<UK2Node_FunctionResult>(Node))
    {
        Result->NodePosX=1350;Value(Result,TEXT("ReturnValue"),TEXT("true"));Exec(Call,Result);Wire(Gate,TEXT("else"),Result,TEXT("execute"));break;
    }
    FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Notify);if(!Compile(Notify)||!Save(Notify))return 7;
    UE_LOG(LogTemp,Display,TEXT("ENEMY_FOOTSTEPS Blueprint function + owner-filtered animation notify generated"));return bFailed?8:0;
}

static int32 BindEnemyFootstepAnimation()
{
    UObject* Old=LoadObject<UObject>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run.BS_Idle_Walk_Run"));
    UObject* New=LoadObject<UObject>(nullptr,TEXT("/Game/Gameplay/EnemyFootsteps/BS_EnemyFootsteps.BS_EnemyFootsteps"));
    auto* BP=LoadObject<UBlueprint>(nullptr,TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Enemy.ABP_Enemy"));if(!Old||!New||!BP)return 1;
    int Count=0;
    TFunction<void(UStruct*,void*)> Replace=[&](UStruct* Type,void* Data)
    {
        for(TFieldIterator<FProperty> It(Type);It;++It)
        {
            auto* P=*It;void* Value=P->ContainerPtrToValuePtr<void>(Data);
            if(auto* O=CastField<FObjectPropertyBase>(P))
            {
                if(O->GetObjectPropertyValue(Value)==Old){O->SetObjectPropertyValue(Value,New);++Count;}
                else if(O->GetObjectPropertyValue(Value)==New)++Count;
            }
            else if(auto* S=CastField<FStructProperty>(P))Replace(S->Struct,Value);
        }
    };
    TArray<UEdGraph*> Graphs;BP->GetAllGraphs(Graphs);for(auto* G:Graphs)for(UEdGraphNode* N:G->Nodes)
    {
        Replace(N->GetClass(),N);
        for(UEdGraphPin* P:N->Pins)if(P->DefaultObject==Old){Schema()->TrySetDefaultObject(*P,New);++Count;}
    }
    if(Count<1)return 2;FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);if(!Compile(BP)||!Save(BP))return 3;
    UE_LOG(LogTemp,Display,TEXT("ENEMY_FOOTSTEPS bound %d enemy locomotion references"),Count);return 0;
}
