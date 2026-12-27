"""Run model.py with %TEMP%/RE01_Shelf, then use UnrealEditor -ExecutePythonScript
for this file. Actor placement requires a full editor session.
"""
import unreal as u
from pathlib import Path
import tempfile, shutil
stage=Path(tempfile.gettempdir())/'RE01_Shelf'
folder='/Game/Props/StudyShelf'
assets=u.EditorAssetLibrary
if '-ExistingShelf' in u.SystemLibrary.get_command_line():
    mesh=assets.load_asset(folder+'/SM_StudyShelf')
    assert mesh
else:
    tools=u.AssetToolsHelpers.get_asset_tools()
    edit=u.MaterialEditingLibrary
    name='M_StudyShelf'
    mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    color=edit.create_material_expression(mat,u.MaterialExpressionVertexColor,-400,0)
    assert edit.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=edit.create_material_expression(mat,u.MaterialExpressionConstant,-400,200)
    rough.set_editor_property('r',.7)
    assert edit.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    name='SM_StudyShelf'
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
    cfg.auto_generate_collision=True
    cfg.generate_lightmap_u_vs=False
    cfg.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    cfg.normal_import_method=u.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    cfg.convert_scene=True
    cfg.force_front_x_axis=False
    for k,v in dict(automated=True,replace_existing=True,replace_existing_settings=True,
                    save=False,destination_path=folder,destination_name=name,
                    filename=str(file),factory=u.FbxFactory(),options=config).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    mesh=assets.load_asset(folder+'/'+name)
    assert mesh and len(mesh.get_editor_property('static_materials'))==1
    mesh.set_material(0,mat)
    box=mesh.get_bounding_box()

    u.log('SHELF_BOUNDS '+str(box))
    assert abs(box.min.z)<1 and abs(box.max.z-220)<1
    assert assets.save_loaded_asset(mesh,False)
api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_ShelfBefore_'))

# North run stops short of the boarded window trim. East run ends before the door.
layout=[(372+122*i,1418,0,121.6,.85) for i in range(4)]
layout.extend([(783,1191,-90,133,.72),(783,1325,-90,133,.72)])
labels=['Study - Bookcase']+['Study - Bookcase '+str(i) for i in range(2,7)]
def parts():
    actors=api.get_all_level_actors()
    def one(cls):
        a,=[a for a in actors if a.get_class().get_name()==cls]
        return a
    key=next(a for a in actors if a.get_name()=='BP_Key_C_2')
    tapes=[a for a in actors if any(str(t).startswith('StudyKeyTape') for t in a.tags)]
    assert len(tapes)==2
    return one('BP_StudyWhiteboard_C'),one('BP_StudyPaperBoard_C'),[key]+tapes
def cases():
    return {a.get_actor_label():a for a in api.get_all_level_actors() if a.get_actor_label() in labels}

for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup/(level+'.umap'))
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    board,paper,items=parts()
    origin=board.get_actor_location()
    destination=u.Vector(722,1250,500)
    delta=u.MathLibrary.normalized_delta_rotator(u.Rotator(yaw=188),board.get_actor_rotation()).yaw
    turn=u.Rotator(yaw=delta)
    for a in items:
        pos=destination+u.MathLibrary.rotate_angle_axis(a.get_actor_location()-origin,delta,u.Vector(0,0,1))
        rot=u.MathLibrary.compose_rotators(a.get_actor_rotation(),turn)
        a.modify()
        a.set_actor_location_and_rotation(pos,rot,False,True)
    board.modify()
    board.set_actor_location_and_rotation(destination,u.Rotator(yaw=188),False,True)
    paper.modify()
    paper.set_actor_location(u.Vector(520,1364,500),False,True)
    existing=cases()
    for label,(x,y,yaw,w,d) in zip(labels,layout):
        pos=u.Vector(x,y,500)
        a=existing.get(label) or api.spawn_actor_from_object(mesh,pos)
        a.modify()
        a.set_actor_label(label)
        a.set_folder_path('Study/Furniture')
        a.set_actor_location_and_rotation(pos,u.Rotator(yaw=yaw),False,True)
        a.set_actor_scale3d(u.Vector(w/128,d,1.2))
        a.get_component_by_class(u.StaticMeshComponent).set_collision_profile_name('BlockAll')
    assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+level)
for level in maps:
    u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    board,paper,items=parts()
    shelves=cases()
    assert len(shelves)==6
    for label,(x,y,yaw,w,d) in zip(labels,layout):
        a=shelves[label]
        c,e=a.get_actor_bounds(True)
        assert abs(c.z-e.z-500)<.1 and abs(c.z+e.z-764)<.1
        assert (a.get_actor_location()-u.Vector(x,y,500)).length()<.1
        assert a.get_component_by_class(u.StaticMeshComponent).static_mesh==mesh
    for a in (board,paper,*items):
        c,e=a.get_actor_bounds(False)
        u.log('WALL_PART '+str((a.get_name(),c.to_tuple(),e.to_tuple())))
    assert (board.get_actor_location()-destination).length()<.1
    assert (paper.get_actor_location()-u.Vector(520,1364,500)).length()<.1
    u.log('WALL_OK '+level)
