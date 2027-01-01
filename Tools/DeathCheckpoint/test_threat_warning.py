"""PIE verification of five-second pre-spawn sound/HIDE and latched RUN/fade."""
import unreal,time,json,tempfile,traceback
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_ThreatWarningTest_',dir='C:/Users/Administrator/AppData/Local/Temp'))
report={'checks':[],'samples':[]};state={'start':time.monotonic(),'ready':0}
bus=unreal.load_asset('/Game/SFX/EnemyFootsteps/SMX_EnemyArrivalWarning');bus.set_editor_property('auto_disable',False)
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def scenario(world,p):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'))
    manager=next(a for a in actors if a.get_class().get_name()=='BP_ThreatWarningManager_C')
    audio=manager.get_component_by_class(unreal.AudioComponent)
    widget=manager.get_editor_property('ThreatWidget');assert widget
    label=widget.get_editor_property('ThreatLabel')
    report['map']=unreal.GameplayStatics.get_current_level_name(world)
    original_state=enemy.get_editor_property('EnemyState')
    def now():return unreal.GameplayStatics.get_time_seconds(world)
    def alpha():return widget.get_render_opacity()
    def pending():return enemy.get_editor_property('bSpawnWarningPending')
    def sample():report['samples'].append({'time':now(),'pending':pending() if unreal.SystemLibrary.is_valid(enemy) else False,'mode':manager.get_editor_property('DesiredMode'),'alpha':alpha(),'text':str(label.get_text()),'audio_playing':audio.is_playing()})
    assert pending() and enemy.get_editor_property('hidden') and not enemy.get_actor_enable_collision()
    # The warning now originates in the kitchen, beyond earshot of the roadside spawn.
    p.set_actor_location(unreal.Vector(1000,650,298),False,True)
    unreal.AudioMixerLibrary.start_recording_output(world,60,bus)
    capture_start=time.monotonic();report['record_start_game_time']=now()
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    unreal.SystemLibrary.execute_console_command(world,'t.MaxFPS 30')
    unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    origin=enemy.get_actor_location();start=now();yield .2
    assert str(label.get_text())=='HIDE' and alpha()==1 and audio.is_playing()
    assert audio.get_editor_property('allow_spatialization')
    assert (audio.get_world_location()-origin).length()<100
    unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(out/'hide.png'))
    report['checks'].append('hide_and_clear_warning_audio_before_spawn')
    if 'WarningDeathTest' in unreal.SystemLibrary.get_command_line():
        p.call_method('Die');yield .35
        assert unreal.GameplayStatics.is_game_paused(world) and alpha()==0 and not audio.is_playing()
        report['checks'].append('death_clears_hide_and_warning_sound_while_paused')
        checkpoint=next(a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C')
        checkpoint.call_method('RespawnAtCheckpoint');yield .2
        assert pending() and str(label.get_text())=='HIDE' and alpha()==1 and audio.is_playing()
        report['checks'].append('respawn_resumes_remaining_warning_without_stale_run')
        while pending():yield .05
        yield 1
        assert alpha()==0 and not audio.is_playing()
        report['passed']=True;return
    while now()-start<4.6:
        assert pending() and enemy.get_editor_property('hidden') and not enemy.get_actor_enable_collision()
        assert (enemy.get_actor_location()-origin).length()<.1,'Enemy moved during warning'
        assert p.get_editor_property('Current HP')>0
        sample();yield .05
    while pending() and now()-start<5.5:sample();yield .02
    assert not pending() and not enemy.get_editor_property('hidden') and enemy.get_actor_enable_collision()
    report['spawn_after_game_seconds']=now()-start
    assert 4.9<=report['spawn_after_game_seconds']<=5.25
    yield .15
    assert not audio.is_playing()
    report['warning_end_audio_seconds']=time.monotonic()-capture_start
    report['checks'].append('exact_five_second_noncolliding_immobile_warning_then_appear')
    # Keep the enemy stationary at a safe test distance; detection remains the real Blueprint logic.
    enemy.get_controller().stop_movement();enemy.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    p.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    yield .9
    assert alpha()==0 and manager.get_editor_property('DesiredMode')==0
    report['checks'].append('hide_fades_after_spawn_when_not_chased')
    origin=enemy.get_actor_location();forward=enemy.get_actor_forward_vector();right=enemy.get_actor_right_vector()
    for delta in (forward*230,right*230,right*-230,forward*-230):
        p.set_actor_location(origin+delta,False,True)
        if enemy.call_method('CanSeePlayer'):break
    start=now()
    while now()-start<5 and not str(enemy.get_editor_property('EnemyState')).endswith(': 2>'):yield .05
    assert str(enemy.get_editor_property('EnemyState')).endswith(': 2>')
    yield .15;assert str(label.get_text())=='RUN' and alpha()==1
    unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(out/'run.png'))
    report['checks'].append('natural_chase_switches_to_run')
    p.set_actor_location(unreal.Vector(-5000,-5000,300),False,True)
    start=now()
    while now()-start<6:
        assert unreal.SystemLibrary.is_valid(enemy) and alpha()==1 and str(label.get_text())=='RUN'
        sample();yield .1
    report['checks'].append('run_persists_through_six_second_lost_sight')
    # Freeze AI updates, then verify the recorded threat stays visible until actor destruction.
    unreal.SystemLibrary.clear_timer(enemy,'UpdateAI')
    yield .3;assert alpha()==1 and manager.get_editor_property('RunCount')==1 and enemy.get_editor_property('bThreatRunLatched')
    report['checks'].append('run_latched_while_enemy_exists')
    enemy.destroy_actor();yield .35
    middle=alpha();assert .2<middle<.9,('No gradual fade',middle)
    unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(out/'run_fading.png'))
    yield .6;assert alpha()==0 and manager.get_editor_property('DesiredMode')==0
    report['fade_middle_opacity']=middle;report['checks'].append('run_fades_over_point_eight_seconds_after_destroy')
    unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'WarningAudio',str(out),bus)
    yield .5;assert (out/'WarningAudio.wav').exists()
    report['passed']=True
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (out/'report.json').write_text(json.dumps(report,indent=2));unreal.log('THREAT_WARNING_TEST '+str(out/'report.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    if time.monotonic()<state['ready']:return
    try:
        if time.monotonic()-state['start']>100:raise RuntimeError('PIE timeout')
        if 'run' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            p=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not p:return
            state['run']=scenario(world,p)
        state['ready']=time.monotonic()+next(state['run'])
    except StopIteration:finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
