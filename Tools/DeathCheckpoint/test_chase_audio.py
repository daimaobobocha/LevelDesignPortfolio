"""Record the real chase bus and verify its gameplay lifecycle in PIE."""
import unreal,time,tempfile,json,traceback
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_ChaseAudioTest_'))
death='ChaseAudioDeath' in unreal.SystemLibrary.get_command_line()
report={'checks':[],'death_case':death,'windows':{}}
state={'start':time.monotonic(),'ready':0}
bus=unreal.load_asset('/Game/SFX/Chase/SMX_ChaseTension');assert bus
bus.set_editor_property('auto_disable',False) # Capture-only; preserve silence in output timeline.
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
level='LVL_LevelBuild_Graybox' if 'YardGraybox' in unreal.SystemLibrary.get_command_line() else 'LVL_LevelBuild'
assert editor.load_level('/Game/'+level)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def scenario(world,player):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'))
    manager=next(a for a in actors if a.get_class().get_name()=='BP_ChaseAudioManager_C')
    audio=manager.get_component_by_class(unreal.AudioComponent)
    assert audio and audio.get_editor_property('sound').get_name()=='S_ChaseTensionLoop'
    assert not audio.get_editor_property('is_ui_sound')
    assert not audio.get_editor_property('allow_spatialization')
    assert audio.get_editor_property('sound').get_editor_property('looping')
    report['map']=unreal.GameplayStatics.get_current_level_name(world)
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    unreal.SystemLibrary.execute_console_command(world,'t.MaxFPS 30')
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    assert enemy.get_editor_property('bSpawnWarningPending')
    unreal.AudioMixerLibrary.start_recording_output(world,65,bus);record_start=time.monotonic()
    def stamp():return time.monotonic()-record_start
    def active():return manager.get_editor_property('bChaseAudioActive')
    yield .35
    assert active() and audio.is_playing(),'Missing heartbeat during HIDE'
    assert manager.get_editor_property('ActiveChaserCount')==0
    report['windows']['warning']=[stamp(),None]
    # The arrival warning restores walking when it ends. Freeze only after that.
    while enemy.get_editor_property('bSpawnWarningPending'):
        assert active() and audio.is_playing()
        yield .05
    report['windows']['warning'][1]=stamp()
    # Hold the enemy still and outside its lethal 150 cm attack range for this isolated audio test.
    enemy.get_controller().stop_movement()
    enemy.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    assert manager.get_editor_property('ChaseVolume')==1.0
    def alive():return unreal.SystemLibrary.is_valid(enemy)
    def reveal():
        origin=enemy.get_actor_location();forward=enemy.get_actor_forward_vector();right=enemy.get_actor_right_vector()
        for offset in (forward*230,forward*260,forward*220+right*65,forward*220-right*65,right*230,right*-230,forward*-230):
            player.set_actor_location(origin+offset,False,True)
            if enemy.call_method('CanSeePlayer'):return
    report['windows']['patrol']=[stamp(),None];yield 1
    assert active() and audio.is_playing(),'Heartbeat stopped at reveal'
    report['windows']['patrol'][1]=stamp();report['checks'].append('heartbeat_from_hide_through_patrol')
    reveal();start=stamp()
    while stamp()-start<6:
        assert alive()
        if str(enemy.get_editor_property('EnemyState')).endswith(': 2>'):break
        assert active() and audio.is_playing(),'Heartbeat dropped during observation'
        yield .05
    else:raise AssertionError('No natural chase')
    yield .45
    assert active() and audio.is_playing(),'No audio on chase'
    assert manager.get_editor_property('ActiveChaserCount')==1
    report['checks'].append('heartbeat_continues_into_chase')
    report['windows']['chase']=[stamp(),None]
    start=stamp()
    while stamp()-start<(1.5 if death else 14):
        assert alive() and active() and audio.is_playing(),'Chase loop stopped or restarted incorrectly'
        yield .1
    report['windows']['chase'][1]=stamp()
    report['checks'].append('sustained_chase_audio')
    if death:
        player.call_method('Die')
        yield .5
        assert unreal.GameplayStatics.is_game_paused(world),'Death UI failed to pause'
        assert not active() and not audio.is_playing(),'Chase audio remained active on death'
        report['checks'].append('death_stops_audio_while_paused')
        report['windows']['stopped']=[stamp(),None];yield 1
        report['windows']['stopped'][1]=stamp()
    else:
        report['windows']['pause']=[stamp(),None]
        unreal.GameplayStatics.set_game_paused(world,True);yield .85
        assert active(),'Pause cleared chase indicator'
        unreal.GameplayStatics.set_game_paused(world,False)
        report['windows']['pause'][1]=stamp();yield .3
        assert active() and audio.is_playing()
        report['checks'].append('pause_resume_preserves_chase')
        player.set_actor_location(unreal.Vector(-5000,-5000,300),False,True);yield 6
        assert alive() and active() and audio.is_playing(),'Brief loss cut chase audio'
        reveal();start=stamp()
        while stamp()-start<1.5:
            if enemy.get_editor_property('CanDetectPlayer'):break
            reveal();yield .1
        assert enemy.get_editor_property('CanDetectPlayer') and active(),'Visible nearby player did not reacquire'
        report['checks'].append('six_second_loss_survives_and_reacquisition_resets_timer')
        player.set_actor_location(unreal.Vector(-5000,-5000,300),False,True)
        start=stamp();last_seen=enemy.get_editor_property('LastSeenTime')
        while alive() and stamp()-start<12:
            assert active() and audio.is_playing(),'Heartbeat stopped during lost-target search'
            yield .05
        assert not alive(),'Lost chase did not despawn'
        lost_seconds=unreal.GameplayStatics.get_time_seconds(world)-last_seen
        assert 9.95<=lost_seconds<=10.5,('Wrong lost-target timeout',lost_seconds)
        report['despawn_after_last_seen_seconds']=lost_seconds
        report['despawn_audio_seconds']=stamp()
        yield .2
        assert audio.is_playing() and not active(),'Expected fade only after the last chaser vanished'
        while audio.is_playing() and stamp()-report['despawn_audio_seconds']<3.5:
            assert not active(),'Chase restarted during fade-out'
            yield .03
        fade_seconds=stamp()-report['despawn_audio_seconds']
        report['fade_seconds']=fade_seconds
        # The manager refreshes every 100 ms; allow for the audio buffer and PIE polling.
        assert 2.9<=fade_seconds<=3.35,('Expected a three-second fade',fade_seconds)
        assert not active() and not audio.is_playing(),'Chase audio did not finish fading out'
        report['windows']['stopped']=[stamp(),None];yield 1
        report['windows']['stopped'][1]=stamp()
        report['checks'].append('last_chaser_despawn_fades_to_silence')
    unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'ChaseAudio',str(out),bus)
    yield 1
    assert (out/'ChaseAudio.wav').exists()
    report.update(passed=True,audio_file=str(out/'ChaseAudio.wav'))
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (out/'report.json').write_text(json.dumps(report,indent=2));unreal.log('CHASE_AUDIO_TEST '+str(out/'report.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    if time.monotonic()<state['ready']:return
    try:
        if time.monotonic()-state['start']>120:raise RuntimeError('PIE timeout')
        if 'run' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not player:return
            state['run']=scenario(world,player)
        state['ready']=time.monotonic()+next(state['run'])
    except StopIteration:finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
