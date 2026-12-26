"""Read-only door/wall inventory for the two synchronized maps."""
import json, tempfile
from pathlib import Path
import unreal

out = Path(tempfile.mkdtemp(prefix='RE01_DoorMaterialAudit_'))
report = {}
for name in ('LVL_LevelBuild', 'LVL_LevelBuild_Graybox'):
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/' + name)
    rows = []
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not ('Door' in actor.get_class().get_name() or 'Wall' in actor.get_actor_label()):
            continue
        rows.append({'name': actor.get_name(), 'label': actor.get_actor_label(),
                     'class': actor.get_class().get_path_name(),
                     'location': actor.get_actor_location().to_tuple(),
                     'rotation': actor.get_actor_rotation().to_tuple(),
                     'meshes': [{'name': c.get_name(), 'mesh': c.static_mesh.get_path_name() if c.static_mesh else None,
                                 'location': c.get_world_location().to_tuple(),
                                 'materials': [m.get_path_name() if m else None for m in c.get_materials()]}
                                for c in actor.get_components_by_class(unreal.StaticMeshComponent)]})
    report[name] = rows
(out / 'report.json').write_text(json.dumps(report, indent=2))
unreal.log('DOOR_MATERIAL_AUDIT ' + str(out / 'report.json'))
