"""Record the saved patrol driven by BP_Enemy_v2. Camera/labels are temporary.

Use -PatrolValidateOnly to validate another map without writing video frames.
All media, intermediate frames and capture reports stay outside the repo.
"""
import unreal,time,json,tempfile,math
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_EnemyPatrolVideo_'))
assert not out.resolve().is_relative_to(root.resolve())
record='PatrolValidateOnly' not in unreal.SystemLibrary.get_command_line()
demo='PatrolDemo' in unreal.SystemLibrary.get_command_line()
fixed_camera='PatrolFixedCamera' in unreal.SystemLibrary.get_command_line()
audio_test=demo or 'FootstepAudioTest' in unreal.SystemLibrary.get_command_line()
frames=out/'frames'
if record:frames.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=api.get_all_level_actors()
enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'))
kitchen=enemy.get_editor_property('bDisappearAtFourthPoint')
points=[enemy.get_editor_property('Moving Point_'+str(i)) for i in range(1,5 if kitchen else 4)]
report={'output':str(out),'kitchen_route':kitchen,'spawn':enemy.get_actor_location().to_tuple(),'frames':[],'arrivals':[],'samples':[],
        'route':[{'label':a.get_actor_label(),'position':a.get_actor_location().to_tuple()} for a in points]}
report.update(demo=demo,camera_mode='fixed' if fixed_camera else 'follow')
guides=[enemy.get_editor_property('SofaDetour'+s) for s in ('A','B')]
detour=all(guides)
report['detour_guides']=[{'label':a.get_actor_label(),'position':a.get_actor_location().to_tuple()} for a in guides] if detour else []
report['detour_arrivals']=[]
if audio_test:
    report.update(footsteps=[],idle_audio_checks=0,audio_scope='enemy_footstep_submix')
    step_bus=unreal.load_asset('/Game/SFX/EnemyFootsteps/SMX_EnemyFootsteps');assert step_bus
    # Continuous test recording must retain silent intervals. Do not save this change.
    step_bus.set_editor_property('auto_disable',False)
cam=api.spawn_actor_from_class(unreal.CameraActor,enemy.get_actor_location()+unreal.Vector(260,280,150))
cam.get_component_by_class(unreal.CameraComponent).set_field_of_view(80)
camera_name=cam.get_name();enemy_name=enemy.get_name()
label_names=[]
if record and not demo:
    for i,p in enumerate(points):
        label=api.spawn_actor_from_class(unreal.TextRenderActor,p.get_actor_location()+unreal.Vector(0,0,32))
        text=label.get_component_by_class(unreal.TextRenderComponent)
        text.set_text(str(i+1));text.set_world_size(32);text.set_text_render_color(unreal.Color(70,255,220,255))
        label_names.append(label.get_name())
