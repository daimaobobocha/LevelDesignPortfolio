"""UE editor: place the opening cruiser after crown_victoria.py. Supply -YardStage=<folder>."""
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_layout import CAR

assets=u.EditorAssetLibrary
api=u.get_editor_subsystem(u.EditorActorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
folder='/Game/Props/Yard'
levels=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
bpname='BP_CrownVictoriaPolice'
args=u.SystemLibrary.get_command_line()


def finish():
    name='M_CrownVictoriaPolice'
    path=folder+'/'+name
    mat=assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit=u.MaterialEditingLibrary
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided',True)
    def node(kind,x,y,**params):
        n=edit.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for key,val in params.items():n.set_editor_property(key,val)
        return n
    def wire(a,b,pin,channel=''):assert edit.connect_material_expressions(a,channel,b,pin)
    def prop(a,p):assert edit.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+p))
    color=node('VertexColor',-960,0)
    prop(color,'BASE_COLOR')
    prop(node('Constant',-260,-160,r=.39),'ROUGHNESS')
    # Only the headlight lenses have a fully saturated red channel.
    mask=node('Power',-720,200,const_exponent=44.)
    wire(color,mask,'Base','R')
    bulbs=node('Multiply',-520,200,const_b=14.)
    wire(mask,bulbs,'A')
    ambient=node('Add',-310,200,const_b=.12)
    wire(bulbs,ambient,'A')
    glow=node('Multiply',-120,180)
    wire(color,glow,'A');wire(ambient,glow,'B')
    prop(glow,'EMISSIVE_COLOR')
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat


def import_car():
    stage=Path(args.split('-YardStage=')[1].split()[0])
    name='SM_CrownVictoriaPolice'
    config=u.FbxImportUI()
    config.automated_import_should_detect_type=False
    config.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    config.import_mesh=True
    config.import_as_skeletal=False
    config.import_materials=False
    config.import_textures=False
    cfg=config.static_mesh_import_data
    cfg.combine_meshes=True
    cfg.auto_generate_collision=False
    cfg.one_convex_hull_per_ucx=True
    cfg.generate_lightmap_u_vs=False
    cfg.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    cfg.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task=u.AssetImportTask()
    for k,v in dict(automated=True,replace_existing=True,replace_existing_settings=True,
                    save=False,destination_path=folder,destination_name=name,
                    filename=str(stage/(name+'.fbx')),factory=u.FbxFactory(),options=config).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    sm=assets.load_asset(folder+'/'+name)
    assert sm and u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_convex_collision_count(sm)==4
    sm.set_material(0,finish())
    assert assets.save_loaded_asset(sm,False)
    return sm


def aim(c,side,origin):
    x,y,z=(-265,65,73)
    offset=u.Vector(x,side*y,z)
    # Let the two beams overlap at the double gate and spill onto the porch.
    target=u.Vector(3420,-750,177) if side<0 else u.Vector(2300,150,306)
    c.set_editor_property('relative_location',offset)
    c.set_editor_property('relative_rotation',u.MathLibrary.find_look_at_rotation(origin+offset,target))
    c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
    c.set_use_inverse_squared_falloff(False)
    c.set_light_falloff_exponent(1.5)
    c.set_attenuation_radius(5300 if side<0 else 5900)
    c.set_inner_cone_angle(5.)
    c.set_outer_cone_angle(14.)
    c.set_intensity(6.8)
    c.set_light_color(u.LinearColor(1,.89,.69,1))
    c.set_cast_shadows(True)
    c.set_editor_property('source_radius',4.)


def blueprint(sm):
    path=folder+'/'+bpname
    if assets.does_asset_exist(path):bp=assets.load_asset(path)
    else:
        f=u.BlueprintFactory()
        f.set_editor_property('parent_class',u.Actor)
        bp=tools.create_asset(bpname,folder,u.Blueprint,f)
    sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    def obj(h):return lib.get_object_for_blueprint(lib.get_data(h),bp)
    handles=sub.k2_gather_subobject_data_for_blueprint(bp)
    root=next(h for h in handles if type(obj(h))==u.SceneComponent)
    obj(root).set_mobility(u.ComponentMobility.STATIC)
    def component(name,kind):
        for h in handles:
            if isinstance(obj(h),kind) and obj(h).get_name().split('_GEN_VARIABLE')[0]==name:
                return obj(h)
        h,error=sub.add_new_subobject(u.AddNewSubobjectParams(
            parent_handle=root,new_class=kind,blueprint_context=bp))
        assert lib.is_handle_valid(h),str(error)
        assert sub.rename_subobject(h,u.Text(name))
        return obj(h)
    body=component('Vehicle',u.StaticMeshComponent)
    body.set_mobility(u.ComponentMobility.STATIC)
    body.set_static_mesh(sm)
    body.set_collision_profile_name('BlockAll')
    body.set_editor_property('generate_overlap_events',False)
    body.set_editor_property('can_ever_affect_navigation',False)
    for side,name in [(-1,'GateBeam'),(1,'PorchBeam')]:
        c=component(name,u.SpotLightComponent)
        c.set_mobility(u.ComponentMobility.MOVABLE)
        aim(c,side,u.Vector(*CAR))
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    assert assets.save_loaded_asset(bp,False)
    return assets.load_blueprint_class(path)


def parking_position(level):
    pos=u.Vector(*CAR)
    if level=='LVL_LevelBuild':pos.x=7640
    return pos


def install():
    cls=blueprint(import_car())
    assert cls
    for level in levels:
        w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
        assert w
        existing=[a for a in api.get_all_level_actors() if a.get_class().get_name() in ('BP_Parked4x4_C',bpname+'_C')]
        assert len(existing)<=1
        origin=existing[0].get_actor_location() if existing else parking_position(level)
        assert (origin-parking_position(level)).length()<.1
        if existing and existing[0].get_class()==cls:
            a=existing[0]
        else:
            if existing:assert api.destroy_actor(existing[0])
            a=api.spawn_actor_from_class(cls,origin)
        a.set_actor_label('Road - Crown Victoria Police Interceptor')
        a.set_folder_path('Exterior/Road')
        for beam in a.get_components_by_class(u.SpotLightComponent):
            aim(beam,-1 if 'Gate' in beam.get_name() else 1,origin)
        assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/'+level)
    for level in levels:
        assert u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
        a,=[a for a in api.get_all_level_actors() if a.get_class()==cls]
        expected=parking_position(level)
        assert (a.get_actor_location()-expected).length()<.1
        assert a.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_CrownVictoriaPolice'
        assert not any(b.get_class().get_name()=='BP_Parked4x4_C' for b in api.get_all_level_actors())
        lights=a.get_components_by_class(u.SpotLightComponent)
        assert len(lights)==2
        for c in lights:
            assert c.is_visible() and c.get_forward_vector().x<-.97
            u.log('WIN '+level+' '+c.get_name()+' '+str(c.get_world_location().to_tuple())+' '+str(c.get_forward_vector().to_tuple()))


if __name__=='__main__':
    install()
