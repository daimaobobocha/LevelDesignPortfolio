"""Visual and doorway-clearance check in disposable PIE; does not save runtime changes."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='BoxGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[]}
shots=Path(tempfile.mkdtemp(prefix='RE01_ElectricalBox_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'stage':0,'ready':0,'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(n,d=.5):state.update(stage=n,ready=time.monotonic()+d)
def aim(target):state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),target))
def capture(name):
    p=shots/(name+'.png');check('Capture '+name,unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p)));report['screenshots'].append(str(p))
def move(x,y):state['player'].set_actor_location(unreal.Vector(x,y,298.15),False,True)
def press(down):unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',down)
def finish():
    if 'pc' in state:press(False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/ElectricalBox/check_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>65:raise RuntimeError('Electrical box check timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            boxes=[a for a in actors if a.get_class().get_name()=='BP_ElectricalBox_C'];check('One electrical box exists',len(boxes)==1)
            box=boxes[0];check('Box is beside specified exterior door',(box.get_actor_location()-unreal.Vector(1959.5,-25,350)).length()<.1)
            check('Panel faces the accessible interior',box.get_actor_forward_vector().x<-.99)
            parts={c.get_name():c for c in box.get_components_by_class(unreal.StaticMeshComponent)}
            check('Cabinet enclosure has collision',parts['Enclosure'].get_collision_enabled()==unreal.CollisionEnabled.QUERY_AND_PHYSICS)
            check('Warning symbol exists and is visible',parts['ElectricalHazardSymbol'].is_visible() and parts['ElectricalHazardSymbol'].static_mesh.get_name()=='SM_ElectricalWarning')
            check('Both conduits exist',all(n in parts for n in ['Conduit0','Conduit1']))
            door=next(a for a in actors if a.get_name()=='BP_Door_WithKey_C_2')
            garage=next(a for a in actors if a.get_name()=='BP_Door_WithKey_C_1')
            check('Door numbering preserved',door.get_editor_property('DoorIndex')==0 and garage.get_editor_property('DoorIndex')==2)
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),movement=player.get_component_by_class(unreal.CharacterMovementComponent),door=door)
            state['movement'].disable_movement();move(1680,-80)
            unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages');step(1)
        elif s==1:aim(unreal.Vector(1960,60,350));step(2,2)
        elif s==2:capture('door_and_electrical_box');move(1815,-25);step(3)
        elif s==3:aim(unreal.Vector(1938,-25,348));step(4,1.5)
        elif s==4:
            capture('electrical_box_close');move(1750,-150)
            state['movement'].set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            state.update(route=[(1835,-25),(1835,151),(1835,-25),(1750,-150)],waypoint=0,walk_start=now);step(5,0)
        elif s==5:
            if now-state['walk_start']>15:raise RuntimeError('Door approach blocked at '+str(player.get_actor_location().to_tuple()))
            x,y=state['route'][state['waypoint']];p=player.get_actor_location();delta=unreal.Vector(x-p.x,y-p.y,0)
            if delta.length()<12:
                state['movement'].stop_movement_immediately();state['waypoint']+=1
                if state['waypoint']==len(state['route']):
                    check('Walk to box and door and return without obstruction',True)
                    state['movement'].disable_movement();move(1875,151);step(6)
            else:player.add_movement_input(delta.normal(),.5,False)
        elif s==6:aim(unreal.Vector(1977,151,330));press(True);step(7,.1)
        elif s==7:press(False);step(8,.5)
        elif s==8:
            check('Exterior door remains locked before its own unlock',not state['door'].get_editor_property('DoorOpen') and not state['door'].get_editor_property('Unlocked?'))
            check('Door still shows Key required',any(t.is_visible() and str(t.text)=='Key required' for t in state['door'].get_components_by_class(unreal.TextRenderComponent)))
            # Temporary matching unlock only for the physical doorway clearance test.
            state['door'].call_method('Unlock',args=(0,));press(True);step(9,.1)
        elif s==9:press(False);step(10,1)
        elif s==10:
            check('Door opens after matching test unlock',state['door'].get_editor_property('DoorOpen'))
            player.set_actor_location(unreal.Vector(2070,151,298.15),True,False)
            check('Player capsule can pass through doorway',player.get_actor_location().x>2050)
            player.set_actor_location(unreal.Vector(1875,151,298.15),True,False)
            check('Player capsule can return through doorway',player.get_actor_location().x<1890)
            report['passed']=True;finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
