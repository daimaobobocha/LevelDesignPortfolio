"""PIE safe checks: actual player E, compiled UMG keys and button delegates."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
gray='SafeGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[]}
shots=Path(tempfile.mkdtemp(prefix='RE01_CodeSafe_'))
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(s,d=.3):state.update(stage=s,ready=time.monotonic()+d,frames=6)
def capture(n):
    p=shots/(n+'.png')
    if unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p)):report['screenshots'].append(str(p))
def press_e(s):unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state.update(release_to=s,ready=time.monotonic()+.08)
def key(k):check('Widget handled '+k,unreal.MenuValidationLibrary.dispatch_widget_key(state['widget'],k))
def button(k):check('Button binding '+k,unreal.MenuValidationLibrary.click_widget_button(state['widget'],k))
def code():return state['widget'].get_editor_property('EnteredCode')
def aim():state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),unreal.MathLibrary.transform_location(state['safe'].get_actor_transform(),unreal.Vector(25,0,23))))
def finish():
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False)
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'W',False)
    unreal.unregister_slate_post_tick_callback(handle)
    (shots/('test_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>90:raise RuntimeError('Safe test timeout')
        if state.get('frames',0)>0:
            state['frames']-=1
            return
        if now<state['ready']:return
        if 'release_to' in state:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);step(state.pop('release_to'));return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            safes=[a for a in actors if a.get_class().get_name()=='BP_CodeSafe_C'];check('Exactly one living-room safe',len(safes)==1)
            safe=safes[0]
            state.update(player=player,safe=safe,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),hinge=next(c for c in safe.get_components_by_class(unreal.SceneComponent) if c.get_name()=='DoorHinge'))
            state['pin']=safe.get_editor_property('CorrectCode')
            check('Safe starts locked with random code',not safe.get_editor_property('bUnlocked') and len(state['pin'])==6 and state['pin'].isdigit() and state['pin'].endswith('02'))
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            player.set_actor_location(unreal.Vector(1550,410,298.15),False,True);step(1)
        elif s==1:aim();step(2)
        elif s==2:press_e(3)
        elif s==3:
            check('E beyond 2m does not open keypad',not state['safe'].get_editor_property('bKeypadOpen'))
            near=state['safe'].get_actor_location()+state['safe'].get_actor_forward_vector()*145
            player.set_actor_location(unreal.Vector(near.x,near.y,298.15),False,True);step(4)
        elif s==4:
            state['pc'].set_control_rotation(state['safe'].get_actor_rotation());step(5)
        elif s==5:press_e(6)
        elif s==6:
            check('Looking away does not open keypad',not state['safe'].get_editor_property('bKeypadOpen'));aim();step(7)
        elif s==7:
            check('Aimed within 2m shows press E',state['safe'].get_editor_property('bFocused'));capture('safe_locked');press_e(8)
        elif s==8:
            state['widget']=state['safe'].get_editor_property('KeypadWidget')
            check('E opens keypad',state['widget'].is_in_viewport())
            check('Game paused and cursor shown',unreal.GameplayStatics.is_game_paused(world) and state['pc'].show_mouse_cursor)
            check('English prompt',str(state['widget'].get_editor_property('StatusText').get_text())=='Enter the 6-digit code')
            check('Initial input empty',code()=='');capture('keypad_empty')
            key('Zero');key('Zero');key('Zero');key('Zero');key('Zero');key('Zero');key('Five');check('Input capped at six digits',code()=='000000')
            key('Enter');step(9)
        elif s==9:
            check('Wrong code keeps box locked and clears input',not state['safe'].get_editor_property('bUnlocked') and code()=='')
            check('Wrong-code message shown','Incorrect code. Try again.' == str(state['widget'].get_editor_property('StatusText').get_text()));capture('wrong_code')
            key('Zero');key('NumPadZero');check('Leading zeros preserved',code()=='00')
            key('BackSpace');check('Backspace removes one digit',code()=='0')
            button('Digit7');check('Mouse digit binding appends digit',code()=='07')
            button('ClearButton');check('Clear button resets input',code()=='')
            key('Escape');step(10)
        elif s==10:
            check('Escape closes keypad and restores game',not state['widget'].is_in_viewport() and not unreal.GameplayStatics.is_game_paused(world) and not state['pc'].show_mouse_cursor)
            check('Cancel leaves box locked',not state['safe'].get_editor_property('bUnlocked'));press_e(11)
        elif s==11:
            state['widget']=state['safe'].get_editor_property('KeypadWidget');check('Can reopen after cancel',state['widget'].is_in_viewport() and code()=='')
            button('Digit0');button('Digit0');button('BackButton');check('Back button works',code()=='0')
            button('ClearButton')
            for digit in state['pin']:button('Digit'+digit)
            check('Correct six-digit entry',code()==state['pin']);capture('code_entered')
            button('SubmitButton');step(12)
        elif s==12:
            check('Session code unlocks safe',state['safe'].get_editor_property('bUnlocked'))
            check('Safe door swings open',abs(state['hinge'].get_editor_property('relative_rotation').yaw)>90)
            check('Success closes UI and resumes',not state['widget'].is_in_viewport() and not unreal.GameplayStatics.is_game_paused(world) and not state['pc'].show_mouse_cursor)
            capture('safe_open');press_e(13)
        elif s==13:
            check('Unlocked safe stays open without reopening keypad',state['safe'].get_editor_property('bUnlocked') and not state['safe'].get_editor_property('bKeypadOpen'))
            player.get_component_by_class(unreal.CharacterMovementComponent).set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            state['walk_start']=player.get_actor_location()
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'W',True);step(14,.4)
        elif s==14:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'W',False)
            check('W movement works after closing keypad',unreal.MathLibrary.vector_distance(player.get_actor_location(),state['walk_start'])>5)
            report['passed']=True;finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
