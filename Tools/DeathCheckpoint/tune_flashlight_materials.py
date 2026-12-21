import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
for name,color in [('M_FlashlightGrip',(.008,.011,.014)),('M_FlashlightMetal',(.055,.065,.075)),('M_FlashlightBeam',(.075,.085,.1))]:
    material=unreal.load_asset('/Game/Gameplay/Flashlight/'+name)
    node=unreal.MaterialEditingLibrary.get_material_property_input_node(material,unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if not node:node=unreal.MaterialEditingLibrary.create_material_expression(material,unreal.MaterialExpressionConstant3Vector)
    node.set_editor_property('constant',unreal.LinearColor(*color,1))
    unreal.MaterialEditingLibrary.connect_material_property(node,'',unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    unreal.MaterialEditingLibrary.recompile_material(material)
    assert unreal.EditorAssetLibrary.save_loaded_asset(material)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/LVL_LevelBuild')
pickup=next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_class().get_name()=='BP_FlashLight_C')
details=[]
for c in pickup.get_components_by_class(unreal.StaticMeshComponent):
    details.append({'component':c.get_name(),'mesh':c.static_mesh.get_name(),'materials':[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]})
(root/'Saved/FlashlightPickup/materials.json').write_text(json.dumps(details,indent=2),encoding='utf-8')
