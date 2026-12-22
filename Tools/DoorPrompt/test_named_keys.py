"""Disposable PIE: named door prompts and actual pickup of both keys.

Use -NamedGraybox for the graybox map. Output stays outside the repository.
"""
import json
import tempfile
import time
import traceback
from pathlib import Path

import unreal

out = Path(tempfile.mkdtemp(prefix='RE01_NamedKeys_'))
gray = 'NamedGraybox' in unreal.SystemLibrary.get_command_line()
report = {'map': 'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild', 'checks': [], 'screenshots': []}
editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state = {'ready': 0, 'start': time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)


def check(name, value):
    report['checks'].append({'name': name, 'passed': bool(value)})
    assert value, name


def press():
    unreal.MenuValidationLibrary.set_player_key(state['pc'], 'E', True)
    yield .12
    unreal.MenuValidationLibrary.set_player_key(state['pc'], 'E', False)
    yield .35


def shot(name):
    path = out / (name + '.png')
    check('Capture ' + name, unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'], str(path)))
    report['screenshots'].append(str(path))


def scenario():
    actors = unreal.GameplayStatics.get_all_actors_of_class(state['world'], unreal.Actor)
    keys = {a.get_editor_property('KeyIndex'): a for a in actors if a.get_class().get_name() == 'BP_Key_C'}
    doors = [a for a in actors if a.get_class().get_name() == 'BP_Door_WithKey_C']
    names = {1: 'Storage Room Key', 2: 'Garage Key'}
    player = state['player']
    camera = unreal.GameplayStatics.get_player_camera_manager(state['world'], 0)

    def look(target):
        state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(), target))

    def move_to(x, y, z=298):
        player.set_actor_location(unreal.Vector(x, y, z), False, True)

    def labels(door, expected):
        faces = door.get_components_by_class(unreal.TextRenderComponent)
        check(door.get_name() + ' both faces ' + expected, len(faces) == 2 and all(str(t.text) == expected for t in faces))

    menu = next(a for a in actors if a.get_class().get_name() == 'BP_MenuInput_C')
    unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'), 'Enter')
    yield .6
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    check('Both key IDs present', keys.keys() == names.keys())
    for index, name in names.items():
        door = next(d for d in doors if d.get_editor_property('DoorIndex') == index)
        required = 'Requires ' + name
        labels(door, required)
        move_to(1850, 770 if index == 1 else -150)
        yield .4
        look(next(c for c in door.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == 'Cube').get_world_location())
        yield .7
        check('Visible when approaching ' + name, any(t.is_visible() for t in door.get_components_by_class(unreal.TextRenderComponent)))
        shot('door_' + str(index))
        yield from press()
        labels(door, required)
        check('Missing ' + name, not door.get_editor_property('Unlocked?'))
        yield 1.7
        labels(door, required)
        key = keys[index]
        mesh = next(c for c in key.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == 'Cube')
        if index == 1:
            move_to(680, 1270, 598)
            target = unreal.MathLibrary.transform_location(mesh.get_world_transform(), unreal.Vector(-9, 4, 0))
        else:
            safe = key.get_editor_property('RequiredSafe')
            front = safe.get_actor_forward_vector()
            pos = safe.get_actor_location() + front * 110
            move_to(pos.x, pos.y)
            yield .4
            look(safe.get_actor_location() + front * 25 + unreal.Vector(0, 0, 23))
            yield .7
            unreal.MenuValidationLibrary.set_player_key(state['pc'], 'F', True)
            yield .15
            unreal.MenuValidationLibrary.set_player_key(state['pc'], 'F', False)
            yield .5
            widget = safe.get_editor_property('KeypadWidget')
            check('Safe keypad', widget and widget.is_in_viewport())
            for k in ['Zero'] * 4 + ['Enter']:
                unreal.MenuValidationLibrary.dispatch_widget_key(widget, k)
            yield .9
            target = mesh.get_world_location()
        yield .4
        for _ in range(3):
            look(target)
            yield .35
        text = key.get_component_by_class(unreal.TextRenderComponent)
        shot('key_' + str(index))
        check('Visible ' + name, text.is_visible() and str(text.text) == name + '\nPress E')
        yield from press()
        check('Picked up ' + name, door.get_editor_property('Unlocked?'))
        labels(door, 'press e to open')
    report['passed'] = True


def finish():
    if 'pc' in state:
        unreal.MenuValidationLibrary.set_player_key(state['pc'], 'E', False)
    unreal.unregister_slate_post_tick_callback(handle)
    (out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    unreal.log('NAMED_KEYS_TEST ' + str(out / 'report.json'))
    editor.editor_request_end_play()
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    try:
        if time.monotonic() - state['start'] > 120:
            raise RuntimeError('Named key test timeout')
        if time.monotonic() < state['ready']:
            return
        if 'run' not in state:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player = unreal.GameplayStatics.get_player_character(world, 0) if world else None
            if not player:
                return
            state.update(world=world, player=player, pc=unreal.GameplayStatics.get_player_controller(world, 0))
            state['run'] = scenario()
        state['ready'] = time.monotonic() + next(state['run'])
    except StopIteration:
        finish()
    except Exception:
        report.update(passed=False, error=traceback.format_exc())
        finish()


handle = unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
