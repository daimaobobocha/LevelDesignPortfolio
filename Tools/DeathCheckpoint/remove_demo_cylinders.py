"""Remove placed demo hazards from both maps without touching other actors."""
import json
import shutil
from datetime import datetime
from pathlib import Path
import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
output = root / 'Saved/DeathCheckpoint' / ('RemoveCylinder_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
output.mkdir(parents=True, exist_ok=False)
maps = ['/Game/LVL_LevelBuild', '/Game/LVL_LevelBuild_Graybox']
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
report = []

def snapshot():
    return {
        a.get_name(): (a.get_class().get_path_name(), a.get_actor_label(), a.get_actor_transform().to_tuple())
        for a in actors.get_all_level_actors()
    }

def is_hazard(actor):
    return actor.get_class().get_path_name() == '/Game/Gameplay/Checkpoint/BP_DeathCylinder.BP_DeathCylinder_C'

for map_path in maps:
    source = root / 'Content' / (map_path.removeprefix('/Game/') + '.umap')
    shutil.copy2(source, output / source.name)

for map_path in maps:
    world = unreal.EditorLoadingAndSavingUtils.load_map(map_path)
    assert world, 'Could not load ' + map_path
    before = snapshot()
    hazards = [a for a in actors.get_all_level_actors() if is_hazard(a)]
    removed = [a.get_name() for a in hazards]
    for actor in hazards:
        assert actors.destroy_actor(actor), 'Could not remove ' + actor.get_name()
    expected = {name: data for name, data in before.items() if name not in removed}
    assert snapshot() == expected, 'Unexpected actor changes in ' + map_path
    assert unreal.EditorLoadingAndSavingUtils.save_map(world, map_path), 'Could not save ' + map_path
    unreal.EditorLoadingAndSavingUtils.load_map(map_path)
    assert not any(is_hazard(a) for a in actors.get_all_level_actors()), 'Hazard remains in saved map'
    assert snapshot() == expected, 'Unrelated actor state changed on reload'
    checkpoints = [a for a in actors.get_all_level_actors() if a.get_class().get_name() == 'BP_CheckpointStart_C']
    assert len(checkpoints) == 1, 'Start checkpoint missing or duplicated'
    report.append({'map': map_path, 'removed': removed, 'remaining_hazards': 0, 'checkpoints': 1, 'other_actors_unchanged': True})

assert unreal.load_asset('/Game/UI/Death/WBP_DeathScreen'), 'Death screen asset missing'
(output / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
unreal.log('CYLINDER_REMOVAL_VERIFIED ' + json.dumps(report))
