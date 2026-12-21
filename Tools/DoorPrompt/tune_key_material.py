import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
material=unreal.load_asset('/Game/Gameplay/Keys/M_KeyBrass')
node=unreal.MaterialEditingLibrary.get_material_property_input_node(material,unreal.MaterialProperty.MP_EMISSIVE_COLOR)
node.set_editor_property('constant',unreal.LinearColor(.3,.16,.025,1))
unreal.MaterialEditingLibrary.connect_material_property(node,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
unreal.MaterialEditingLibrary.recompile_material(material)
assert unreal.EditorAssetLibrary.save_loaded_asset(material)
report=[]
for path in ['/Game/LVL_LevelBuild','/Game/LVL_LevelBuild_Graybox']:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(path)
    changed=False
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_class().get_name()!='BP_Key_C':continue
        mesh=next(c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
        if mesh.get_material(0)!=material:
            mesh.set_material(0,material);changed=True
        report.append({'map':path,'key':a.get_name(),'index':a.get_editor_property('KeyIndex'),'location':a.get_actor_location().to_tuple(),'mesh':mesh.static_mesh.get_path_name(),'material':mesh.get_material(0).get_path_name(),'scale':mesh.get_world_scale().to_tuple()})
    if changed:assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
(root/'Saved/KeyVisual/instances.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
