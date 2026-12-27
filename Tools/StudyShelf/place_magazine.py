"""Run in the full editor with -ExecutePythonScript after building RE01Editor."""
from pathlib import Path
import tempfile, shutil
import unreal as u

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
folder='/Game/Props/EndgameMagazine'
tools=u.AssetToolsHelpers.get_asset_tools()
assets=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary

def texture(source):
    name='T_Endgame'+source
    if assets.does_asset_exist(folder+'/'+name):return assets.load_asset(folder+'/'+name)
    task=u.AssetImportTask()
    for k,v in dict(filename=str(root/'ArtSource'/'EndgameMagazine'/(source+'.png')),
                    destination_path=folder,destination_name=name,automated=True,
                    replace_existing=True,save=False,factory=u.TextureFactory()).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    tex=assets.load_asset(folder+'/'+name)
    assert tex
    tex.set_editor_property('srgb',True)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('never_stream',True)
    assert assets.save_loaded_asset(tex,False)
    return tex

cover=texture('Cover')
page=texture('Page14')
name='M_EndgameCover'
mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(mat)
img=edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-740,0)
img.set_editor_property('texture',cover)
for prop,k,y in [(u.MaterialProperty.MP_BASE_COLOR,.31,0),(u.MaterialProperty.MP_EMISSIVE_COLOR,.045,230)]:
    scale=edit.create_material_expression(mat,u.MaterialExpressionMultiply,-340,y)
    scale.set_editor_property('const_b',k)
    assert edit.connect_material_expressions(img,'RGB',scale,'A')
    assert edit.connect_material_property(scale,'',prop)
for prop,k,y in [(u.MaterialProperty.MP_ROUGHNESS,.86,430),(u.MaterialProperty.MP_SPECULAR,.06,580)]:
    val=edit.create_material_expression(mat,u.MaterialExpressionConstant,-340,y)
    val.set_editor_property('r',k)
    assert edit.connect_material_property(val,'',prop)
edit.recompile_material(mat)
assert assets.save_loaded_asset(mat,False)

api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
backup=Path(tempfile.mkdtemp(prefix='RE01_BeforeMagazine_'))
def copies():
    return [a for a in api.get_all_level_actors() if isinstance(a,u.StudyMagazine)]

pos=u.Vector(468,1128,590.04)
for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup/(level+'.umap'))
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    existing=copies()
    assert len(existing)<=1
    a=existing[0] if existing else api.spawn_actor_from_class(u.StudyMagazine,pos)
    a.modify()
    a.set_actor_label('Study - ENDGAME magazine')
    a.set_folder_path('Study/Desk')
    a.set_actor_location_and_rotation(pos,u.Rotator(yaw=153),False,True)
    a.set_editor_property('rules_page',page)
    c=a.get_editor_property('cover')
    c.modify()
    c.set_material(0,mat)
    assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+level)
for level in maps:
    u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    a,=copies()
    assert (a.get_actor_location()-pos).length()<.01
    assert a.get_editor_property('rules_page')==page
    assert a.get_editor_property('cover').get_material(0)==mat
    u.log('MAGAZINE_OK '+level)
