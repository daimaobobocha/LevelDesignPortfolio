"""First-person chase demo using real movement/E input; transient start in living room."""
import unreal,time,json,tempfile,traceback,math
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_PlayerChaseDemo_'));frames=out/'frames';frames.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
spawn=next(a for a in api.get_all_level_actors() if a.get_class().get_name()=='BP_ShooterCharacter_C')
spawn.set_actor_location(unreal.Vector(1000,650,296),False,True)
spawn.set_actor_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0),False)
report={'frames':[],'events':[],'samples':[],'camera_mode':'player','demo':True,'teleports_during_recording':0,'forced_enemy_states':0,'start':'Temporary living-room player placement before PIE; no level saved'}
state={'start':time.monotonic(),'phase':'warmup','warmup':0,'frame':0,'step':0,'key_up':0}
route=[('walk',800,550,'RETREATING'),('walk',770,450,'RETREATING'),('walk',770,150,'RETREATING'),('walk',700,150,'REACHING THE DOOR'),('door','BP_Door_C_4','OPENING DOOR'),
       ('walk',440,150,'BREAKING LINE OF SIGHT'),('walk',440,450,'ESCAPING'),('walk',380,450,'REACHING HALL DOOR'),('door','BP_Door_C_2','OPENING HALL DOOR'),
       ('walk',160,450,'HIDING'),('walk',160,240,'WAITING IN COVER')]
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def event(label):
    report['events'].append({'seconds':time.monotonic()-state['record_start'],'label':label})
