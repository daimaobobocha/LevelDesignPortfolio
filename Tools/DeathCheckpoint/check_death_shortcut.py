"""Exercise Zero input, checkpoint respawn and safe-password isolation in PIE."""
import json, tempfile, time, traceback
from pathlib import Path
import unreal

out=Path(tempfile.mkdtemp(prefix='RE01_DeathShortcutCheck_'))
report={'output':str(out),'checks':[]}
state={'start':time.monotonic(),'ready':0}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    report['checks'].append({'name':name,'passed':bool(value)})
    assert value,name

def scenario(world,player):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    cp=next(a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C')
    menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
    safe=next(a for a in actors if a.get_class().get_name()=='BP_CodeSafe_C')
    pc=unreal.GameplayStatics.get_player_controller(world,0)
    state['pc']=pc
    report['map']=unreal.GameplayStatics.get_current_level_name(world)
    def dead():return cp.get_editor_property('bIsDead')
    def widget():return cp.get_editor_property('DeathWidget')
    def press(key):
        unreal.MenuValidationLibrary.set_player_key(pc,key,True)
        yield .15
        unreal.MenuValidationLibrary.set_player_key(pc,key,False)
        yield .3
    check('Start menu pauses gameplay',unreal.GameplayStatics.is_game_paused(world))
    yield from press('Zero')
    check('Zero does not kill in start menu',not dead())
    menu.get_editor_property('MenuWidget').call_method('ResumeGame')
    yield .5
    original=player
    weapons=list(player.get_editor_property('Owned Weapons'))
    for attempt,key in enumerate(('R','Enter')):
        yield from press('Zero')
        check(f'Zero kills player on attempt {attempt+1}',dead() and player.get_editor_property('Current HP')==0)
        death_widget=widget()
        check('Existing death screen pauses game',death_widget.is_in_viewport() and unreal.GameplayStatics.is_game_paused(world))
        check('Death disables movement',player.get_component_by_class(unreal.CharacterMovementComponent).movement_mode==unreal.MovementMode.MOVE_NONE)
        yield from press('Zero')
        check('Repeated Zero keeps one death widget',widget()==death_widget)
        if attempt==0:
            check('Capture death screen',unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(out/'death.png')))
        check('Respawn key handled '+key,unreal.MenuValidationLibrary.dispatch_widget_key(death_widget,key))
        yield .5
        check('Respawn restores full health and unpauses',not dead() and not unreal.GameplayStatics.is_game_paused(world) and player.get_editor_property('Current HP')==player.get_editor_property('Max HP'))
        check('Respawn at starting checkpoint',(player.get_actor_location()-cp.get_actor_location()).length()<6)
        check('Same pawn and inventory retained',player==original and list(player.get_editor_property('Owned Weapons'))==weapons)
    menu.call_method('TogglePause')
    yield from press('Zero')
    check('Zero does not kill in pause menu',not dead() and unreal.GameplayStatics.is_game_paused(world))
    menu.get_editor_property('MenuWidget').call_method('ResumeGame')
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    player.set_actor_location(safe.get_actor_location()+safe.get_actor_forward_vector()*150+unreal.Vector(0,0,-7),False,True)
    yield .4
    camera=unreal.GameplayStatics.get_player_camera_manager(world,0)
    target=unreal.MathLibrary.transform_location(safe.get_actor_transform(),unreal.Vector(25,0,23))
    pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),target))
    yield .4
    yield from press('E')
    keypad=safe.get_editor_property('KeypadWidget')
    report['safe_debug']={'location':safe.get_actor_location().to_tuple(),'rotation':safe.get_actor_rotation().to_tuple(),'player':player.get_actor_location().to_tuple(),'camera':camera.get_camera_location().to_tuple(),'target':target.to_tuple(),'focused':safe.get_editor_property('bFocused')}
    unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(out/'safe_input.png'))
    check('E opens safe keypad',keypad and keypad.is_in_viewport() and unreal.GameplayStatics.is_game_paused(world))
    for _ in range(4):
        yield from press('Zero')
        check('Keypad consumes Zero',unreal.MenuValidationLibrary.dispatch_widget_key(keypad,'Zero'))
    check('0000 entered without death',keypad.get_editor_property('EnteredCode')=='0000' and not dead())
    unreal.MenuValidationLibrary.dispatch_widget_key(keypad,'Delete')
    keys='Zero One Two Three Four Five Six Seven Eight Nine'.split()
    for digit in safe.get_editor_property('CorrectCode'):
        unreal.MenuValidationLibrary.dispatch_widget_key(keypad,keys[int(digit)])
    unreal.MenuValidationLibrary.dispatch_widget_key(keypad,'Enter')
    yield .5
    check('Safe unlocks and gameplay resumes alive',safe.get_editor_property('bUnlocked') and not dead() and not unreal.GameplayStatics.is_game_paused(world))
    report['passed']=True

def finish():
    if 'pc' in state:
        for key in ('Zero','E'):unreal.MenuValidationLibrary.set_player_key(state['pc'],key,False)
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (out/'report.json').write_text(json.dumps(report,indent=2))
    unreal.log('DEATH_SHORTCUT_CHECK '+str(out/'report.json'))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def tick(dt):
    if time.monotonic()<state['ready']:return
    try:
        if time.monotonic()-state['start']>80:raise RuntimeError('Shortcut check timeout')
        if 'run' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not player:return
            state['run']=scenario(world,player)
        state['ready']=time.monotonic()+next(state['run'])
    except StopIteration:finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()

handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
