"""UE editor script. Pass -YardStage=<FBX folder> and optionally -FrontYard for the garage side."""
from pathlib import Path
import unreal as u


folder='/Game/Props/Yard'
args=u.SystemLibrary.get_command_line()
stage=Path(args.split('-YardStage=')[1].split()[0])
road_only='-FrontRoad' in args
tools=u.AssetToolsHelpers.get_asset_tools()
assets=u.EditorAssetLibrary
mat=assets.load_asset(folder+'/M_YardPaint')
gravel_finish=None

def gravel_material():
    global gravel_finish
    if gravel_finish:return gravel_finish
    edit=u.MaterialEditingLibrary
    name='M_DriveGravel'
    if not (stage/'T_DriveGravel_D.tga').exists():
        return assets.load_asset(folder+'/'+name)
    def texture(key,normal=False):
        task=u.AssetImportTask()
        for k,v in dict(filename=str(stage/(key+'.tga')),destination_path=folder,
                        destination_name=key,automated=True,replace_existing=True,
                        save=False,factory=u.TextureFactory()).items():
            task.set_editor_property(k,v)
        tools.import_asset_tasks([task])
        tex=assets.load_asset(folder+'/'+key)
        if normal:tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property('srgb',not normal)
        assert assets.save_loaded_asset(tex,False)
        return tex
    stone=texture('T_DriveGravel_D')
    normals=texture('T_DriveGravel_N',True)
    path=folder+'/'+name
    gravel=assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(gravel)
    def node(cls,x,y,**settings):
        n=edit.create_material_expression(gravel,cls,x,y)
        for k,v in settings.items():n.set_editor_property(k,v)
        return n
    def output(n,pin):
        assert edit.connect_material_property(n,'',getattr(u.MaterialProperty,'MP_'+pin))
    tex=node(u.MaterialExpressionTextureSample,-920,-340,texture=stone)
    tint=node(u.MaterialExpressionVertexColor,-920,0)
    base=node(u.MaterialExpressionMultiply,-560,-110)
    assert edit.connect_material_expressions(tex,'RGB',base,'A')
    assert edit.connect_material_expressions(tint,'',base,'B')
    output(base,'BASE_COLOR')
    output(node(u.MaterialExpressionTextureSample,-500,300,texture=normals,
                sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL),'NORMAL')
    output(node(u.MaterialExpressionConstant,-300,20,r=.91),'ROUGHNESS')
    output(node(u.MaterialExpressionConstant,-300,100,r=.14),'SPECULAR')
    ambient=node(u.MaterialExpressionMultiply,-300,190,const_b=.009)
    assert edit.connect_material_expressions(base,'',ambient,'A')
    output(ambient,'EMISSIVE_COLOR')
    edit.recompile_material(gravel)
    assert assets.save_loaded_asset(gravel,False)
    gravel_finish=gravel
    return gravel

def import_part(name,finish=mat):

    file=stage/(name+'.fbx')
    assert file.exists()
    task=u.AssetImportTask()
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
    cfg.convert_scene=True
    cfg.force_front_x_axis=False
    for k,v in dict(automated=True,replace_existing=True,replace_existing_settings=True,
                    save=False,destination_path=folder,destination_name=name,
                    filename=str(file),factory=u.FbxFactory(),options=config).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    mesh=assets.load_asset(folder+'/'+name)
    drive=name in ('SM_BackyardGround','SM_FrontyardGround','SM_RoadApproach')
    marked=name in ('SM_SilverSheet','SM_TimberWireBarrier')
    assert mesh and (marked or len(mesh.get_editor_property('static_materials'))==(2 if drive else 1))
    if drive:
        gravel=gravel_material()
        assert gravel
        # UE may retain the legacy WorldGridMaterial slot on reimport.
        slots=[str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('static_materials')]
        paint_index=slots.index('Paint')
        mesh.set_material(paint_index,finish)
        mesh.set_material(1-paint_index,gravel)
    elif marked:
        slots=[str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('static_materials')]
        assert mesh.get_num_sections(0)==2 and 'Warning' in slots,slots
        warning=assets.load_asset(folder+'/M_WarningPrint')
        assert warning
        # Older FBX imports can also retain a WorldGridMaterial slot.
        for i,slot in enumerate(slots):
            mesh.set_material(i,warning if slot=='Warning' else finish)
    else:mesh.set_material(0,finish)
    box=mesh.get_bounding_box()

    u.log('YARD bounds '+name+' '+str((box.min.to_tuple(),box.max.to_tuple())))
    if name in ('SM_Gate_CedarGarden','SM_FrontStep'):
        assert abs(box.max.x-(104 if name=='SM_Gate_CedarGarden' else 16))<.1
        collision=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
        collision.remove_collisions(mesh)
        assert collision.add_simple_collisions(mesh,u.ScriptCollisionShapeType.BOX)>=0
    assert assets.save_loaded_asset(mesh,False)
    return mesh

