"""PIE check for door-owned TextRender prompts."""
import json, time, traceback
from pathlib import Path
import unreal

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
report = root / 'Saved/DoorPrompt/door_text_render_pie_results.json'
editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
result = {'checks': []}
state = {'stage': 0, 'since': time.monotonic()}
auto_run = 'DoorTextAutoTest' in unreal.SystemLibrary.get_command_line()
if auto_run:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name, value):
    result['checks'].append({'name': name, 'passed': bool(value)})
    if not value:
        raise AssertionError(name)

def capture_face(world, side, filename):
    if 'DoorTextRenderTest' not in unreal.SystemLibrary.get_command_line():
        return
    door = state['door']
    pos = unreal.MathLibrary.transform_location(door.get_actor_transform(), unreal.Vector(side*125,-70,155))
    target = unreal.MathLibrary.transform_location(door.get_actor_transform(), unreal.Vector(0,-70,135))
    rotation = unreal.MathLibrary.find_look_at_rotation(pos, target)
    unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(rotation)
    state['capture_task'] = unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, str(report.parent / filename), delay=0.1)

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    if editor.is_in_play_in_editor():
        editor.editor_request_end_play()
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    unreal.log('DOOR_TEXT_TEST ' + json.dumps(result, ensure_ascii=False))
    if auto_run:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player = unreal.GameplayStatics.get_player_character(world, 0) if world else None
        if not world or not player:
            if time.monotonic() - state['since'] > 45:
                raise RuntimeError('PIE did not start')
            return
        if state['stage'] and time.monotonic() - state['since'] < 0.6:
            return
        if state.get('capture_task') and not state['capture_task'].is_task_done():
            if time.monotonic() - state['since'] > 30:
                raise RuntimeError('Screenshot did not complete')
            return

        if state['stage'] == 0:
            menu_class = unreal.load_class(None, '/Game/UI/Menu/BP_MenuInput.BP_MenuInput_C')
            controllers = unreal.GameplayStatics.get_all_actors_of_class(world, menu_class)
            check('Exactly one menu controller exists', len(controllers) == 1)
            menu = controllers[0].get_editor_property('MenuWidget')
            check('Start menu exists before test', menu is not None and menu.is_in_viewport())
            menu.call_method('ResumeGame')
            doors = [a for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
                     if a.get_class().get_name().startswith('BP_Door')]
            check('Existing BP_Door actors remain in the level', len(doors) > 0)
            state['door'] = doors[0]
            state['doors'] = doors
            state['player'] = player
            state['original'] = player.get_actor_location()
            state['components'] = []
            for door in doors:
                comps = door.get_components_by_class(unreal.TextRenderComponent)
                check('Door has front and back DoorPromptText TextRenders: ' + door.get_class().get_name(), len(comps) == 2)
                if door == state['door']:
                    state['components'] = comps
                index = door.get_editor_property('DoorIndex') if door.get_class().get_name() == 'BP_Door_WithKey_C' else None
                expected = {1: 'Requires Storage Room Key', 2: 'Requires Garage Key'}.get(index, 'press e to open')
                check('Door prompt texts are correct: ' + door.get_class().get_name(), all(str(comp.get_editor_property('text')) == expected for comp in comps))
                for comp in comps:
                    local = unreal.MathLibrary.inverse_transform_location(door.get_actor_transform(), comp.get_world_location())
                    check('Text centered over handle and outside door face: '+comp.get_name(), abs(local.y+70)<0.1 and abs(local.z-135)<0.1 and abs(abs(local.x)-7)<0.1)
                    normal = unreal.MathLibrary.inverse_transform_direction(door.get_actor_transform(), comp.get_forward_vector())
                    check('Text faces outward: '+comp.get_name(), normal.x*local.x>6.9)
                    check('Small text: '+comp.get_name(), comp.get_editor_property('world_size') == 8.0)
            state['stage'] = 1
            state['since'] = time.monotonic()
            return

        if state['stage'] == 1:
            door = state['door']
            triggers = [c for c in door.get_components_by_class(unreal.BoxComponent)
                        if 'colide3' in c.get_name().lower()]
            check('Door has its existing open-distance collision box', len(triggers) > 0)
            player.set_actor_location(unreal.MathLibrary.transform_location(door.get_actor_transform(), unreal.Vector(95,-70,100)), False, True)
            state['stage'] = 2
            state['since'] = time.monotonic()
            return

        if state['stage'] == 2:
            comp = state['components'][0]
            state['debug_distance'] = state['door'].get_distance_to(player)
            visibles = [c.is_visible() for c in state['components']]
            result['debug'] = {'distance': state['debug_distance'], 'visible': visibles, 'hidden_in_game': [c.get_editor_property('hidden_in_game') for c in state['components']], 'tick_enabled': state['door'].is_actor_tick_enabled()}
            check('Both door TextRenders become visible near the door', all(visibles))
            capture_face(world, 1, 'DoorFront.png')
            state['stage'] = 5
            state['since'] = time.monotonic()
            return

        if state['stage'] == 5:
            player.set_actor_location(unreal.MathLibrary.transform_location(state['door'].get_actor_transform(), unreal.Vector(-95,-70,100)), False, True)
            state['stage'] = 4
            state['since'] = time.monotonic()
            return

        if state['stage'] == 4:
            check('Prompts remain visible from reverse side', all(c.is_visible() for c in state['components']))
            capture_face(world, -1, 'DoorBack.png')
            state['stage'] = 6
            state['since'] = time.monotonic()
            return

        if state['stage'] == 6:
            player.set_actor_location(unreal.Vector(100000, 100000, 1000), False, True)
            state['stage'] = 3
            state['since'] = time.monotonic()
            return

        if state['stage'] == 3:
            check('Both door TextRenders hide after leaving the door', all(not c.is_visible() for c in state['components']))
            player.set_actor_location(state['original'], False, True)
            result['passed'] = True
            finish()
    except Exception:
        result['passed'] = False
        result['error'] = traceback.format_exc()
        finish()

handle = unreal.register_slate_post_tick_callback(tick)
if not editor.is_in_play_in_editor():
    editor.editor_request_begin_play()