state={'start':time.monotonic(),'warmup':0,'frame':0,'index':0,'detour_stage':0,'offset':(220,200,120)}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    report['frame_count']=state['frame']
    (out/'recording.json').write_text(json.dumps(report,indent=2))
    unreal.log('ENEMY_PATROL_VIDEO '+str(out/'recording.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        if time.monotonic()-state['start']>250:raise RuntimeError('Patrol recording timeout')
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        if 'enemy' not in state:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor);by_name={a.get_name():a for a in actors}
            state.update(enemy=by_name[enemy_name],camera=by_name[camera_name],labels=[by_name[n] for n in label_names],pc=unreal.GameplayStatics.get_player_controller(world,0),
                         menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C'))
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            state['pc'].set_view_target_with_blend(state['camera'],0)
            for cmd in ('t.MaxFPS 30','t.OverrideFPS 0' if demo else 't.OverrideFPS 30','DisableAllScreenMessages'):unreal.SystemLibrary.execute_console_command(world,cmd)
            report['map']=unreal.GameplayStatics.get_current_level_name(world)
            if audio_test:
                mesh=state['enemy'].get_component_by_class(unreal.SkeletalMeshComponent)
                report['animation_tick_option']=str(mesh.get_editor_property('visibility_based_anim_tick_option'))
                report['runtime_anim_class']=str(mesh.get_editor_property('anim_class'))
                state['pc'].set_audio_listener_override(state['camera'].get_component_by_class(unreal.CameraComponent),unreal.Vector(),unreal.Rotator())
                before=state['enemy'].get_editor_property('LastEnemyFootstepTime')
                state['enemy'].call_method('PlayEnemyFootstep',args=('foot_l',))
                assert state['enemy'].get_editor_property('LastEnemyFootstepTime')==before,'Footstep played while idle'
                state['last_step']=before
        enemy=state['enemy'];camera=state['camera'];alive=unreal.SystemLibrary.is_valid(enemy)
        p=enemy.get_actor_location() if alive else state['last_position']
        state['last_position']=p
        look=p+unreal.Vector(0,0,40)
        best=None
        for offset in (state['offset'],(220,200,120),(-220,200,120),(220,-200,120),(-220,-200,120),(0,250,120),(250,0,120)):
            candidate=p+unreal.Vector(*offset)
            ignore=([enemy] if alive else [])+[player]+state['labels']
            hit=unreal.SystemLibrary.line_trace_single(world,look,candidate,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
            if not hit:
                desired=candidate;state['offset']=offset;break
            low,high=0.,1.
            for _ in range(7):
                fraction=(low+high)/2
                probe=look+(candidate-look)*fraction
                blocked=unreal.SystemLibrary.line_trace_single(world,look,probe,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
                if blocked:high=fraction
                else:low=fraction
            direction=candidate-look
            distance=direction.length()*low
            safe=look+direction*max(0,low-18/max(direction.length(),1))
            if best is None or distance>best[0]:best=(distance,safe)
        else:
            desired=best[1]
        if fixed_camera:
            desired=unreal.Vector(1650,70,430)
            look=unreal.Vector(1100,700,270)
            camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(100)
        camera.set_actor_location(desired,False,True)
        camera.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(desired,look),False)
        for label in state['labels']:
            label.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(label.get_actor_location(),desired),False)
        if state['warmup']<45:
            state['warmup']+=1;return
        if 'began' not in state:
            state['menu'].get_editor_property('MenuWidget').call_method('ResumeGame')
            for widget in unreal.WidgetLibrary.get_all_widgets_of_class(world,unreal.UserWidget,True):
                if widget.is_in_viewport():widget.remove_from_parent()
            state['began']=unreal.GameplayStatics.get_time_seconds(world)
            if audio_test:
                unreal.AudioMixerLibrary.start_recording_output(world,45,step_bus)
                state['audio_start']=time.monotonic()
        now=unreal.GameplayStatics.get_time_seconds(world)-state['began']
        if audio_test:
            if 'pause_start' in state and not state.get('pause_done'):
                assert enemy.get_editor_property('LastEnemyFootstepTime')==state['pause_step'],'Footstep triggered while paused'
                if time.monotonic()-state['pause_start']<.65:return
                unreal.GameplayStatics.set_game_paused(world,False);state['pause_done']=True
                report['pause_audio_seconds']=[state['pause_start']-state['audio_start'],time.monotonic()-state['audio_start']]
            elif not demo and now>2 and 'pause_start' not in state:
                state['pause_start']=time.monotonic();state['pause_step']=enemy.get_editor_property('LastEnemyFootstepTime')
                unreal.GameplayStatics.set_game_paused(world,True);return
            if alive:
                pending=enemy.get_editor_property('bSpawnWarningPending')
                stamp=enemy.get_editor_property('LastEnemyFootstepTime');velocity=enemy.get_velocity();speed=math.hypot(velocity.x,velocity.y)
                components=[c for c in enemy.get_components_by_class(unreal.AudioComponent) if c.get_editor_property('sound') and c.get_editor_property('sound').get_name().startswith('S_EnemyStep')]
                playing=[c for c in components if c.is_playing()]
                if stamp!=state['last_step']:
                    # Demo captures run at real variable frame times: movement may
                    # have stopped after a notify but before this Python observer.
                    if not demo:
                        assert not pending and speed>20,'Unexpected footstep while stationary'
                        assert playing,'Footstep triggered but no audio component is playing'
                    report['footsteps'].append({'seconds':now,'audio_seconds':time.monotonic()-state['audio_start'],'bone':str(enemy.get_editor_property('LastEnemyFootstepBone')),'speed':speed,'playing':len(playing)})
                    state['last_step']=stamp
                elif speed<1 and unreal.GameplayStatics.get_time_seconds(world)-stamp>.45:
                    assert not playing,'Footstep loop continued while stopped'
                    report['idle_audio_checks']+=1
        index=enemy.get_editor_property('PatrolIndex') if alive else state['index']
        stage=enemy.get_editor_property('SofaDetourStage') if alive else state['detour_stage']
        if detour and stage!=state['detour_stage']:
            assert index==1 and stage==state['detour_stage']+1,'Unexpected detour progression'
            goal=unreal.Vector(*report['detour_guides'][stage-1]['position'])
            distance=math.hypot(p.x-goal.x,p.y-goal.y)
            assert distance<75,'Skipped outer sofa guide'
            report['detour_arrivals'].append({'guide':stage,'seconds':now,'distance_cm':distance,'position':p.to_tuple()})
            state['detour_stage']=stage
        if not alive and 'despawn_seconds' not in report:
            assert kitchen and [a['point'] for a in report['arrivals']]==[1,2,3,4],'Enemy disappeared before completing all four points'
            assert now-report['arrivals'][-1]['seconds']>=.9,'Enemy did not wait at final point'
            report['despawn_seconds']=now;report['despawn_position']=p.to_tuple()
            state['complete_at']=now+1
        if index!=state['index']:
            old=state['index'];target=unreal.Vector(*report['route'][old]['position'])
            distance=math.hypot(p.x-target.x,p.y-target.y)
            report['arrivals'].append({'point':old+1,'seconds':now,'distance_cm':distance})
            assert distance<75,'Patrol advanced without reaching waypoint'
            state['index']=index
            if not kitchen and [a['point'] for a in report['arrivals']]==[1,2,3,1]:state['complete_at']=now+1
        report['samples'].append({'seconds':now,'position':p.to_tuple(),'target_index':index,'detour_stage':stage,'alive':alive})
        if record:
            if not demo:
                for row in report['route']:
                    unreal.SystemLibrary.draw_debug_sphere(world,unreal.Vector(*row['position'])+unreal.Vector(0,0,8),25,12,unreal.LinearColor(0,1,.7,1),0,1.5)
            filename=frames/('frame_%05d.png'%state['frame'])
            assert unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(filename))
            report['frames'].append({'file':filename.name,'seconds':now,'position':p.to_tuple(),'target_index':index,'alive':alive,'camera_position':desired.to_tuple(),'camera_rotation':camera.get_actor_rotation().to_tuple()})
            state['frame']+=1
        if now>65:raise RuntimeError('Saved enemy failed to complete route')
        if 'complete_at' in state and now>=state['complete_at']:
            if detour:assert [a['guide'] for a in report['detour_arrivals']]==[1,2],'Did not visit both outer sofa guides'
            if audio_test:
                assert len(report['footsteps'])>=12 and report['idle_audio_checks']>=3 and (demo or state.get('pause_done')),'Insufficient footstep coverage'
                assert {s['bone'] for s in report['footsteps']}=={'foot_l','foot_r'}
                if 'audio_stop' not in state:
                    unreal.AudioMixerLibrary.stop_recording_output(world,unreal.AudioRecordingExportType.WAV_FILE,'EnemyFootsteps',str(out),step_bus)
                    state['audio_stop']=time.monotonic();return
                if time.monotonic()-state['audio_stop']<1:return
                assert (out/'EnemyFootsteps.wav').exists(),'Audio recording did not export'
                report['audio_file']=str(out/'EnemyFootsteps.wav')
            report.update(passed=True,duration_seconds=now)
            finish()
    except Exception:
        import traceback
        report.update(passed=False,error=traceback.format_exc());finish()

handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
