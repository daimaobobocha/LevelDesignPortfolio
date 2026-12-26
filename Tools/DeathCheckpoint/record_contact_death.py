"""Record natural first-person chase/death and the real death-menu retry action."""
import unreal,time,tempfile,json,traceback
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_ContactDeathDemo_',dir='C:/Users/Administrator/AppData/Local/Temp'))
frames=out/'frames';frames.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
actors_api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
spawn=next(a for a in actors_api.get_all_level_actors() if a.get_class().get_name()=='BP_ShooterCharacter_C')
spawn.set_actor_location(unreal.Vector(1000,650,296),False,True)
spawn.set_actor_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0),False)
report={'frames':[],'samples':[],'events':[],'camera_mode':'player','demo':True,
        'video_title':'ENEMY CONTACT - INSTANT DEATH','video_name':'Enemy_InstantDeath_Demo.mp4',
        'phase_captions':{'watch':'NO HEALTH BAR | NATURAL ENEMY DETECTION','chased':'ENEMY CHASING','dead':'INSTANT DEATH','respawn':'RETURNED TO START CHECKPOINT'},
        'setup':'Transient living-room player start before PIE; no map saved','forced_enemy_states':0,'manual_death_calls':0}
state={'start':time.monotonic(),'warmup':0,'phase':'warmup','frame':0}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def event(label):report['events'].append({'seconds':time.monotonic()-state['record_start'],'label':label})

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    report['frame_count']=state['frame'];(out/'recording.json').write_text(json.dumps(report,indent=2))
    unreal.log('CONTACT_DEATH_DEMO '+str(out/'recording.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        if time.monotonic()-state['start']>120:raise RuntimeError('Demo timed out')
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        p=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not p:return
        if 'pc' not in state:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state.update(pc=unreal.GameplayStatics.get_player_controller(world,0),
                enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol')),
                checkpoint=next(a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C'),
                manager=next(a for a in actors if a.get_class().get_name()=='BP_ChaseAudioManager_C'),
                menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C'))
            state['pc'].set_view_target_with_blend(p,0)
            state['pc'].set_control_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0))
            for cmd in ('t.MaxFPS 30','t.OverrideFPS 0','DisableAllScreenMessages'):unreal.SystemLibrary.execute_console_command(world,cmd)
            report['initial_hp']=p.get_editor_property('Current HP')
        now=time.monotonic();enemy=state['enemy'];checkpoint=state['checkpoint']
        if state['phase']=='warmup':
            state['warmup']+=1
            if state['warmup']<40:return
            state['menu'].get_editor_property('MenuWidget').call_method('ResumeGame')
            state.update(phase='watch',record_start=now)
            unreal.AudioMixerLibrary.start_recording_output(world,60,None)
            event('RECORDING STARTED')
        elapsed=now-state['record_start'];dead=checkpoint.get_editor_property('bIsDead')
        hp=p.get_editor_property('Current HP');pos=p.get_actor_location()
        chasing=unreal.SystemLibrary.is_valid(enemy) and str(enemy.get_editor_property('EnemyState')).endswith(': 2>')
        if state['phase'] in ('watch','chased'):
            if dead:
                assert hp==0 and unreal.GameplayStatics.is_game_paused(world)
                state.update(phase='dead',phase_start=now);event('ENEMY KILLED PLAYER')
            else:
                assert hp==report['initial_hp'],'Incremental damage occurred'
                eye=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                target=enemy.get_actor_location()+unreal.Vector(0,0,55)
                wanted=unreal.MathLibrary.find_look_at_rotation(eye,target);wanted.pitch=0
                state['pc'].set_control_rotation(unreal.MathLibrary.r_interp_to(state['pc'].get_control_rotation(),wanted,min(dt,.1),5))
                if state['phase']=='watch' and elapsed>1:
                    delta=unreal.Vector(955-pos.x,560-pos.y,0)
                    if delta.length()>35:p.add_movement_input(delta.normal(),.45,False)
                if chasing and state['phase']=='watch':
                    state.update(phase='chased',phase_start=now);event('NATURAL CHASE STARTED')
                if elapsed>25:raise RuntimeError('Enemy did not reach player')
        elif state['phase']=='dead' and now-state['phase_start']>4:
            assert not state['manager'].get_editor_property('bChaseAudioActive')
            assert unreal.MenuValidationLibrary.dispatch_widget_key(checkpoint.get_editor_property('DeathWidget'),'R',False)
            assert not checkpoint.get_editor_property('bIsDead')
            state.update(phase='respawn',phase_start=now);event('PRESSED R - CHECKPOINT RESPAWN')
        elif state['phase']=='respawn':
            assert hp>0 and not unreal.GameplayStatics.is_game_paused(world)
            # Turn toward the entrance and take a short normal step after retry.
            wanted=unreal.MathLibrary.find_look_at_rotation(pos,unreal.Vector(280,450,pos.z));wanted.pitch=0
            state['pc'].set_control_rotation(unreal.MathLibrary.r_interp_to(state['pc'].get_control_rotation(),wanted,min(dt,.1),3))
            if now-state['phase_start']<1.2:p.add_movement_input(p.get_actor_forward_vector(),.35,False)
            if now-state['phase_start']>4:
                unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'GameplayAudio',str(out),None)
                state.update(phase='export',phase_start=now)
        elif state['phase']=='export':
            if now-state['phase_start']>1:
                assert (out/'GameplayAudio.wav').exists()
                report.update(passed=True,audio_file=str(out/'GameplayAudio.wav'),duration_seconds=elapsed,final_hp=hp)
                finish()
            return
        path=frames/('frame_%05d.png'%state['frame'])
        assert unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(path))
        report['frames'].append({'file':path.name,'seconds':elapsed,'phase':state['phase']})
        report['samples'].append({'seconds':elapsed,'hp':hp,'dead':dead,'chasing':chasing,'position':pos.to_tuple(),'chase_audio':state['manager'].get_editor_property('bChaseAudioActive')})
        state['frame']+=1
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
