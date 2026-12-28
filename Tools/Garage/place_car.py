"""UE editor script. Pass -CarStage=<external folder containing SM_GarageHatch.fbx>."""
from pathlib import Path
import unreal as u
import tempfile, shutil

folder='/Game/Props/Garage'
stage=Path(u.SystemLibrary.get_command_line().split('-CarStage=')[1].split()[0])
tools=u.AssetToolsHelpers.get_asset_tools()
assets=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
name='M_GarageHatch'
mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
mat.set_editor_property('two_sided',True)
paint=edit.create_material_expression(mat,u.MaterialExpressionVertexColor,-620,0)
base=edit.create_material_expression(mat,u.MaterialExpressionMultiply,-320,0)
base.set_editor_property('const_b',.55)
assert edit.connect_material_expressions(paint,'',base,'A')
assert edit.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
# Retain a little reflected colour under the garage's single hard overhead light.
bounce=edit.create_material_expression(mat,u.MaterialExpressionMultiply,-320,-180)
bounce.set_editor_property('const_b',.045)
assert edit.connect_material_expressions(paint,'',bounce,'A')
assert edit.connect_material_property(bounce,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
for i,(prop,value) in enumerate([(u.MaterialProperty.MP_ROUGHNESS,.61),(u.MaterialProperty.MP_SPECULAR,.15)]):
    scalar=edit.create_material_expression(mat,u.MaterialExpressionConstant,-320,180+i*150)
    scalar.set_editor_property('r',value)
    assert edit.connect_material_property(scalar,'',prop)
edit.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)

def import_car():
    name='SM_GarageHatch'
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
    assert mesh and len(mesh.get_editor_property('static_materials'))==1
    mesh.set_material(0,mat)
    box=mesh.get_bounding_box()

    u.log('GARAGE bounds '+str((box.min.to_tuple(),box.max.to_tuple())))
    assert abs(box.min.z)<.1 and 140<box.max.z<150 and 195<box.max.x<202
    collision=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    collision.remove_collisions(mesh)
    assert collision.add_simple_collisions(mesh,u.ScriptCollisionShapeType.NDOP26)>=0
    assert collision.get_convex_collision_count(mesh)==1
    assert assets.save_loaded_asset(mesh,False)
    return mesh

mesh=import_car()
api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_BeforeCar_'))
pos=u.Vector(1455,-682,100)
def cars():
    return [a for a in api.get_all_level_actors() if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==mesh]

def existing():
    return {a.get_name():(a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),
                          a.get_actor_scale3d().to_tuple(),[m.get_path_name() if m else '' for m in a.static_mesh_component.get_materials()])
            for a in api.get_all_level_actors() if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh!=mesh}

before={}
for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup/(level+'.umap'))
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    assert world
    before[level]=existing()
    current=cars()
    assert len(current)<=1
    car=current[0] if current else api.spawn_actor_from_object(mesh,pos)
    car.modify()
    car.set_actor_label('Garage - Blue Hatchback')
    car.set_folder_path('Garage')
    car.set_actor_location_and_rotation(pos,u.Rotator(),False,True)
    c=car.static_mesh_component
    c.modify()
    c.set_collision_profile_name('BlockAll')
    assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+level)
for level in maps:
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    car,=cars()
    assert existing()==before[level]
    assert (car.get_actor_location()-pos).length()<.1
    assert car.static_mesh_component.get_material(0)==mat
    assert str(car.static_mesh_component.get_collision_profile_name())=='BlockAll'
    c,e=car.get_actor_bounds(True)
    assert abs(c.z-e.z-100)<.2 and e.x<201 and e.y<=101
    u.log('GARAGE PASS '+level+' '+str((c,e,len(before[level]),backup)))


