"""Import the three static meshes built by model.py via the UE FBX factory."""
import unreal as u
from pathlib import Path

folder='/Game/Props/StudyPC'
stage=Path(u.SystemLibrary.get_command_line().split('-PCStage=')[1].split()[0])
tools=u.AssetToolsHelpers.get_asset_tools()
assets=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
name='M_StudyComputer'
mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
def node(cls,x,y):
    return edit.create_material_expression(mat,cls,x,y)
def scalar(x,y,val):
    n=node(u.MaterialExpressionConstant,x,y)
    n.set_editor_property('r',val)
    return n
def math_op(cls,x,y,a,b):
    n=node(cls,x,y)
    for (src,channel),pin in zip((a,b),('A','B')):
        assert edit.connect_material_expressions(src,channel,n,pin)
    return n

paint=node(u.MaterialExpressionVertexColor,-1250,0)
# The unpowered PC is lit only by scene lights, including the player's torch.
# Keep the plastic matte so its near-field highlight stays broad.
base=math_op(u.MaterialExpressionMultiply,-560,-120,(paint,''),(scalar(-860,-220,.18),''))
assert edit.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
assert edit.connect_material_property(scalar(-310,0,.74),'',u.MaterialProperty.MP_ROUGHNESS)
# The glass is painted pure black. Restrict soft reflections to the housing.
spec=math_op(u.MaterialExpressionMultiply,-560,200,(paint,'R'),(scalar(-860,300,.13),''))
assert edit.connect_material_property(spec,'',u.MaterialProperty.MP_SPECULAR)
edit.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)
for short in ([] if '-PCMaterialOnly' in u.SystemLibrary.get_command_line() else ['Monitor','Tower','Keyboard']):
    name='SM_Study'+short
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
    u.log('STUDYPC '+str((name,box.min.to_tuple(),box.max.to_tuple())))
    assert abs(box.min.z)<1.5 and box.max.z<50
    assert assets.save_loaded_asset(mesh,False)