def finish():
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    report['frame_count']=state['frame'];(out/'recording.json').write_text(json.dumps(report,indent=2))
    unreal.log('PLAYER_CHASE_DEMO '+str(out/'recording.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def aim(world,target,dt):
    eye=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
    wanted=unreal.MathLibrary.find_look_at_rotation(eye,target)
    wanted.pitch=0
    state['pc'].set_control_rotation(unreal.MathLibrary.r_interp_to(state['pc'].get_control_rotation(),wanted,min(dt,.1),5))
def tick(dt):
    try:
        if time.monotonic()-state['start']>180:raise RuntimeError('Recording timeout')
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        p=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not p:return
        if 'pc' not in state:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state.update(pc=unreal.GameplayStatics.get_player_controller(world,0),player=p,enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol')),
                manager=next(a for a in actors if a.get_class().get_name()=='BP_ChaseAudioManager_C'),actors={a.get_name():a for a in actors},
                menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C'),movement=p.get_component_by_class(unreal.CharacterMovementComponent))
            state['pc'].set_view_target_with_blend(p,0)
            state['pc'].set_control_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0))
            for cmd in ('t.MaxFPS 30','t.OverrideFPS 0','DisableAllScreenMessages'):unreal.SystemLibrary.execute_console_command(world,cmd)
            report['map']=unreal.GameplayStatics.get_current_level_name(world)
            report['initial_hp']=p.get_editor_property('Current HP')
        enemy=state['enemy'];alive=unreal.SystemLibrary.is_valid(enemy);now=time.monotonic()
        if state['phase']=='warmup':
            state['warmup']+=1
            if state['warmup']<40:return
            state['menu'].get_editor_property('MenuWidget').call_method('ResumeGame')
            # Preserve normal HUD; only the start menu is dismissed.
            state.update(record_start=now,phase='watch',phase_start=now)
            unreal.AudioMixerLibrary.start_recording_output(world,90,None)
            event('WAITING IN LIVING ROOM')
        elapsed=now-state['record_start'];pos=p.get_actor_location()
        if state['key_up'] and now>=state['key_up']:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);state['key_up']=0
        assert p.get_editor_property('Current HP')>0,'Player died during escape'
        chasing=alive and str(enemy.get_editor_property('EnemyState')).endswith(': 2>')
        active=state['manager'].get_editor_property('bChaseAudioActive')
        phase=state['phase']
        if phase=='watch':
            if alive:aim(world,enemy.get_actor_location()+unreal.Vector(0,0,55),dt)
            if elapsed>1:
                approach=unreal.Vector(955-pos.x,560-pos.y,0)
                if approach.length()>35:p.add_movement_input(approach.normal(),.45,False)
            if chasing and active:
                state.update(phase='chased',phase_start=now);event('CHASE STARTED')
            elif elapsed>15:raise RuntimeError('Enemy did not detect player at living-room start')
        elif phase=='chased':
            aim(world,enemy.get_actor_location()+unreal.Vector(0,0,55),dt)
            if now-state['phase_start']>2:
                state.update(phase='escape',step_start=now);event('RETREATING')
        elif phase=='escape':
            if state['step']>=len(route):
                state.update(phase='hide',phase_start=now);event('WAITING IN COVER')
            else:
                action=route[state['step']]
                if action[0]=='walk':
                    target=unreal.Vector(action[1],action[2],pos.z);delta=target-pos
                    if delta.length()<18:
                        state['movement'].stop_movement_immediately();state['step']+=1;state['step_start']=now
                        if state['step']<len(route):event(route[state['step']][-1])
                    else:
                        # Early retreat looks back at the pursuer, then turn toward escape.
                        if state['step']==0 and alive:aim(world,enemy.get_actor_location()+unreal.Vector(0,0,55),dt)
                        else:aim(world,target+unreal.Vector(0,0,60),dt)
                        p.add_movement_input(delta.normal(),min(1,delta.length()/90),False)
                        if now-state['step_start']>7:raise RuntimeError('Blocked movement '+str((state['step'],pos.to_tuple())))
                else:
                    door=state['actors'][action[1]]
                    mesh=next(c for c in door.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
                    aim(world,mesh.get_world_location()+unreal.Vector(0,0,80),dt)
                    if mesh.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION:
                        state['step']+=1;state['step_start']=now
                        if state['step']<len(route):event(route[state['step']][-1])
                    elif now-state['step_start']>.5 and not state.get('door_pressed')==state['step']:
                        unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state['key_up']=now+.12;state['door_pressed']=state['step']
                    elif now-state['step_start']>3:raise RuntimeError('E did not open escape door '+action[1])
        elif phase=='hide':
            aim(world,unreal.Vector(300,450,pos.z+50),dt)
            if not alive and not active and now-state['phase_start']>1:
                state.update(phase='safe',phase_start=now);event('CHASE ENDED - AMBIENCE FADES OUT')
            elif now-state['phase_start']>15:raise RuntimeError('Enemy retained chase in hiding place')
        elif phase=='safe' and now-state['phase_start']>3:
            unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'GameplayAudio',str(out),None)
            state.update(phase='export',phase_start=now)
        elif phase=='export' and now-state['phase_start']>1:
            assert (out/'GameplayAudio.wav').exists()
            report.update(passed=True,audio_file=str(out/'GameplayAudio.wav'),final_hp=p.get_editor_property('Current HP'),duration_seconds=elapsed)
            finish();return
        if phase!='export':
            path=frames/('frame_%05d.png'%state['frame'])
            assert unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(path))
            report['frames'].append({'file':path.name,'seconds':elapsed,'phase':state['phase']})
            row={'seconds':elapsed,'position':pos.to_tuple(),'enemy_position':enemy.get_actor_location().to_tuple() if alive else None,'detected':enemy.get_editor_property('CanDetectPlayer') if alive else False,'enemy_alive':alive,'chasing':chasing,'chase_audio':active,'hp':p.get_editor_property('Current HP')}
            if alive:
                row.update(in_range=enemy.get_editor_property('PlayerInRange'),can_see=str(enemy.call_method('CanSeePlayer')),
                    enemy_box=str(enemy.get_editor_property('Box').get_world_location()),box_extent=str(enemy.get_editor_property('Box').get_scaled_box_extent()),
                    player_eyes=str(p.get_actor_eyes_view_point()),enemy_eyes=str(enemy.get_actor_eyes_view_point()))
            report['samples'].append(row)
            state['frame']+=1
        if elapsed>80:raise RuntimeError('Demo exceeded 80 seconds')
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