import shutil,tempfile
front=road_only or '-FrontYard' in args
yard='Frontyard' if front else 'Backyard'
fence=assets.load_asset(folder+('/SM_Fence_Steel' if front else '/SM_Fence_Cedar'))
def get(name):
    if assets.does_asset_exist(folder+'/'+name) and '-RefreshGarden' not in u.SystemLibrary.get_command_line():
        return assets.load_asset(folder+'/'+name)
    return import_part(name)
gate=assets.load_asset(folder+'/SM_Gate_Steel') if front else get('SM_Gate_CedarGarden')
ground=import_part('SM_FrontyardGround') if road_only else get('SM_'+yard+'Ground')
step=get('SM_FrontStep') if front else None
api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_Pre'+yard+'_'))
u.log('YARD backups '+str(backup))
prefix=yard+' - '
layout={}
def row(label,start,end,count,offset,yaw,first=1):
    span=(end-start)/count
    for i in range(count):
        t=start+(i+.5)*span
        x,y=(offset,t) if abs(yaw)==90 else (t,offset)
        layout[label+str(i+first).zfill(2)]=(fence,x,y,yaw,span/240)
b=ground.get_bounding_box()
if front:
    row('North ',2300,3412.5,5,1790,180)
    row('South ',2300,3412.5,5,-1390,0)
    row('Outer A ',-1397.5,-900,2,3420,90)
    # Leave a 1.8 m pedestrian opening opposite the steps.
    if road_only or assets.does_asset_exist(folder+'/SM_Roadway'):
        row('Outer B ',-500,60,3,3420,90)
        row('Outer B ',240,1797.5,7,3420,90,4)
    else:
        row('Outer B ',-500,1797.5,10,3420,90)
    layout['Double Gate']=(gate,3420,-700,90,1)
    assert abs(b.max.y-b.min.y-3180)<1 and abs(b.min.x+316)<1
    layout['Lawn and driveway']=(ground,2300,-1390,0,1)
    for i in range(5):
        layout['Step '+str(i+1)]=(step,2316+32*i,150,0,5-i)
else:
    row('North ',-1312,-200,5,1500,180)
    row('South ',-1312,-200,5,-1200,0)
    row('Outer A ',-1208,1016,9,-1320,-90)
    row('Outer B ',1224,1508,1,-1320,-90)
    layout['Double Gate']=(gate,-1320,1120,-90,1)
    assert abs(b.min.x)<1 and abs(b.max.x-1120)<1 and abs(b.max.y-b.min.y-2700)<1
    layout['Lawn and path']=(ground,-1320,-1200-b.min.y,0,1)

def items():
    return {a.get_actor_label()[len(prefix):]:a for a in api.get_all_level_actors() if a.get_actor_label().startswith(prefix)}
lights={
    'Lawn South':(-820,-700,510,805,1.55),
    'Lawn Middle':(-815,160,510,805,1.65),
    'Lawn North':(-820,1020,510,805,1.45),
    'Gate':(-1185,1215,300,410,3.9),
}
if front:
    lights={'Drive':(2720,-780,530,830,2.0),'Steps':(2840,105,510,780,1.9),
            'Lawn':(2850,1080,550,920,1.65),'Gate':(3240,-825,323,510,4.1)}
