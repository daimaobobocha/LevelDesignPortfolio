"""PIE: wrong code, safe unlock, real E pickup, then walk to and open the garage."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='SafeGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[],'method':'Focused PIE begins at toolbox/safe. Real E input, UMG password events, normal walk from safe to garage.'}
shots=Path(tempfile.mkdtemp(prefix='RE01_SafeGarageKey_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'stage':0,'ready':0,'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(n,d=.35):state.update(stage=n,ready=time.monotonic()+d)
def mesh(a):return next(c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
def aim(p):state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),p))
def key(k,down):unreal.MenuValidationLibrary.set_player_key(state['pc'],k,down)
def move(x,y):state['player'].set_actor_location(unreal.Vector(x,y,298.15),False,True)
def present(world):return any(a.get_name()=='BP_Key_C_1' for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor))
def code(text):
    widget=state['safe'].get_editor_property('KeypadWidget');state['widget']=widget
    check('Password keypad is open',widget is not None and widget.is_in_viewport())
    names=dict(zip('0123456789','Zero One Two Three Four Five Six Seven Eight Nine'.split()))
    for digit in text:unreal.MenuValidationLibrary.dispatch_widget_key(widget,names[digit])
    unreal.MenuValidationLibrary.dispatch_widget_key(widget,'Enter')
def capture(name):
    p=shots/(name+'.png');check('Capture '+name,unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p)));report['screenshots'].append(str(p))
def finish():
    if 'pc' in state:key('E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/CodeSafe/garage_key_test_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>110:raise RuntimeError('Safe-to-garage test timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            safe=next(a for a in actors if a.get_class().get_name()=='BP_CodeSafe_C')
            pickup=next(a for a in actors if a.get_name()=='BP_Key_C_1')
            toolbox=[a for a in actors if a.get_class().get_name()=='BP_Toolbox_C']
            doors=[a for a in actors if a.get_class().get_name()=='BP_Door_WithKey_C']
            garage=next(a for a in doors if a.get_name()=='BP_Door_WithKey_C_1')
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),movement=player.get_component_by_class(unreal.CharacterMovementComponent),safe=safe,pickup=pickup,garage=garage,others=[d for d in doors if d!=garage])
            check('One toolbox replaces former garage-key location',len(toolbox)==1 and (toolbox[0].get_actor_location()-unreal.Vector(1720,1350,300.1)).length()<.1)
            local=unreal.MathLibrary.inverse_transform_location(safe.get_actor_transform(),mesh(pickup).get_world_location())
            check('Existing key mesh is inside safe',abs(local.x)<1 and abs(local.y)<1 and 4<local.z<6)
            check('Key remains ID 2 and attached to safe',pickup.get_editor_property('KeyIndex')==2 and pickup.get_attach_parent_actor()==safe)
            check('Garage key explicitly requires this safe',pickup.get_editor_property('bRequiresSafeUnlock') and pickup.get_editor_property('RequiredSafe')==safe)
            pickup.call_method('RefreshSafePickupPermission');check('Locked safe denies pickup permission',not pickup.get_editor_property('bSafePickupAllowed'))
            study=next(a for a in actors if a.get_name()=='BP_Key_C_2');study.call_method('RefreshSafePickupPermission')
            check('Other key retains ordinary pickup permission',not study.get_editor_property('bRequiresSafeUnlock') and study.get_editor_property('bSafePickupAllowed'))
            check('Safe and garage initially locked',not safe.get_editor_property('bUnlocked') and not garage.get_editor_property('Unlocked?'))
            state['movement'].disable_movement();move(1830,1350)
            unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages');step(1)
        elif s==1:aim(unreal.Vector(1720,1350,324));step(2,1.7)
        elif s==2:capture('toolbox_at_old_key_spot');move(1740,410);step(3)
        elif s==3:aim(mesh(state['pickup']).get_world_location());step(4)
        elif s==4:
            check('Locked safe hides key pickup prompt',not state['pickup'].get_editor_property('KeyPromptFocused'))
            key('E',True);step(5,.1)
        elif s==5:
            key('E',False);check('E cannot collect through locked safe',present(world) and not state['garage'].get_editor_property('Unlocked?'))
            aim(state['safe'].get_actor_location()+unreal.Vector(-25,0,23));step(6)
        elif s==6:
            # The locked door may already have intercepted E aimed at the key.
            if not state['safe'].get_editor_property('bKeypadOpen'):key('E',True)
            step(7,.1)
        elif s==7:key('E',False);step(8)
        elif s==8:code('000000');step(9)
        elif s==9:
            check('Wrong password leaves safe closed',not state['safe'].get_editor_property('bUnlocked'))
            check('Wrong password leaves key and garage locked',present(world) and not state['garage'].get_editor_property('Unlocked?'))
            unreal.MenuValidationLibrary.dispatch_widget_key(state['widget'],'Escape');step(10)
        elif s==10:key('E',True);step(11,.1)
        elif s==11:key('E',False);check('Cancelled wrong code still cannot collect key',present(world) and not state['pickup'].get_editor_property('KeyCollected'));step(13)
        elif s==13:code(state['safe'].get_editor_property('CorrectCode'));step(14,.7)
        elif s==14:
            check('Session code unlocks safe and resumes game',state['safe'].get_editor_property('bUnlocked') and not unreal.GameplayStatics.is_game_paused(world))
            hinge=next(c for c in state['safe'].get_components_by_class(unreal.SceneComponent) if c.get_name()=='DoorHinge')
            check('Safe door is physically open',abs(hinge.relative_rotation.yaw)>90)
            check('Opening safe alone does not grant garage key',present(world) and not state['garage'].get_editor_property('Unlocked?'))
            move(1780,410)
            aim(mesh(state['pickup']).get_world_location());state['retries']=0;step(15,.5)
        elif s==15:
            focused=state['pickup'].get_editor_property('KeyPromptFocused')
            if not focused and state['retries']<8:aim(mesh(state['pickup']).get_world_location());state['retries']+=1;step(15,.2);return
            capture('key_inside_open_safe')
            report['pickup_distance']=(mesh(state['pickup']).get_world_location()-state['camera'].get_camera_location()).length()
            report['pickup_permission']=state['pickup'].get_editor_property('bSafePickupAllowed')
            check('Opened safe exposes reachable key prompt',focused);key('E',True);step(16,.1)
        elif s==16:key('E',False);step(17,.5)
        elif s==17:
            check('Actual E collects safe key',not present(world))
            check('Only garage unlocks',state['garage'].get_editor_property('Unlocked?') and all(not d.get_editor_property('Unlocked?') for d in state['others']))
            capture('safe_after_key_pickup');state['movement'].set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            state.update(route=[(1750,410),(1750,-150),(1850,-150)],waypoint=0,walk_start=now);step(18,0)
        elif s==18:
            if now-state['walk_start']>20:raise RuntimeError('Walk from safe blocked at '+str(player.get_actor_location().to_tuple()))
            x,y=state['route'][state['waypoint']];p=player.get_actor_location();delta=unreal.Vector(x-p.x,y-p.y,0)
            if delta.length()<12:
                state['movement'].stop_movement_immediately();state['waypoint']+=1
                if state['waypoint']==len(state['route']):check('Walked from safe to garage normally',True);aim(mesh(state['garage']).get_world_location());step(19)
            else:player.add_movement_input(delta.normal(),.7,False)
        elif s==19:key('E',True);step(20,.1)
        elif s==20:key('E',False);step(21,.8)
        elif s==21:
            check('Garage opens with collected safe key',state['garage'].get_editor_property('DoorOpen'))
            state['walk_start']=now;step(22,0)
        elif s==22:
            if now-state['walk_start']>10:raise RuntimeError('Cannot enter garage')
            p=player.get_actor_location();delta=unreal.Vector(1850-p.x,-460-p.y,0)
            if delta.length()<15:
                state['movement'].stop_movement_immediately();check('Player walked into garage',p.y<-430);capture('entered_garage');report['passed']=True;finish()
            else:player.add_movement_input(delta.normal(),.7,False)
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
