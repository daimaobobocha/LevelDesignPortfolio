"""UE editor script. Pass -YardStage=<external folder containing the six exported FBX files>."""
from pathlib import Path
import unreal as u


folder='/Game/Props/Yard'
stage=Path(u.SystemLibrary.get_command_line().split('-YardStage=')[1].split()[0])
tools=u.AssetToolsHelpers.get_asset_tools()
assets=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
name='M_YardPaint'
mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
mat.set_editor_property('two_sided',True)
paint=edit.create_material_expression(mat,u.MaterialExpressionVertexColor,-620,0)
base=edit.create_material_expression(mat,u.MaterialExpressionMultiply,-320,0)
base.set_editor_property('const_b',.55)
assert edit.connect_material_expressions(paint,'',base,'A')
assert edit.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
# Soft ambient colour in deep shade.
bounce=edit.create_material_expression(mat,u.MaterialExpressionMultiply,-320,-180)
bounce.set_editor_property('const_b',.012)
assert edit.connect_material_expressions(paint,'',bounce,'A')
assert edit.connect_material_property(bounce,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
for i,(prop,value) in enumerate([(u.MaterialProperty.MP_ROUGHNESS,.61),(u.MaterialProperty.MP_SPECULAR,.15)]):
    scalar=edit.create_material_expression(mat,u.MaterialExpressionConstant,-320,180+i*150)
    scalar.set_editor_property('r',value)
    assert edit.connect_material_property(scalar,'',prop)
edit.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)

def import_part(name):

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

    width=240 if 'Fence' in name else 400
    assert abs(box.min.z)<.05 and abs(box.max.x-box.min.x-width)<.05,(name,box)
    collision=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    collision.remove_collisions(mesh)
    assert collision.add_simple_collisions(mesh,u.ScriptCollisionShapeType.BOX)>=0
    assert collision.get_simple_collision_count(mesh)==1
    assert assets.save_loaded_asset(mesh,False)
    u.log('YARD '+name+' size '+str(box.max-box.min))
    return mesh

parts=[import_part('SM_'+kind+'_'+style) for style in ['Cedar','Iron','Steel'] for kind in ['Fence','Gate']]
api=u.get_editor_subsystem(u.EditorActorSubsystem)
# Temporary placement only. Neither level should be saved.
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    assert world
    actors=[]
    try:
        for i,mesh in enumerate(parts):
            pos=u.Vector(350*(i%2),-2800+350*(i//2),0)
            a=api.spawn_actor_from_object(mesh,pos)
            actors.append(a)
            c=a.static_mesh_component
            c.set_collision_profile_name('BlockAll')
            assert c.get_material(0)==mat and c.static_mesh==mesh
            center,ext=a.get_actor_bounds(True)
            assert abs(center.z-ext.z)<.1 and abs(ext.x-(120 if i%2==0 else 200))<.1
            hit=u.SystemLibrary.line_trace_single(world,pos+u.Vector(0,-100,88),pos+u.Vector(0,100,88),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
            assert hit and a in hit.to_tuple(),(mesh.get_name(),hit)
        u.log('YARD PASS '+level+' 6 modules')
    finally:
        for a in actors:api.destroy_actor(a)

