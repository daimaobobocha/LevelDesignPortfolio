"""Natural, lethal chase around living room/kitchen/hall/bathroom; no runtime teleports."""
import unreal,time,tempfile,json,traceback
from pathlib import Path
warning_demo='WarningDemo' in unreal.SystemLibrary.get_command_line()
out=Path(tempfile.mkdtemp(prefix='RE01_HideRunDemo_' if warning_demo else 'RE01_ChaseLoopDemo_',dir='C:/Users/Administrator/AppData/Local/Temp'));frames=out/'frames';frames.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
spawn=next(a for a in api.get_all_level_actors() if a.get_class().get_name()=='BP_ShooterCharacter_C')
spawn.set_actor_location(unreal.Vector(450,1000,296),False,True)
spawn.set_actor_rotation(unreal.Rotator(pitch=0,yaw=90,roll=0),False)
bus=unreal.load_asset('/Game/SFX/Chase/SMX_ChaseTension');bus.set_editor_property('auto_disable',False)
warning_bus=unreal.load_asset('/Game/SFX/EnemyFootsteps/SMX_EnemyArrivalWarning') if warning_demo else None
if warning_bus:warning_bus.set_editor_property('auto_disable',False)
route=[('walk',150,1000,'kitchen'),('walk',150,780,'kitchen'),('door','BP_Door_OneSide_C_1','hall'),
       ('walk',150,550,'hall'),('walk',180,450,'bathroom'),('door','BP_Door_C_2','bathroom'),
       ('walk',440,450,'bathroom'),('walk',440,150,'bathroom'),('walk',520,150,'living'),('door','BP_Door_C_4','living'),
       ('walk',780,150,'living'),('walk',780,650,'living'),('walk',1050,780,'living'),('walk',1300,780,'living'),
       ('walk',1730,700,'living'),('walk',1750,150,'living'),('walk',1600,120,'living'),('walk',800,120,'living')]
report={'frames':[],'samples':[],'events':[],'camera_mode':'player','demo':True,
        'video_title':'CHASE - KITCHEN / HALL / BATHROOM / LIVING ROOM','video_name':'Extended_Chase_Demo.mp4',
        'phase_captions':{'watch':'WAITING FOR THE ENEMY','living':'ESCAPING THROUGH LIVING ROOM','kitchen':'THROUGH THE KITCHEN','hall':'THROUGH THE BACK HALL','bathroom':'THROUGH THE BATHROOM','hide':'BREAKING LINE OF SIGHT','finish_run':'KEEP RUNNING','safe':'CHASE ENDED - AUDIO FADES OUT','export':'CHASE ENDED'},
        'setup':'Transient player start before PIE; no map saves','runtime_teleports':0,'invulnerability':False,'forced_enemy_states':0}
