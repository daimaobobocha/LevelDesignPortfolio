"""Run office_desk.py, then run this in Unreal. Reuse the two old table actors."""
from pathlib import Path
import shutil
import tempfile
import unreal as u

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
stage=Path(tempfile.gettempdir())/'RE01SquareOffice'
folder='/Game/Props/StudyShelf/'
levels=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
backup=Path(tempfile.mkdtemp(prefix='BeforeOfficeDesk_'))
u.log('DESK backup '+str(backup))
for level in levels:
    shutil.copy2(root/'Content'/(level+'.umap'),backup)

def import_mesh(part):
    name='SM_OfficeDesk'+part
    config=u.FbxImportUI()
    config.automated_import_should_detect_type=False
    config.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    config.import_as_skeletal=False
    config.import_mesh=True
    config.import_materials=False
    config.import_textures=False
    cfg=config.static_mesh_import_data
    cfg.combine_meshes=True
    cfg.auto_generate_collision=part=='Top'
    cfg.generate_lightmap_u_vs=False
    cfg.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    cfg.normal_import_method=u.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
    task=u.AssetImportTask()
    for k,v in dict(automated=True,replace_existing=True,replace_existing_settings=True,
                    save=False,destination_path=folder.rstrip('/'),destination_name=name,
                    filename=str(stage/(name+'.fbx')),factory=u.FbxFactory(),options=config).items():
        task.set_editor_property(k,v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh=u.load_asset(folder+name)
    assert mesh and len(mesh.get_editor_property('static_materials'))==1
    mesh.set_material(0,u.load_asset(folder+'M_StudyShelf'))
    if part=='Base':
        mesh.get_editor_property('body_setup').set_editor_property(
            'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    bounds=mesh.get_bounding_box()
    u.log('DESK '+part+' '+str(bounds))
    assert abs(bounds.min.z)<.01 and abs(bounds.max.z-(10 if part=='Top' else 80))<.01
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
    return mesh

meshes={part:import_mesh(part) for part in ('Top','Base')}
grid=u.load_asset('/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray')
assert grid
def table_part(actors,part):
    old=u.Vector(510,1210,585 if part=='Top' else 535)
    a,=[a for a in actors if isinstance(a,u.StaticMeshActor) and
        (a.static_mesh_component.static_mesh==meshes[part] or
         ((a.get_actor_bounds(False)[0]-old).length()<.1 and
          a.static_mesh_component.static_mesh.get_name()=='SM_Cylinder'))]
    return a

def props(actors):
    pc,=[a for a in actors if a.get_class().get_name()=='BP_StudyComputer_C']
    mag,=[a for a in actors if isinstance(a,u.StudyMagazine)]
    return [(pc,u.Vector(516,1204,590),90),(mag,u.Vector(477,1151,590.04),87)]

for level in levels:
    world=io.load_map('/Game/'+level)
    actors=api.get_all_level_actors()
    for part,mesh in meshes.items():
        a=table_part(actors,part)
        a.modify()
        a.set_actor_label('Study - Office Desk '+part)
        a.set_folder_path('Study/Desk')
        c=a.static_mesh_component
        c.modify()
        c.set_static_mesh(mesh)
        c.set_material(0,grid if level.endswith('Graybox') else mesh.get_material(0))
        c.set_collision_profile_name('BlockAll')
        a.set_actor_scale3d(u.Vector(1,1,1))
        a.set_actor_location_and_rotation(u.Vector(505,1214,580 if part=='Top' else 500),u.Rotator(yaw=-90),False,True)
    for a,pos,yaw in props(actors):
        a.modify()
        a.set_actor_location_and_rotation(pos,u.Rotator(yaw=yaw),False,True)
    assert io.save_map(world,'/Game/'+level)

for level in levels:
    io.load_map('/Game/'+level)
    actors=api.get_all_level_actors()
    for part,mesh in meshes.items():
        a=table_part(actors,part)
        assert a.static_mesh_component.static_mesh==mesh
        assert a.static_mesh_component.get_material(0)==(grid if level.endswith('Graybox') else mesh.get_material(0))
        assert a.static_mesh_component.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)==u.CollisionResponseType.ECR_BLOCK
        assert abs(a.get_actor_rotation().yaw+90)<.01
        if part=='Top':
            assert (a.get_actor_bounds(False)[1]-u.Vector(52.5,105,5)).length()<.2
    for a,pos,yaw in props(actors):
        assert (a.get_actor_location()-pos).length()<.1 and abs(a.get_actor_rotation().yaw-yaw)<.01
        for c in a.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh:continue
            b=c.static_mesh.get_bounding_box()
            for x in (b.min.x,b.max.x):
                for y in (b.min.y,b.max.y):
                    w=u.MathLibrary.transform_location(c.get_world_transform(),u.Vector(x,y,0))
                    assert abs(w.x-505)<52.5 and abs(w.y-1214)<105,(c,w)
    u.log('DESK PASS '+level)