lightprefix='Frontyard Light - ' if front else 'Yard Light - '
def lightactors():
    return {a.get_actor_label()[len(lightprefix):]:a for a in api.get_all_level_actors() if a.get_actor_label().startswith(lightprefix)}
def lightyard():
    old=lightactors()
    for name,(x,y,z,r,i) in lights.items():
        pos=u.Vector(x,y,z)
        a=old.get(name) or api.spawn_actor_from_class(u.PointLight,pos)
        a.modify()
        a.set_actor_label(lightprefix+name)
        a.set_folder_path('Exterior/'+yard+'/Lighting')
        a.set_actor_location(pos,False,True)
        c=a.get_component_by_class(u.PointLightComponent)
        c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
        c.set_use_inverse_squared_falloff(False)
        c.set_light_falloff_exponent(2)
        c.set_attenuation_radius(r)
        c.set_intensity(i)
        c.set_specular_scale(.12)
        c.set_cast_shadows(name=='Gate')
        c.set_light_color(u.LinearColor(1,.65,.32,1) if name=='Gate' else u.LinearColor(.48,.64,1,1))
def unchanged(a):
    if road_only:return not a.get_actor_label().startswith(('Frontyard - Outer B ','Road - '))
    return not a.get_actor_label().startswith(prefix)
def snapshot():
    return {a.get_name():(a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),
        a.get_actor_scale3d().to_tuple(),[m.get_path_name() if m else '' for m in a.static_mesh_component.get_materials()])
        for a in api.get_all_level_actors() if isinstance(a,u.StaticMeshActor) and unchanged(a)}
def verify(w):
    assert set(lightactors())==set(lights)
    group=items()
    assert set(group)==set(layout)
    for k,(mesh,x,y,yaw,scale) in layout.items():
        a=group[k]
        assert a.static_mesh_component.static_mesh==mesh
        assert (a.get_actor_location()-u.Vector(x,y,100)).length()<.1
        if mesh==ground:continue
        normal=u.Vector(1,0,0) if abs(yaw)==90 else u.Vector(0,1,0)
        p=u.Vector(x,y,170)
        if mesh==step:
            normal=u.Vector(0,0,-1)
            p=u.Vector(x,y,100+scale*100/6)
        hit=u.SystemLibrary.line_trace_single(w,p-normal*60,p+normal*60,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
        assert hit and a in hit.to_tuple(),k
    return [(k,a.get_actor_location().to_tuple()) for k,a in sorted(group.items())]

if road_only:
    import sys
    sys.path.insert(0,str(root/'Tools/Yard'))
    import road
    road.prepare(import_part)
before={}
for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup/(level+'.umap'))
    w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    assert w
    before[level]=snapshot()
    old=items()
    for label,(mesh,x,y,yaw,s) in layout.items():
        if road_only and not label.startswith('Outer B '):continue
        pos=u.Vector(x,y,100)
        a=old.get(label) or api.spawn_actor_from_object(mesh,pos)
        a.modify()
        a.set_actor_label(prefix+label)
        a.set_folder_path('Exterior/'+yard)
        a.set_actor_location_and_rotation(pos,u.Rotator(yaw=yaw),False,True)
        a.set_actor_scale3d(u.Vector(1,1,s) if mesh==step else u.Vector(s,1,1))
        c=a.static_mesh_component
        c.modify()
        c.set_collision_profile_name('NoCollision' if mesh==ground else 'BlockAll')
        if mesh==ground:c.set_editor_property('cast_shadow',False)
    if road_only:road.place()
    else:lightyard()
    verify(w)
    assert snapshot()==before[level]
    assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/'+level)
states=[]
for level in maps:
    w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    states.append(verify(w))
    if road_only:states[-1].extend(road.check(w))
    assert snapshot()==before[level]
    u.log('YARD PASS '+level+' '+str(len(layout)))
assert states[0]==states[1]