state={'start':time.monotonic(),'phase':'warmup','warmup':0,'frame':0,'step':0,'key_up':0}
if warning_demo:report.update(video_name='HIDE_RUN_Gameplay_Demo.mp4',no_captions=True,warning_demo=True)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def event(text):report['events'].append({'seconds':time.monotonic()-state['record_start'],'label':text})
def finish():
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    report['frame_count']=state['frame'];(out/'recording.json').write_text(json.dumps(report,indent=2))
    unreal.log('CHASE_LOOP_DEMO '+str(out/'recording.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def aim(world,target,dt):
    eye=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
    wanted=unreal.MathLibrary.find_look_at_rotation(eye,target);wanted.pitch=0
    state['pc'].set_control_rotation(unreal.MathLibrary.r_interp_to(state['pc'].get_control_rotation(),wanted,min(dt,.1),7))
def tick(dt):
    try:
        if time.monotonic()-state['start']>150:raise RuntimeError('Recording timeout')
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        p=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not p:return
        if 'pc' not in state:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state.update(pc=unreal.GameplayStatics.get_player_controller(world,0),enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol')),
                manager=next(a for a in actors if a.get_class().get_name()=='BP_ChaseAudioManager_C'),actors={a.get_name():a for a in actors},
                menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C'),movement=p.get_component_by_class(unreal.CharacterMovementComponent))
            state['pc'].set_view_target_with_blend(p,0);state['pc'].set_control_rotation(unreal.Rotator(pitch=0,yaw=90,roll=0))
            for cmd in ('t.MaxFPS 30','t.OverrideFPS 0','DisableAllScreenMessages'):unreal.SystemLibrary.execute_console_command(world,cmd)
            report['map']=unreal.GameplayStatics.get_current_level_name(world);report['initial_hp']=p.get_editor_property('Current HP')
            report['chase_volume']=state['manager'].get_editor_property('ChaseVolume');assert report['chase_volume']==1.0
            if warning_demo:
                state['threat']=next(a for a in actors if a.get_class().get_name()=='BP_ThreatWarningManager_C')
                state['widget']=state['threat'].get_editor_property('ThreatWidget')
        now=time.monotonic();enemy=state['enemy'];alive=unreal.SystemLibrary.is_valid(enemy)
        if state['phase']=='warmup':
            state['warmup']+=1
            if state['warmup']<40:return
            state['menu'].get_editor_property('MenuWidget').call_method('ResumeGame')
            state.update(record_start=now,phase='watch')
            unreal.AudioMixerLibrary.start_recording_output(world,90,None)
            unreal.AudioMixerLibrary.start_recording_output(world,90,bus)
            if warning_bus:unreal.AudioMixerLibrary.start_recording_output(world,90,warning_bus)
            event('RECORDING STARTED')
        elapsed=now-state['record_start'];pos=p.get_actor_location()
        if state['key_up'] and now>=state['key_up']:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);state['key_up']=0
        assert p.get_editor_property('Current HP')>0,'Caught during route at step '+str(state['step'])
        chasing=alive and str(enemy.get_editor_property('EnemyState')).endswith(': 2>')
        active=state['manager'].get_editor_property('bChaseAudioActive')
        if warning_demo:
            pending=alive and enemy.get_editor_property('bSpawnWarningPending')
            if pending and elapsed>.2:
                assert enemy.get_editor_property('hidden') and not enemy.get_actor_enable_collision()
                assert str(state['widget'].get_editor_property('ThreatLabel').get_text())=='HIDE' and state['widget'].get_render_opacity()==1
                state['saw_hide']=True
            if not pending and not state.get('appeared'):
                assert state.get('saw_hide') and 4.8<elapsed<5.3
                state['appeared']=elapsed;event('ENEMY APPEARED AFTER FIVE-SECOND HIDE WARNING')
        if state['phase']=='watch':
            aim(world,enemy.get_actor_location()+unreal.Vector(0,0,55),dt)
            if chasing:
                state.update(phase='kitchen',step_start=now,chase_start=now);event('NATURAL CHASE STARTED')
            elif elapsed>18:raise RuntimeError('No natural chase')
        elif state['phase'] in ('living','kitchen','hall','bathroom'):
            if state['step']>=len(route):
                assert now-state['chase_start']>=10,'Chase demonstration was too short'
                state.update(phase='finish_run',phase_start=now);event('LOOP COMPLETED - CONTINUING TO RUN')
            else:
                action=route[state['step']];state['phase']=action[-1]
                if action[0]=='walk':
                    target=unreal.Vector(action[1],action[2],pos.z);delta=target-pos
                    aim(world,target+unreal.Vector(0,0,60),dt)
                    if delta.length()<22:
                        state['movement'].stop_movement_immediately();state['step']+=1;state['step_start']=now
                        event('REACHED '+str(action[1:]))
                    else:
                        p.add_movement_input(delta.normal(),min(1,delta.length()/70),False)
                        if now-state['step_start']>6:raise RuntimeError('Blocked at '+str((state['step'],pos.to_tuple())))
                else:
                    door=state['actors'][action[1]];mesh=next(c for c in door.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
                    aim(world,mesh.get_world_location()+unreal.Vector(0,0,30),dt)
                    if mesh.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION:
                        state['step']+=1;state['step_start']=now;event('OPENED '+action[1])
                    elif now-state['step_start']>.25 and not state.get('door_pressed')==state['step']:
                        unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state['key_up']=now+.12;state['door_pressed']=state['step']
                    elif now-state['step_start']>2:raise RuntimeError('Door failed '+action[1])
                if not alive:
                    assert state['step']>=12 and now-state['chase_start']>=10,'Enemy disappeared too early'
                    state.update(phase='safe',phase_start=now);event('TEN-SECOND LOSS - ENEMY DESPAWNED')
        elif state['phase']=='hide':
            aim(world,unreal.Vector(720,750,pos.z+60),dt)
            if not alive and not active:
                state.update(phase='safe',phase_start=now);event('CHASE ENDED')
            elif now-state['phase_start']>18:raise RuntimeError('Still chased in final cover')
        elif state['phase']=='finish_run':
            delta=unreal.Vector(800-pos.x,650-pos.y,0)
            aim(world,unreal.Vector(800,650,pos.z+60),dt)
            if delta.length()>25:p.add_movement_input(delta.normal(),.7,False)
            if not alive:state['phase']='safe';state['phase_start']=now;event('TEN-SECOND LOSS - ENEMY DESPAWNED')
            elif now-state['phase_start']>7:raise RuntimeError('Enemy still chasing at finish')
        elif state['phase']=='safe' and now-state['phase_start']>2:
            if warning_demo:assert state['widget'].get_render_opacity()==0 and not active
            unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'GameplayAudio',str(out),None)
            unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'ChaseAudio',str(out),bus)
            if warning_bus:unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'WarningAudio',str(out),warning_bus)
            state.update(phase='export',phase_start=now)
        elif state['phase']=='export':
            if now-state['phase_start']>1:
                assert (out/'GameplayAudio.wav').exists() and (out/'ChaseAudio.wav').exists()
                report.update(passed=True,audio_file=str(out/'GameplayAudio.wav'),duration_seconds=elapsed,final_hp=p.get_editor_property('Current HP'))
                if warning_demo:
                    assert (out/'WarningAudio.wav').exists()
                    report.update(appearance_seconds=state['appeared'],hide_verified=state['saw_hide'],run_verified=state.get('saw_run',False),fade_verified=True)
                    assert report['run_verified']
                finish()
            return
        path=frames/('frame_%05d.png'%state['frame']);assert unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(path))
        report['frames'].append({'file':path.name,'seconds':elapsed,'phase':state['phase']})
        report['samples'].append({'seconds':elapsed,'game_time':unreal.GameplayStatics.get_time_seconds(world),'position':pos.to_tuple(),'enemy_position':enemy.get_actor_location().to_tuple() if alive else None,'detected':enemy.get_editor_property('CanDetectPlayer') if alive else False,'last_seen':enemy.get_editor_property('LastSeenTime') if alive else None,'enemy_alive':alive,'chasing':chasing,'chase_audio':active,'hp':p.get_editor_property('Current HP'),'step':state['step']})
        if warning_demo:
            label=str(state['widget'].get_editor_property('ThreatLabel').get_text());alpha=state['widget'].get_render_opacity()
            report['samples'][-1].update(threat_text=label,threat_opacity=alpha,warning_pending=pending)
            if chasing and label=='RUN' and alpha==1:state['saw_run']=True
        state['frame']+=1
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
