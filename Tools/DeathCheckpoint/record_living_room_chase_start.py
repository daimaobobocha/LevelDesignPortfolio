"""Stationary player in living room: warning, enemy emerges, natural chase begins; stop."""
import unreal,time,json,tempfile,traceback
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_LivingRoomChaseStart_',dir='C:/Users/Administrator/AppData/Local/Temp'));frames=out/'frames';frames.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
spawn=next(a for a in api.get_all_level_actors() if a.get_class().get_name()=='BP_ShooterCharacter_C')
spawn.set_actor_location(unreal.Vector(1000,650,296),False,True)
spawn.set_actor_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0),False)
buses={n:unreal.load_asset(path) for n,path in [('WarningAudio','/Game/SFX/EnemyFootsteps/SMX_EnemyArrivalWarning'),('ChaseAudio','/Game/SFX/Chase/SMX_ChaseTension')]}
buses['EnemyFootsteps']=unreal.load_asset('/Game/SFX/EnemyFootsteps/SMX_EnemyFootsteps')
for bus in buses.values():bus.set_editor_property('auto_disable',False)
report={'frames':[],'samples':[],'events':[],'camera_mode':'player','demo':True,'no_captions':True,
        'video_name':'LivingRoom_Wait_Then_Chase.mp4','runtime_teleports':0,'movement_inputs':0,'forced_enemy_states':0,
        'setup':'Transient living-room player placement before PIE; no map saved'}
state={'start':time.monotonic(),'phase':'warmup','warmup':0,'frame':0}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def event(label):report['events'].append({'seconds':time.monotonic()-state['record_start'],'label':label})
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    report['frame_count']=state['frame'];(out/'recording.json').write_text(json.dumps(report,indent=2))
    unreal.log('LIVING_ROOM_CHASE_START '+str(out/'recording.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        if time.monotonic()-state['start']>100:raise RuntimeError('Recording timeout')
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        p=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not p:return
        if 'pc' not in state:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state.update(pc=unreal.GameplayStatics.get_player_controller(world,0),enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol')),
                audio=next(a for a in actors if a.get_class().get_name()=='BP_ChaseAudioManager_C'),
                threat=next(a for a in actors if a.get_class().get_name()=='BP_ThreatWarningManager_C'),
                menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C'))
            state['widget']=state['threat'].get_editor_property('ThreatWidget')
            state['pc'].set_view_target_with_blend(p,0);state['pc'].set_control_rotation(unreal.Rotator(pitch=0,yaw=120,roll=0))
            for cmd in ('t.MaxFPS 30','t.OverrideFPS 0','DisableAllScreenMessages'):unreal.SystemLibrary.execute_console_command(world,cmd)
        now=time.monotonic()
        if state['phase']=='warmup':
            state['warmup']+=1
            if state['warmup']<40:return
            state['menu'].get_editor_property('MenuWidget').call_method('ResumeGame')
            state.update(phase='wait',record_start=now,initial=p.get_actor_location())
            unreal.AudioMixerLibrary.start_recording_output(world,45,None)
            for bus in buses.values():unreal.AudioMixerLibrary.start_recording_output(world,45,bus)
            event('WAITING IN LIVING ROOM')
        if state['phase']=='export':
            if now-state['export_start']>.5:
                assert (out/'GameplayAudio.wav').exists()
                report.update(passed=True,audio_file=str(out/'GameplayAudio.wav'),duration_seconds=state['video_end'],chase_start_seconds=state['chase_start']-state['record_start'])
                finish()
            return
        elapsed=now-state['record_start'];enemy=state['enemy'];pos=p.get_actor_location()
        assert p.get_editor_property('Current HP')>0,'Player died before capture ended'
        assert abs(pos.x-state['initial'].x)<1 and abs(pos.y-state['initial'].y)<1,'Player moved from waiting spot'
        assert unreal.SystemLibrary.is_valid(enemy)
        pending=enemy.get_editor_property('bSpawnWarningPending')
        if not pending and not state.get('appeared'):
            state['appeared']=True;event('ENEMY APPEARED IN KITCHEN')
        eye=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
        wanted=unreal.MathLibrary.find_look_at_rotation(eye,enemy.get_actor_location()+unreal.Vector(0,0,55));wanted.pitch=0
        state['pc'].set_control_rotation(unreal.MathLibrary.r_interp_to(state['pc'].get_control_rotation(),wanted,min(dt,.1),5))
        chasing=str(enemy.get_editor_property('EnemyState')).endswith(': 2>')
        if chasing and 'chase_start' not in state:
            state.update(phase='chased',chase_start=now);event('ENEMY NATURALLY STARTED CHASING')
        widget=state['widget'];text=str(widget.get_editor_property('ThreatLabel').get_text());alpha=widget.get_render_opacity()
        path=frames/('frame_%05d.png'%state['frame']);assert unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(path))
        report['frames'].append({'file':path.name,'seconds':elapsed,'phase':state['phase']})
        report['samples'].append({'seconds':elapsed,'position':pos.to_tuple(),'enemy_position':enemy.get_actor_location().to_tuple(),
            'step':enemy.get_editor_property('LastEnemyFootstepTime'),'speed':round(enemy.get_velocity().length()),
            'state':str(enemy.get_editor_property('EnemyState')),'pending':pending,'chasing':chasing,'chase_audio':state['audio'].get_editor_property('bChaseAudioActive'),'text':text,'opacity':alpha,'hp':p.get_editor_property('Current HP')})
        state['frame']+=1
        if chasing and now-state['chase_start']>.7:
            assert text=='RUN' and alpha==1 and state['audio'].get_editor_property('bChaseAudioActive')
            assert enemy.get_actor_location().x>640,'Enemy has not emerged into living room'
            samples=report['samples']
            steps=[b for a,b in zip(samples,samples[1:]) if b['step']!=a['step']]
            assert all(not s['pending'] and s['speed']>20 for s in steps),'Unexpected stationary footstep'
            assert any(not s['chasing'] for s in steps) and any(s['chasing'] for s in steps),'Missing walk or chase footsteps'
            assert any(s['speed']==0 and s['state'].endswith(': 1>') for s in samples),'Did not observe a stop'
            unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'GameplayAudio',str(out),None)
            for name,bus in buses.items():unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,name,str(out),bus)
            state.update(phase='export',export_start=now,video_end=elapsed)
        if elapsed>30:raise RuntimeError('Enemy did not naturally emerge and chase')
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
