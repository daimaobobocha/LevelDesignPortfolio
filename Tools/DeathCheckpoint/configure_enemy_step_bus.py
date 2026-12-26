import unreal
folder='/Game/SFX/EnemyFootsteps';lib=unreal.EditorAssetLibrary
path=folder+'/SMX_EnemyFootsteps'
bus=lib.load_asset(path) if lib.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset('SMX_EnemyFootsteps',folder,unreal.SoundSubmix,unreal.SoundSubmixFactory())
assert bus and lib.save_loaded_asset(bus,only_if_is_dirty=False)
for name in ('S_EnemyStepLeft','S_EnemyStepRight'):
    wave=lib.load_asset(folder+'/'+name);wave.set_editor_property('sound_submix_object',bus)
    assert lib.save_loaded_asset(wave,only_if_is_dirty=False)
unreal.log('ENEMY_FOOTSTEP_SUBMIX '+bus.get_path_name())
