"""Disposable PIE: real E input, denied attempts, unlocks and per-door discovery.

Use -HandleGraybox for the graybox map. Output stays outside the repository.
"""
import json
import tempfile
import time
import traceback
from pathlib import Path

import unreal

out = Path(tempfile.mkdtemp(prefix='RE01_HandleReveal_'))
gray = 'HandleGraybox' in unreal.SystemLibrary.get_command_line()
report = {'map': 'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild', 'checks': [], 'screenshots': []}
editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state = {'ready': 0, 'start': time.monotonic()}
black = '/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial'
classes = {'BP_Door_C', 'BP_Door2_C', 'BP_Door_OneSide_C', 'BP_Door_WithKey_C'}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)


def check(name, value):
    report['checks'].append({'name': name, 'passed': bool(value)})
    assert value, name


def handles(door):
    return [c for c in door.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() in ('Cube1', 'Cube2', 'Cube3')]


def is_black(door):
    return all(c.get_material(0).get_path_name() == black for c in handles(door))


def restored(door):
    return all(c.get_material(0) == door.get_editor_property('OriginalHandleMaterial_' + c.get_name()) for c in handles(door))


def opened(door):
    panel = next(c for c in door.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() == 'Cube')
    return panel.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION


def move(door, side=95):
    player = state['player']
    position = unreal.MathLibrary.transform_location(door.get_actor_transform(), unreal.Vector(side, -70, 100))
    if door.get_class().get_name() != 'BP_Door_OneSide_C':
        position = door.get_component_by_class(unreal.BoxComponent).get_world_location()
    player.set_actor_location(position, False, True)
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()


def aim(door):
    target = handles(door)[0].get_world_location()
    camera = unreal.GameplayStatics.get_player_camera_manager(state['world'], 0).get_camera_location()
    state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera, target))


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
    doors = [a for a in actors if a.get_class().get_name() in classes]
    by_name = {a.get_name(): a for a in doors}
    report['door_count'] = len(doors)
    for door in doors:
        check(door.get_name() + ' starts black', is_black(door) and not door.get_editor_property('bHandleColorsRevealed'))
    menu = next(a for a in actors if a.get_class().get_name() == 'BP_MenuInput_C')
    unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'), 'Enter')
    yield .5
    # No door should reveal from an E press outside interaction range.
    state['player'].set_actor_location(unreal.Vector(-430, 250, 300), False, True)
    yield .4
    yield from press()
    check('Out-of-range E reveals no door', all(is_black(d) for d in doors))

    # Test each ordinary door class through the real enabled input stack.
    for name in ['BP_Door2_C_1', 'BP_Door_C_2']:
        door = by_name[name]
        move(door)
        yield .5
        aim(door)
        yield .4
        check(name + ' approach stays black', is_black(door))
        shot(name + '_before')
        yield from press()
        report.setdefault('ordinary_diagnostics', []).append({
            'door': name, 'opened': opened(door), 'restored': restored(door),
            'revealed': door.get_editor_property('bHandleColorsRevealed'),
            'overlapping': [b.is_overlapping_actor(state['player']) for b in door.get_components_by_class(unreal.BoxComponent)],
            'boxes': [(b.get_name(), b.get_world_location().to_tuple(), b.get_scaled_box_extent().to_tuple()) for b in door.get_components_by_class(unreal.BoxComponent)],
            'player': state['player'].get_actor_location().to_tuple(),
            'materials': [(c.get_name(), c.get_material(0).get_path_name(), str(door.get_editor_property('OriginalHandleMaterial_' + c.get_name()))) for c in handles(door)],
        })
        check(name + ' E reveals and opens', restored(door) and opened(door) and door.get_editor_property('bHandleColorsRevealed'))
        state['player'].set_actor_location(unreal.Vector(-430, 250, 300), False, True)
        yield .6
        check(name + ' color persists after exit', restored(door))

    one = by_name['BP_Door_OneSide_C_1']
    move(one, -95)
    yield .5
    aim(one)
    yield .4
    check('One-sided door approach stays black', is_black(one))
    yield from press()
    check('Blocked-side E reveals without opening', restored(one) and not opened(one))
    check('Blocked-side feedback retained', all(str(t.text) == 'Cannot open from this side' for t in one.get_components_by_class(unreal.TextRenderComponent)))
    shot('one_side_denied_revealed')
    move(one, 95)
    yield .5
    yield from press()
    check('Allowed-side E still opens', opened(one) and restored(one))

    locked = by_name['BP_Door_WithKey_C_7']
    move(locked)
    yield .5
    aim(locked)
    yield .4
    check('Key door approach stays black', is_black(locked))
    shot('key_door_black')
    yield from press()
    check('Locked E reveals without opening', restored(locked) and not opened(locked))
    check('Key-required feedback retained', all(str(t.text) == 'Requires Storage Room Key' for t in locked.get_components_by_class(unreal.TextRenderComponent)))
    shot('key_door_red')
    yield from press()
    check('Repeated E does not replace cached colors with black', restored(locked))
    index = locked.get_editor_property('DoorIndex')
    locked.call_method('Unlock', args=(index + 10000,))
    check('Wrong key stays locked', not locked.get_editor_property('Unlocked?'))
    locked.call_method('Unlock', args=(index,))
    yield .3
    check('Matching unlock keeps actual materials', locked.get_editor_property('Unlocked?') and restored(locked))
    shot('key_door_unlocked')
    yield from press()
    check('Unlocked E opens normally', opened(locked))

    # Unlocking a different door must not count as interacting with it.
    garage = by_name['BP_Door_WithKey_C_1']
    garage.call_method('Unlock', args=(garage.get_editor_property('DoorIndex'),))
    check('Unlock before first interaction still black', is_black(garage) and not garage.get_editor_property('bHandleColorsRevealed'))
    move(garage)
    yield .5
    yield from press()
    check('First E on pre-unlocked door reveals and opens', restored(garage) and opened(garage))
    changed = {'BP_Door2_C_1', 'BP_Door_C_2', one.get_name(), locked.get_name(), garage.get_name()}
    check('All untouched doors remain black', all(is_black(d) for d in doors if d.get_name() not in changed))
    report['passed'] = True


def finish():
    if 'pc' in state:
        unreal.MenuValidationLibrary.set_player_key(state['pc'], 'E', False)
    unreal.unregister_slate_post_tick_callback(handle)
    (out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    unreal.log('HANDLE_REVEAL_TEST ' + str(out / 'report.json'))
    editor.editor_request_end_play()
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    try:
        if time.monotonic() - state['start'] > 120:
            raise RuntimeError('Handle test timeout')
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
