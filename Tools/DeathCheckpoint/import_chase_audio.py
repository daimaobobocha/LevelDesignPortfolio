import unreal
from pathlib import Path
source=Path('C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioSources_20261225')
tasks=[]
for name in ('S_ChaseHeartbeat','S_ChasePressure','S_ChaseMetal','S_ChaseTensionLoop'):
    t=unreal.AssetImportTask();t.filename=str(source/(name+'.wav'));t.destination_path='/Game/SFX/Chase';t.destination_name=name
    t.automated=True;t.replace_existing=True;t.save=True;tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
bus=unreal.load_asset('/Game/SFX/Chase/SMX_ChaseTension')
if not bus:bus=unreal.AssetToolsHelpers.get_asset_tools().create_asset('SMX_ChaseTension','/Game/SFX/Chase',unreal.SoundSubmix,unreal.SoundSubmixFactory())
unreal.EditorAssetLibrary.save_loaded_asset(bus,only_if_is_dirty=False)
for t in tasks:
    assert t.imported_object_paths
    a=unreal.load_asset(t.imported_object_paths[0]);a.set_editor_property('looping',True)
    a.set_editor_property('sound_submix_object',bus)
    if a.get_name()=='S_ChaseTensionLoop':a.set_editor_property('volume',1.25)
    assert 11<a.get_editor_property('duration')<12
    unreal.EditorAssetLibrary.save_loaded_asset(a,only_if_is_dirty=False)
unreal.log('CHASE_AUDIO_IMPORTED four loops and dedicated submix')
