"""Disposable PIE checks of the taped electrical cabinet and existing F interactions."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='BoxGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[]}
shots=Path(tempfile.mkdtemp(prefix='RE01_ElectricalBoxInteractive_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'stage':0,'ready':0,'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(n,d=.35):state.update(stage=n,ready=time.monotonic()+d)
def aim(target=unreal.Vector(1939,-25,350)):state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),target))
def move(x,y):state['player'].set_actor_location(unreal.Vector(x,y,298.15),False,True)
def key(k,down):unreal.MenuValidationLibrary.set_player_key(state['pc'],k,down)
def closed():return not state['box'].get_editor_property('bOpened')
def focused():return state['box'].get_editor_property('bFocused')
def capture(name):
    path=shots/(name+'.png');check('Capture '+name,unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(path)));report['screenshots'].append(str(path))
def finish():
    if 'pc' in state:
        key('F',False);key('E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/ElectricalBox/interaction_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>90:raise RuntimeError('Electrical cabinet test timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            boxes=[a for a in actors if a.get_class().get_name()=='BP_ElectricalBox_C'];check('One shared electrical cabinet',len(boxes)==1)
            box=boxes[0];parts={c.get_name():c for c in box.get_components_by_class(unreal.SceneComponent)}
            state.update(player=player,box=box,parts=parts,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),movement=player.get_component_by_class(unreal.CharacterMovementComponent),door=next(a for a in actors if a.get_name()=='BP_Door_WithKey_C_2'),garage=next(a for a in actors if a.get_name()=='BP_Door_WithKey_C_1'),safe=next(a for a in actors if a.get_class().get_name()=='BP_CodeSafe_C'))
            check('Panel starts closed',closed() and box.get_editor_property('OpenAngle')==0)
            check('Both yellow seals are visible',all(parts['YellowTape'+str(i)].is_visible() for i in range(2)))
            check('Twelve interior breakers exist',sum(n.startswith('Breaker') and not n.startswith(('BreakerToggle','BreakerMark')) for n in parts)==12)
            check('Door cover attached to movable hinge',parts['FrontCover'].get_attach_parent()==parts['PanelHinge'])
            state['movement'].disable_movement();move(1600,-25);step(1)
        elif s==1:aim();step(2)
        elif s==2:check('Beyond two metres hides prompt',not focused());key('F',True);step(3,.1)
        elif s==3:key('F',False);check('Distant F cannot open panel',closed());move(1815,-25);step(4)
        elif s==4:state['pc'].set_control_rotation(unreal.Rotator(pitch=0,yaw=180,roll=0));step(5)
        elif s==5:check('Looking away hides prompt',not focused());key('F',True);step(6,.1)
        elif s==6:key('F',False);check('Looking-away F cannot open panel',closed());move(2070,-25);step(7)
        elif s==7:aim();step(8)
        elif s==8:check('Wall blocks panel interaction',not focused());key('F',True);step(9,.1)
        elif s==9:key('F',False);check('F through wall cannot open panel',closed());move(1815,-25);step(10)
        elif s==10:aim();step(11,1.5)
        elif s==11:
            check('Nearby aim shows press F to open',focused() and state['parts']['InteractionText'].is_visible() and str(state['parts']['InteractionText'].text)=='press F to open')
            capture('yellow_tape_closed');key('E',True);step(12,.1)
        elif s==12:key('E',False);check('E does not open electrical cabinet',closed());key('F',True);step(13,.12)
        elif s==13:
            key('F',False);check('Actual F starts opening',not closed())
            check('Both tapes disappear on opening',all(not state['parts']['YellowTape'+str(i)].is_visible() for i in range(2)))
            angle=state['box'].get_editor_property('OpenAngle');check('Hinge animates rather than instantly snapping',0<angle<105)
            step(14,.7)
        elif s==14:
            check('Hinge reaches 105 degrees',abs(state['box'].get_editor_property('OpenAngle')-105)<.1)
            check('Prompt hides after opening',not focused() and not state['parts']['InteractionText'].is_visible())
            check('Opening does not pause game',not unreal.GameplayStatics.is_game_paused(world))
            check('Opening does not unlock either nearby door',not state['door'].get_editor_property('Unlocked?') and not state['garage'].get_editor_property('Unlocked?'))
            check('Door and garage IDs remain distinct',state['door'].get_editor_property('DoorIndex')==0 and state['garage'].get_editor_property('DoorIndex')==2)
            capture('panel_open_inside');key('F',True);step(15,.1)
        elif s==15:key('F',False);check('Repeated F keeps panel open',not closed());move(1750,410);step(16)
        elif s==16:aim(state['safe'].get_actor_location()+unreal.Vector(-25,0,25));step(17)
        elif s==17:key('F',True);step(18,.1)
        elif s==18:key('F',False);step(19)
        elif s==19:
            widget=state['safe'].get_editor_property('KeypadWidget')
            check('Existing safe still opens its keypad using F',widget is not None and widget.is_in_viewport() and unreal.GameplayStatics.is_game_paused(world))
            unreal.MenuValidationLibrary.dispatch_widget_key(widget,'Escape');step(20)
        elif s==20:
            check('Safe closes and resumes normally',not unreal.GameplayStatics.is_game_paused(world))
            move(1750,-150);state['movement'].set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            state.update(route=[(1835,-25),(1835,151),(1835,-25),(1750,-150)],waypoint=0,walk_start=now);step(21,0)
        elif s==21:
            if now-state['walk_start']>15:raise RuntimeError('Opened panel blocks walk at '+str(player.get_actor_location().to_tuple()))
            x,y=state['route'][state['waypoint']];p=player.get_actor_location();delta=unreal.Vector(x-p.x,y-p.y,0)
            if delta.length()<12:
                state['movement'].stop_movement_immediately();state['waypoint']+=1
                if state['waypoint']==len(state['route']):check('Opened cabinet leaves doorway approach clear',True);report['passed']=True;finish()
            else:player.add_movement_input(delta.normal(),.5,False)
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
