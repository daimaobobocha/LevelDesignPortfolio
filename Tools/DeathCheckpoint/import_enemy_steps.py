import unreal
from pathlib import Path
source=Path('C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyFootstepAudit_jbams4mu')
tasks=[]
for name in ('S_EnemyStepLeft','S_EnemyStepRight'):
    task=unreal.AssetImportTask();task.filename=str(source/(name+'.wav'));task.destination_path='/Game/SFX/EnemyFootsteps'
    task.destination_name=name;task.automated=True;task.replace_existing=True;task.save=True;tasks.append(task)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for task in tasks:
    assert task.imported_object_paths
    a=unreal.load_asset(task.imported_object_paths[0]);assert a.get_editor_property('num_channels')==1 and a.get_editor_property('duration')<.35
    # Keep the two positional cues below the player's non-spatial pulse.
    a.set_editor_property('volume',.32)
    assert unreal.EditorAssetLibrary.save_loaded_asset(a,False)
    unreal.log('IMPORTED_ENEMY_STEP '+a.get_path_name())
