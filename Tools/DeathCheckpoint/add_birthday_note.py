"""Bake the birthday note into the shared safe door without editing either level."""
from pathlib import Path
import unreal as u

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
folder='/Game/Gameplay/CodeSafe'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary
task=u.AssetImportTask()
for k,v in dict(filename=str(root/'ArtSource'/'CodeSafe'/'BirthdayNote.png'),
                destination_path=folder,destination_name='T_BirthdayNote',automated=True,
                replace_existing=True,save=False,factory=u.TextureFactory()).items():
    task.set_editor_property(k,v)
tools.import_asset_tasks([task])
tex=assets.load_asset(folder+'/T_BirthdayNote')
tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_SHARPEN4)
assert assets.save_loaded_asset(tex,False)
name='M_BirthdayNote'
mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
mat.set_editor_property('two_sided',True)
img=edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-740,0)
img.set_editor_property('texture',tex)
for prop,k,y in [(u.MaterialProperty.MP_BASE_COLOR,.56,0),(u.MaterialProperty.MP_EMISSIVE_COLOR,.235,230)]:
    scale=edit.create_material_expression(mat,u.MaterialExpressionMultiply,-340,y)
    scale.set_editor_property('const_b',k)
    assert edit.connect_material_expressions(img,'RGB',scale,'A')
    assert edit.connect_material_property(scale,'',prop)
for prop,k,y in [(u.MaterialProperty.MP_ROUGHNESS,.91,430),(u.MaterialProperty.MP_SPECULAR,.04,580)]:
    val=edit.create_material_expression(mat,u.MaterialExpressionConstant,-340,y)
    val.set_editor_property('r',k)
    assert edit.connect_material_property(val,'',prop)
edit.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)

bp=assets.load_asset(folder+'/BP_CodeSafe')
sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib=u.SubobjectDataBlueprintFunctionLibrary
handles=sub.k2_gather_subobject_data_for_blueprint(bp)
def component(h):
    return lib.get_object_for_blueprint(lib.get_data(h),bp)
hinge=next(h for h in handles if component(h) and component(h).get_name().startswith('DoorHinge_GEN_VARIABLE'))
h=next((h for h in handles if component(h) and component(h).get_name().startswith('BirthdayNote_GEN_VARIABLE')),None)
if h is None:
    params=u.AddNewSubobjectParams(parent_handle=hinge,new_class=u.StaticMeshComponent,blueprint_context=bp)
    h,error=sub.add_new_subobject(params)
    assert lib.is_handle_valid(h),str(error)
    assert sub.rename_subobject(h,u.Text('BirthdayNote'))
c=component(h)
c.set_mobility(u.ComponentMobility.MOVABLE)
c.set_static_mesh(assets.load_asset('/Engine/BasicShapes/Plane'))
c.set_material(0,mat)
c.set_editor_property('relative_location',u.Vector(2.16,30,-5))
c.set_editor_property('relative_rotation',u.Rotator(roll=90,pitch=-4,yaw=-90))
c.set_editor_property('relative_scale3d',u.Vector(.111,.111,1))
c.set_collision_profile_name('NoCollision')
c.set_editor_property('generate_overlap_events',False)
c.set_editor_property('cast_shadow',False)
u.BlueprintEditorLibrary.compile_blueprint(bp)
assert assets.save_loaded_asset(bp,False)
u.log('BIRTHDAY NOTE saved')
