"""Capture both requested door panels in disposable PIE; no assets saved."""
import json, tempfile, time, traceback
from pathlib import Path
import unreal

out = Path(tempfile.mkdtemp(prefix='RE01_DoorMaterialView_'))
editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state = {'start': time.monotonic(), 'ready': 0}
report = {'output': str(out), 'views': []}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def scenario(world, player):
    actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    next(a for a in actors if a.get_class().get_name() == 'BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    report['map'] = unreal.GameplayStatics.get_current_level_name(world)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    camera = unreal.GameplayStatics.get_player_camera_manager(world, 0)
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    unreal.SystemLibrary.execute_console_command(world, 'DisableAllScreenMessages')
    for name, actor_name, pos, target in (
        ('figure1_restored', 'BP_Door_OneSide_C_7', (1100,1046,598.15), (818,1046,630)),
        ('figure2_wall', 'BP_Door1_C_1', (450,-550,298.15), (450,-292,330)),
    ):
        actor = next(a for a in actors if a.get_name() == actor_name)
        panel = next(c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == 'Cube')
        player.set_actor_location(unreal.Vector(*pos), False, True)
        yield .5
        pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(), unreal.Vector(*target)))
        yield 2
        filename = str(out / (name + '.png'))
        captured = unreal.MenuValidationLibrary.capture_gameplay_frame(player, filename)
        report['views'].append({'name': name, 'actor': actor_name, 'material': panel.get_material(0).get_path_name(), 'captured': captured, 'screenshot': filename})
    report['completed'] = True

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (out / 'report.json').write_text(json.dumps(report, indent=2))
    unreal.log('DOOR_MATERIAL_VIEW ' + str(out / 'report.json'))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def tick(dt):
    if time.monotonic() < state['ready']: return
    try:
        if time.monotonic() - state['start'] > 60: raise RuntimeError('Door capture timeout')
        if 'run' not in state:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player = unreal.GameplayStatics.get_player_character(world, 0) if world else None
            if not player: return
            state['run'] = scenario(world, player)
        state['ready'] = time.monotonic() + next(state['run'])
    except StopIteration: finish()
    except Exception:
        report['error'] = traceback.format_exc()
        finish()

handle = unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
