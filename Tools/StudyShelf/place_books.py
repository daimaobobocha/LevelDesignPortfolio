"""Run books.py first, then execute this script in the full Unreal editor."""
import unreal as u
from pathlib import Path
import tempfile, shutil
stage=Path(tempfile.gettempdir())/'RE01_DeskBooks'
folder='/Game/Props/StudyShelf'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
mat=assets.load_asset(folder+'/M_StudyShelf')
assert mat
name='SM_DeskBooks'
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

assert abs(box.min.z)<.01 and 13.9<box.max.z<14.1
assert assets.save_loaded_asset(mesh,False)
api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_BeforeBooks_'))
label='Study - Books on table'
def books():
    return [a for a in api.get_all_level_actors() if a.get_actor_label()==label]
def desktop():
    table,=[a for a in api.get_all_level_actors() if isinstance(a,u.StaticMeshActor)
            and (a.get_actor_bounds(False)[0]-u.Vector(505,1214,585)).length()<.1]
    center,extent=table.get_actor_bounds(False)
    # The book mesh has its own pivot. Preserve the loose arrangement beside the PC.
    pos=u.Vector(510,1210,center.z+extent.z)
    for corner in (box.min,box.max):
        assert abs(pos.x+corner.x-center.x)<extent.x and abs(pos.y+corner.y-center.y)<extent.y
    return pos
for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup/(level+'.umap'))
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    pos=desktop()
    found=books()
    assert len(found)<=1
    actor=found[0] if found else api.spawn_actor_from_object(mesh,pos)
    actor.modify()
    actor.set_actor_label(label)
    actor.set_folder_path('Study/Desk')
    actor.set_actor_location_and_rotation(pos,u.Rotator(),False,True)
    c=actor.get_component_by_class(u.StaticMeshComponent)
    c.modify()
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('generate_overlap_events',False)
    assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+level)
for level in maps:
    u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    a,=books()
    assert (a.get_actor_location()-desktop()).length()<.01
    assert a.static_mesh_component.static_mesh==mesh
    assert a.static_mesh_component.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    u.log('BOOKS_OK '+level+' '+str(a.get_actor_location()))
