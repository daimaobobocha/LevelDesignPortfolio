"""UE editor. Run after weed_model.py with -YardStage=<FBX directory>."""
import math
from pathlib import Path
import random
import sys
import unreal as u

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_layout import (BARRIER, END, PASS_FLAT, PASS_BLEND, WALK_LINK,
                         half_width, drive_width, walk_distance)

stage=Path(u.SystemLibrary.get_command_line().split('-YardStage=')[1].split()[0])
api=u.get_editor_subsystem(u.EditorActorSubsystem)
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
folder='/Game/Props/Yard'
label='Driveway - Tall weeds'
types=('Sedge','Rush','Reed')
maps=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
origin=u.Vector(BARRIER[0],0,100)
HISM=u.HierarchicalInstancedStaticMeshComponent


def in_link(x,y):
    return x<WALK_LINK+32 and BARRIER[1]<y<150


def driveway_fringe():
    # Independent seed keeps the original meadow unchanged. Stagger two bands
    # along each shoulder, following the flare where the drive meets the road.
    rng=random.Random(8524)
    patches={kind:[] for kind in types}
    for side in (-1,1):
        for offset,spacing,width,height in [(23,29,.60,.82),(58,41,.94,1.02)]:
            x=3420+42+rng.uniform(0,spacing)
            while x<END-64:
                margin=offset+rng.uniform(-7,7)
                # Keep the roots clear of the crossbeam ends and street lamps.
                if side<0:margin+=max(0,1-abs(x-BARRIER[0])/106)*22
                y=BARRIER[1]+side*(drive_width(x,side)+margin)
                w=width*rng.uniform(.84,1.13)
                h=height*(rng.uniform(.84,1.16)+.09*math.sin(x*.029+side))
                t=u.Transform(location=[x-origin.x,y,-1],scale=[w,w,h])
                t.rotation=u.Rotator(yaw=rng.uniform(-180,180)).quaternion()
                kind=rng.choices(types,[4,2,3])[0]
                if not in_link(x,y):patches[kind].append(t)
                x+=spacing*rng.uniform(.74,1.24)
    return patches


def field():
    rng=random.Random(35197)
    patches={kind:[] for kind in types}
    for i in range(3430,END-170,64):
        for j in range(-3380,3120,64):
            x=i+rng.uniform(-29,29)
            y=j+rng.uniform(-29,29)
            # Uneven field boundaries, short fringes along the gravel. Keep the
            # pedestrian path and its rounded end open, including beyond the gate.
            distance=min(x-3420,END-150-x,abs(y-BARRIER[1])-half_width(x),
                         walk_distance(x,y),y+3180+125*math.sin(x*.008),
                         2900-y+132*math.cos(x*.005))
            if distance<66:continue
            wave=(math.sin(x*.009+y*.003)+math.cos(y*.014-x*.003)
                  +math.sin(x*.018-y*.011))/3
            if rng.random()<.055-.05*wave:continue
            fringe=min(1,(distance-48)/145)
            w=min(distance/98,rng.uniform(.93,1.24))
            h=(.93+.2*wave+rng.uniform(-.14,.21))*(.48+.52*fringe)
            kind=rng.choices(types,[4,2+1.8*wave,3-2*wave])[0]
            # Preserve the random sequence outside the bypass. Pull only the
            # inner rows back, blending into the existing meadow over 4 m.
            if y>BARRIER[1]:
                shift=drive_width(x,1)-half_width(x)
                y+=shift*max(0,min(1,(480-distance)/400))
            transform=u.Transform(location=[x-origin.x,y,-1],scale=[w,w,h])
            transform.rotation=u.Rotator(yaw=rng.uniform(-180,180)).quaternion()
            if not in_link(x,y):patches[kind].append(transform)
    for kind,extra in driveway_fringe().items():
        patches[kind].extend(extra)
    return patches


