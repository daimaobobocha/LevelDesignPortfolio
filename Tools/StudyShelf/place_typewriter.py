"""Run typewriter.py first, then execute this script in the full Unreal editor."""
import unreal as u
from pathlib import Path
import tempfile, shutil
stage=Path(tempfile.gettempdir())/'RE01_Typewriter'
folder='/Game/Props/StudyShelf'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
mat=assets.load_asset(folder+'/M_StudyShelf')
assert mat
name='SM_Typewriter'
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

assert abs(box.min.z)<.01 and 37<box.max.z<38
assert assets.save_loaded_asset(mesh,False)
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_BeforeTypewriter_'))
tag='SaveTypewriter'
pos=u.Vector(1731,1213,300)
def machines():
    return [a for a in api.get_all_level_actors() if a.actor_has_tag(tag)]
for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup)
    world=io.load_map('/Game/'+level)
    found=machines()
    assert len(found)<=1
    a=found[0] if found else api.spawn_actor_from_object(mesh,pos)
    a.modify()
    a.set_actor_label('Storage - Typewriter')
    a.set_folder_path('Storage')
    a.set_editor_property('tags',[tag])
    a.set_actor_location_and_rotation(pos,u.Rotator(yaw=90),False,True)
    c=a.static_mesh_component
    c.modify()
    c.set_collision_profile_name('BlockAll')
    c.set_editor_property('generate_overlap_events',False)
    # Leave room between the paper carriage and the existing lampshade.
    lamp,=[obj for obj in api.get_all_level_actors() if obj.get_name()=='BP_Lamp_C_4']
    base=next(x for x in lamp.get_components_by_class(u.StaticMeshComponent) if x.get_name()=='WalnutLamp')
    lamp.modify()
    lamp.set_actor_location(lamp.get_actor_location()+(u.Vector(1696,1264,300)-base.get_world_location()),False,True)
    assert io.save_map(world,'/Game/'+level)
for level in maps:
    io.load_map('/Game/'+level)
    a,=machines()
    assert (a.get_actor_location()-pos).length()<.1 and a.static_mesh_component.static_mesh==mesh
    assert abs(a.get_actor_rotation().yaw-90)<.1
    u.log('HALL TYPEWRITER '+level+' '+str(a.get_actor_bounds(False)))

