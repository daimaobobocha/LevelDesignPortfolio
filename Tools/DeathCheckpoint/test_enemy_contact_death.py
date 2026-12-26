"""PIE regression: natural chase, physical contact, checkpoint and HUD in each map."""
import unreal,time,tempfile,json,traceback
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_ContactDeathTest_'))
report={'checks':[]};state={'start':time.monotonic(),'ready':0}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def scenario(world,player):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'))
    checkpoint=next(a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C')
    chase=next(a for a in actors if a.get_class().get_name()=='BP_ChaseAudioManager_C')
    report['map']=unreal.GameplayStatics.get_current_level_name(world)
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    unreal.SystemLibrary.execute_console_command(world,'t.MaxFPS 30')
    unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    yield 1
    def hud_check():
        found=0
        for path in ('/Game/UI_ShooterBulletCounter','/Game/Variant_Shooter/UI/UI_ShooterBulletCounter'):
            cls=unreal.load_class(None,path+'.UI_ShooterBulletCounter_C')
            for widget in unreal.WidgetLibrary.get_all_widgets_of_class(world,cls,False):
                life=widget.get_editor_property('LifeBar')
                assert life.get_visibility()==unreal.SlateVisibility.COLLAPSED
                assert life.get_parent().get_parent().get_visibility()==unreal.SlateVisibility.COLLAPSED
                found+=1
        assert found>0,'No runtime HUD instance found'
        report['hud_instances']=found
    hud_check();report['checks'].append('health_bar_and_frame_collapsed_in_runtime_hud')
    unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(out/'hud.png'))
    assert not checkpoint.get_editor_property('bIsDead')
    report['initial_hp']=player.get_editor_property('Current HP')
    # Place player in an open part of the living room and let the enemy detect/approach normally.
    player.set_actor_location(unreal.Vector(1000,650,296),False,True)
    pc=unreal.GameplayStatics.get_player_controller(world,0)
    pc.set_control_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0))
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    hp_values=[];saw_chase=False;start=time.monotonic()
    while time.monotonic()-start<25:
        hp=player.get_editor_property('Current HP');hp_values.append(hp)
        if str(enemy.get_editor_property('EnemyState')).endswith(': 2>'):saw_chase=True
        if checkpoint.get_editor_property('bIsDead'):break
        yield .03
    assert saw_chase,'No natural chase before contact'
    assert checkpoint.get_editor_property('bIsDead'),'Enemy did not kill player'
    assert hp_values[-1]==0 and all(x in (report['initial_hp'],0) for x in hp_values),'Incremental damage still present'
    assert unreal.GameplayStatics.is_game_paused(world)
    yield .5
    assert not chase.get_editor_property('bChaseAudioActive')
    assert checkpoint.get_editor_property('DeathWidget').is_in_viewport()
    report['checks'].append('natural_chase_one_hit_death_paused_death_ui_audio_stopped')
    report['hp_values']=list(dict.fromkeys(hp_values))
    unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(out/'death.png'))
    checkpoint.call_method('RespawnAtCheckpoint');yield .5
    assert not checkpoint.get_editor_property('bIsDead') and not unreal.GameplayStatics.is_game_paused(world)
    assert player.get_editor_property('Current HP')==player.get_editor_property('Max HP')
    hud_check();report['checks'].append('respawn_restores_internal_hp_and_keeps_health_ui_hidden')
    # Isolate physical collision from the attack timer: no AI update may cause this death.
    unreal.SystemLibrary.clear_timer(enemy,'UpdateAI')
    assert not unreal.SystemLibrary.is_timer_active(enemy,'UpdateAI')
    enemy.get_controller().stop_movement()
    enemy.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    enemy.set_actor_location(unreal.Vector(1000,650,1000),False,True)
    player.set_actor_location(unreal.Vector(1200,650,1000),False,True)
    yield .25
    assert not checkpoint.get_editor_property('bIsDead'),'Died before contact'
    hit=player.set_actor_location(unreal.Vector(1000,650,1000),True,False)
    yield .25
    assert checkpoint.get_editor_property('bIsDead'),'Swept capsule contact failed to kill'
    assert player.get_editor_property('Current HP')==0
    report['checks'].append('physical_capsule_contact_kills_without_ai_attack_timer')
    checkpoint.call_method('RespawnAtCheckpoint');yield .3
    hud_check();assert not checkpoint.get_editor_property('bIsDead')
    report['checks'].append('second_respawn_successful')
    report['passed']=True

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (out/'report.json').write_text(json.dumps(report,indent=2))
    unreal.log('CONTACT_DEATH_TEST '+str(out/'report.json'))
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
