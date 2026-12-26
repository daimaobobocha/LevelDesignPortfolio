import unreal
task=unreal.AssetImportTask();task.filename='C:/Users/Administrator/AppData/Local/Temp/RE01_ArrivalWarningSources/S_EnemyArrivalWarning.wav'
task.destination_path='/Game/SFX/EnemyFootsteps';task.destination_name='S_EnemyArrivalWarning';task.automated=True;task.replace_existing=True;task.save=True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);assert task.imported_object_paths
sound=unreal.load_asset(task.imported_object_paths[0]);sound.set_editor_property('looping',True)
bus=unreal.load_asset('/Game/SFX/EnemyFootsteps/SMX_EnemyArrivalWarning')
if not bus:bus=unreal.AssetToolsHelpers.get_asset_tools().create_asset('SMX_EnemyArrivalWarning','/Game/SFX/EnemyFootsteps',unreal.SoundSubmix,unreal.SoundSubmixFactory())
unreal.EditorAssetLibrary.save_loaded_asset(bus,False);sound.set_editor_property('sound_submix_object',bus)
assert abs(sound.get_editor_property('duration')-5)<.001
unreal.EditorAssetLibrary.save_loaded_asset(sound,False);unreal.log('ARRIVAL_WARNING_AUDIO_IMPORTED')
