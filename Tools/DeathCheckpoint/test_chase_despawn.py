"""PIE integration test of detection, attack, reacquisition and lost-target despawn."""
import unreal,time,json,tempfile,traceback
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_ChaseDespawnTest_'))
report={'checks':[],'samples':[]};state={'start':time.monotonic(),'ready':0}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def scenario(world,player):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    e=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'))
    report['map']=unreal.GameplayStatics.get_current_level_name(world)
    assert e.get_editor_property('bDisappearWhenChaseLost')
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    unreal.SystemLibrary.execute_console_command(world,'t.MaxFPS 30')
    unreal.SystemLibrary.execute_console_command(world,'t.OverrideFPS 30')
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    player.set_editor_property('can_be_damaged',False)
    def now():return unreal.GameplayStatics.get_time_seconds(world)
    def alive():return unreal.SystemLibrary.is_valid(e)
    def reveal():
        pos=e.get_actor_location()+e.get_actor_forward_vector()*110
        player.set_actor_location(pos,False,True)
    def sample():
        if alive():report['samples'].append({'time':now(),'state':str(e.get_editor_property('EnemyState')),'detected':e.get_editor_property('CanDetectPlayer'),'last_seen':e.get_editor_property('LastSeenTime'),'hp':player.get_editor_property('Current HP')})
    yield .5
    reveal();start=now()
    while now()-start<6:
        assert alive(),'Enemy disappeared before chase'
        sample()
        if str(e.get_editor_property('EnemyState')).endswith(': 2>'):break
        yield .1
    else:raise AssertionError('Natural detection did not enter chase')
    report['checks'].append('natural_detection_entered_chase')
    next_attack=e.get_editor_property('NextAttackTime');start=now()
    while now()-start<1.3:
        assert alive(),'Enemy disappeared during attack'
        sample();yield .1
    assert e.get_editor_property('NextAttackTime')>next_attack,'No attack observed'
    report['checks'].append('attack_stop_did_not_despawn')
    player.set_actor_location(unreal.Vector(-5000,-5000,300),False,True)
    start=now();old_seen=e.get_editor_property('LastSeenTime')
    while now()-start<2:
        assert alive(),'Despawned during brief target loss'
        sample();yield .1
    assert not e.get_editor_property('CanDetectPlayer')
    reveal();start=now()
    while now()-start<1:
        assert alive(),'Despawned during reacquisition'
        sample();yield .1
    assert e.get_editor_property('CanDetectPlayer') and e.get_editor_property('LastSeenTime')>old_seen
    report['checks'].append('brief_loss_reacquired_and_reset_timeout')
    player.set_actor_location(unreal.Vector(-5000,-5000,300),False,True)
    last_seen=e.get_editor_property('LastSeenTime');report['final_last_seen']=last_seen
    start=now()
    while alive() and now()-start<7:
        sample();yield .05
    assert not alive(),'Enemy remained after losing target'
    elapsed=now()-last_seen
    assert 4.95<=elapsed<=5.4,('Unexpected chase-loss timeout',elapsed)
    report['despawn_after_last_seen_seconds']=elapsed
    report['checks'].append('five_second_loss_despawned')
    assert not any(a.actor_has_tag('LivingRoomPatrol') for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor))
    report['passed']=True
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (out/'report.json').write_text(json.dumps(report,indent=2))
    unreal.log('CHASE_DESPAWN_TEST '+str(out/'report.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    if time.monotonic()<state['ready']:return
    try:
        if time.monotonic()-state['start']>100:raise RuntimeError('PIE timeout')
        if 'run' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not player:return
            state['run']=scenario(world,player)
        state['ready']=time.monotonic()+next(state['run'])
    except StopIteration:finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
