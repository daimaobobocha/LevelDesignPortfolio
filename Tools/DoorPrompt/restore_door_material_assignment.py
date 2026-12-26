"""Restore the study-side door and camouflage the stairwell panel in both maps.

Run after saving and closing the interactive editor. Backups stay outside repo.
"""
import copy, json, shutil, tempfile
from pathlib import Path
import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out = Path(tempfile.mkdtemp(prefix='RE01_DoorMaterialFix_'))
editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors_api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
grid = unreal.load_asset('/Game/LevelPrototyping/Materials/M_PrototypeGrid')
assert grid
report = {'backup': str(out), 'maps': []}

def snapshot():
    def path(obj): return obj.get_path_name() if obj else None
    return {a.get_name(): {
        'transform': [a.get_actor_location().to_tuple(), a.get_actor_rotation().to_tuple(), a.get_actor_scale3d().to_tuple()],
        'meshes': {c.get_name(): {'mesh': path(c.static_mesh),
                                'transform': [c.get_editor_property(p).to_tuple() for p in ('relative_location','relative_rotation','relative_scale3d')],
                                'materials': [path(m) for m in c.get_materials()]}
                   for c in a.get_components_by_class(unreal.StaticMeshComponent)}
    } for a in actors_api.get_all_level_actors()}

for name in ('LVL_LevelBuild', 'LVL_LevelBuild_Graybox'):
    shutil.copy2(root / 'Content' / (name + '.umap'), out / (name + '.umap'))
    assert editor.load_level('/Game/' + name)
    actors = actors_api.get_all_level_actors()
    by_name = {a.get_name(): a for a in actors}
    before = snapshot()
    expected = copy.deepcopy(before)
    wall_material = grid
    if name == 'LVL_LevelBuild':
        wall = next(a for a in actors if a.get_actor_label() == 'F1 - Weathered Walls')
        wall_material = wall.get_component_by_class(unreal.StaticMeshComponent).get_material(0)
    assert wall_material
    row = {'map': name, 'doors': [], 'changed': False}
    for actor_name, position, material in (
        ('BP_Door_OneSide_C_7', (818,1116,500), grid),
        ('BP_Door1_C_1', (520,-292,200), wall_material),
    ):
        actor = by_name[actor_name]
        assert (actor.get_actor_location() - unreal.Vector(*position)).length() < 1
        panel = next(c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == 'Cube')
        old = panel.get_material(0).get_path_name()
        if panel.get_material(0) != material:
            actor.modify(); panel.modify(); panel.set_material(0, material)
            row['changed'] = True
        expected[actor_name]['meshes']['Cube']['materials'][0] = material.get_path_name()
        row['doors'].append({'actor': actor_name, 'label': actor.get_actor_label(), 'before': old, 'after': material.get_path_name()})
    assert snapshot() == expected, 'Unexpected scene change before saving'
    if row['changed']: assert editor.save_current_level()
    assert editor.load_level('/Game/' + name)
    assert snapshot() == expected, 'Saved materials or scene did not match'
    row['verified_after_reload'] = True
    report['maps'].append(row)
report['passed'] = True
(out / 'report.json').write_text(json.dumps(report, indent=2))
unreal.log('DOOR_MATERIAL_FIX ' + str(out / 'report.json'))
