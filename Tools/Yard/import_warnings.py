"""UE editor. Run after silver_sheet.py and road_model.py with -YardStage=<folder>."""
import unreal as u
from pathlib import Path

base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'
exec((base/'place_backyard.py').read_text(encoding='utf-8-sig').split('import shutil,tempfile')[0])
name='M_WarningPrint'
path=folder+'/'+name
warning=assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
edit=u.MaterialEditingLibrary
edit.delete_all_material_expressions(warning)
warning.set_editor_property('two_sided',True)
def node(cls,x,y,**settings):
    n=edit.create_material_expression(warning,getattr(u,'MaterialExpression'+cls),x,y)
    for k,v in settings.items():n.set_editor_property(k,v)
    return n
def output(n,pin):
    assert edit.connect_material_property(n,'',getattr(u.MaterialProperty,'MP_'+pin))

color=node('VertexColor',-650,-150)
diffuse=node('Multiply',-310,-190,const_b=.51)
assert edit.connect_material_expressions(color,'',diffuse,'A')
output(diffuse,'BASE_COLOR')
output(node('Constant',-300,0,r=.54),'ROUGHNESS')
output(node('Constant',-300,80,r=.04),'SPECULAR')
# Retain some color on the side in shadow without changing the headlights.
reflect=node('Multiply',-305,215,const_b=.26)
assert edit.connect_material_expressions(color,'',reflect,'A')
output(reflect,'EMISSIVE_COLOR')
edit.recompile_material(warning)
assert assets.save_loaded_asset(warning,False)
panel=import_part('SM_SilverSheet',assets.load_asset(folder+'/M_GalvanizedSheet'))
barrier=import_part('SM_TimberWireBarrier',assets.load_asset(folder+'/M_RoadPaint'))
assert u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_convex_collision_count(barrier)==3
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    assert u.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    for mesh in (panel,barrier):
        component,=[c for a in actors for c in a.get_components_by_class(u.StaticMeshComponent)
                    if c.static_mesh==mesh]
        u.log('WIN '+level+' '+mesh.get_name()+' '+str([m.get_name() for m in component.get_materials()]))
        assert warning in component.get_materials()