def grass_boxes():
    """Solid field interiors plus angled strips that follow the gravel edge."""
    def rect(a,b,c,d):
        return ((a+b)/2,(c+d)/2,(b-a)/2,(d-c)/2,0.)
    end=END-155
    yield rect(3450,end,-3160,-960)
    yield rect(3450,end,244,2880)
    yield rect(WALK_LINK,end,-346,56)
    yield rect(4110,end,54,246)
    x,y,_=BARRIER
    turns=[x+sign*(PASS_FLAT+PASS_BLEND*i/4) for sign in (-1,1) for i in range(5)]
    for side in (-1,1):
        stations=[3450 if side<0 else WALK_LINK]
        if side>0:stations+=sorted(turns)
        stations+=[END-680,END-420,end]
        for a,b in zip(stations,stations[1:]):
            ya=y+side*(drive_width(a,side)+12)
            yb=y+side*(drive_width(b,side)+12)
            angle=math.atan2(yb-ya,b-a)
            # The inner face follows the verge, including the rounded entries.
            yield ((a+b)/2-side*105*math.sin(angle),
                   (ya+yb)/2+side*105*math.cos(angle),
                   math.hypot(b-a,yb-ya)/2+3,105,math.degrees(angle))


def grass_collision(bp,boxes=grass_boxes,anchor=origin):
    sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    handles=sub.k2_gather_subobject_data_for_blueprint(bp)
    def obj(h):return lib.get_object_for_blueprint(lib.get_data(h),bp)
    root=next(h for h in handles if type(obj(h))==u.SceneComponent)
    existing={obj(h).get_name().split('_GEN_VARIABLE')[0]:h for h in handles
              if isinstance(obj(h),u.BoxComponent)}
    for i,(x,y,ex,ey,yaw) in enumerate(boxes()):
        name='GrassBlock%02d'%i
        h=existing.get(name)
        if h is None:
            h,error=sub.add_new_subobject(u.AddNewSubobjectParams(
                parent_handle=root,new_class=u.BoxComponent,blueprint_context=bp))
            assert lib.is_handle_valid(h),str(error)
            assert sub.rename_subobject(h,u.Text(name))
        c=obj(h)
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_editor_property('relative_location',u.Vector(x-anchor.x,y-anchor.y,145))
        c.set_editor_property('relative_rotation',u.Rotator(yaw=yaw))
        c.set_box_extent(u.Vector(ex,ey,160),False)
        c.set_editor_property('hidden_in_game',True)
        c.set_editor_property('generate_overlap_events',False)
        c.set_editor_property('can_ever_affect_navigation',False)
        c.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)

        c.set_collision_response_to_all_channels(u.CollisionResponseType.ECR_IGNORE)
        c.set_collision_response_to_channel(u.CollisionChannel.ECC_PAWN,u.CollisionResponseType.ECR_BLOCK)
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    assert assets.save_loaded_asset(bp,False)


def mesh(kind):
    name='SM_Weeds_'+kind
    config=u.FbxImportUI()
    config.automated_import_should_detect_type=False
    config.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    config.import_mesh=True
    config.import_as_skeletal=False
    config.import_materials=False
    config.import_textures=False
    data=config.static_mesh_import_data
    data.combine_meshes=True
    data.auto_generate_collision=False
    data.generate_lightmap_u_vs=False
    data.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    data.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=u.AssetImportTask()
    for key,value in dict(filename=str(stage/(name+'.fbx')),destination_path=folder,
                          destination_name=name,factory=u.FbxFactory(),options=config,
                          automated=True,replace_existing=True,replace_existing_settings=True,
                          save=False).items():
        task.set_editor_property(key,value)
    tools.import_asset_tasks([task])
    sm=assets.load_asset(folder+'/'+name)
    assert sm and 110<sm.get_bounding_box().max.z<225,name
    sm.set_material(0,assets.load_asset(folder+'/M_YardPaint'))
    assert assets.save_loaded_asset(sm,False)
    return sm


