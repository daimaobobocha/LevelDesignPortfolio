"""Record the live PIE viewport. This never saves any gameplay or map changes."""
import unreal, json, time, traceback, tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_DeathCheckpoint_'))
if out.resolve().is_relative_to(root.resolve()):
    raise RuntimeError('Recordings must be saved outside the repository')
unreal.log('Recording output (outside repository): '+str(out))
out.mkdir(parents=True,exist_ok=True)
frames=out/'frames'
frames.mkdir(exist_ok=True)
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'phase':'warmup','phase_frame':0,'frame':0,'began':time.monotonic()}
report={'fps':30,'events':[]}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def transition(phase):
    state.update(phase=phase,phase_frame=0)
    report['events'].append({'phase':phase,'frame':state['frame'],'seconds':state['frame']/30})

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    report['frames']=state['frame']
    (out/'recording.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play()
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        if time.monotonic()-state['began']>240:raise RuntimeError('Recording timed out')
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        if 'checkpoint' not in state:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state['checkpoint']=next(a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C')
            state['menu']=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            state['pc']=unreal.GameplayStatics.get_player_controller(world,0)
            unreal.SystemLibrary.execute_console_command(world,'t.MaxFPS 30')
            unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
        cp=state['checkpoint']
        phase=state['phase']; n=state['phase_frame']
        if phase=='warmup':
            if n>=60:transition('start_menu')
        elif phase=='start_menu':
            if n>=60:
                unreal.MenuValidationLibrary.dispatch_widget_key(state['menu'].get_editor_property('MenuWidget'),'Enter')
                transition('at_checkpoint')
        elif phase=='at_checkpoint':
            if n>=60:transition('walk_to_cylinder')
        elif phase=='walk_to_cylinder':
            if cp.get_editor_property('bIsDead'):
                report['contact_death']=True
                transition('death_screen')
            else:
                player.add_movement_input(player.get_actor_forward_vector(),.23,False)
                if n>240:raise RuntimeError('Walking forward did not reach cylinder')
        elif phase=='death_screen':
            if n>=120:
                unreal.MenuValidationLibrary.dispatch_widget_key(cp.get_editor_property('DeathWidget'),'Enter')
                report['respawn_full_health']=player.get_editor_property('Current HP')==player.get_editor_property('Max HP')
                report['respawn_distance']=(player.get_actor_location()-cp.get_actor_location()).length()
                transition('returned_to_checkpoint')
        elif phase=='returned_to_checkpoint':
            if n>=60:transition('move_after_respawn')
        elif phase=='move_after_respawn':
            player.add_movement_input(player.get_actor_right_vector(),.18 if n<25 else -.18,False)
            if n>=50:transition('finish_view')
        elif phase=='finish_view':
            if n>=60:
                report['passed']=report.get('contact_death') and report.get('respawn_full_health') and report.get('respawn_distance',1000)<5 and not cp.get_editor_property('bIsDead')
                finish();return
        if state['phase']!='warmup':
            path=frames/('frame_%05d.png'%state['frame'])
            if not unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(path)):raise RuntimeError('Viewport capture failed')
            state['frame']+=1
        state['phase_frame']+=1
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()

handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