def field_class(meshes,name='BP_DrivewayWeeds',boxes=grass_boxes,anchor=origin):
    if assets.does_asset_exist(folder+'/'+name):
        grass_collision(assets.load_asset(folder+'/'+name),boxes,anchor)
        return assets.load_blueprint_class(folder+'/'+name)
    factory=u.BlueprintFactory()
    factory.set_editor_property('parent_class',u.Actor)
    bp=tools.create_asset(name,folder,u.Blueprint,factory)
    sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    def obj(handle):
        return lib.get_object_for_blueprint(lib.get_data(handle),bp)
    root=next(h for h in sub.k2_gather_subobject_data_for_blueprint(bp)
              if isinstance(obj(h),u.SceneComponent))
    obj(root).set_mobility(u.ComponentMobility.STATIC)
    for kind,sm in meshes.items():
        h,error=sub.add_new_subobject(u.AddNewSubobjectParams(
            parent_handle=root,new_class=HISM,blueprint_context=bp))
        assert lib.is_handle_valid(h),str(error)
        assert sub.rename_subobject(h,u.Text(kind))
        c=obj(h)
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_static_mesh(sm)
        c.set_collision_profile_name('NoCollision')
        for prop in ('cast_shadow','generate_overlap_events','can_ever_affect_navigation',
                     'affect_distance_field_lighting'):
            c.set_editor_property(prop,False)
    grass_collision(bp,boxes,anchor)
    return assets.load_blueprint_class(folder+'/'+name)


def check(actor,patches,box_layout=grass_boxes,anchor=origin):
    boxes=actor.get_components_by_class(u.BoxComponent)
    assert len(boxes)==len(list(box_layout())),len(boxes)
    for c in boxes:
        assert c.get_collision_enabled()==u.CollisionEnabled.QUERY_ONLY
        assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)==u.CollisionResponseType.ECR_BLOCK
        assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY)==u.CollisionResponseType.ECR_IGNORE
    groups=actor.get_components_by_class(HISM)
    assert len(groups)==len(types)
    for c in groups:
        kind=c.static_mesh.get_name().split('_')[-1]
        assert c.get_instance_count()==len(patches[kind]),(kind,c.get_instance_count())
        assert str(c.get_collision_profile_name())=='NoCollision'
        for i in (0,len(patches[kind])//2,len(patches[kind])-1):
            expected=patches[kind][i].translation+anchor
            actual=c.get_instance_transform(i,True)
            assert (actual.translation-expected).length()<.1
            assert abs(actual.rotation.x)+abs(actual.rotation.y)<.001


def install(layout_only=False):
    patches=field()
    u.log('WIN clumps '+str({k:len(v) for k,v in patches.items()}))
    if layout_only:
        assert assets.does_asset_exist(folder+'/BP_DrivewayWeeds')
        cls=field_class({})
    else:
        material=assets.load_asset(folder+'/M_YardPaint')
        material.set_editor_property('used_with_instanced_static_meshes',True)
        assert assets.save_loaded_asset(material,False)
        cls=field_class({k:mesh(k) for k in types})
    assert cls
    for level in maps:
        w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
        assert w
        old=[a for a in api.get_all_level_actors() if a.get_class()==cls]
        assert len(old)<=1
        actor=old[0] if old else api.spawn_actor_from_class(cls,origin)
        actor.modify()
        actor.set_actor_label(label)
        actor.set_folder_path('Exterior/Road')
        for c in actor.get_components_by_class(HISM):
            c.modify()
            c.clear_instances()
            c.add_instances(patches[c.static_mesh.get_name().split('_')[-1]],False,False,False)
        check(actor,patches)
        assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/'+level)
    for level in maps:
        assert u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
        actor,=[a for a in api.get_all_level_actors() if a.get_class()==cls]
        check(actor,patches)
        u.log('WIN tall weeds verified '+level)


if __name__=='__main__':
    install()
