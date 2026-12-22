"""Focused disposable PIE: real garage-key pickup must not unlock other doors."""
import unreal,time,json,traceback
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='KeyGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'method':'Player relocated in disposable PIE; actual E pickup/open input; wrong-ID Unlock calls'}
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(n,d=.4):state.update(stage=n,ready=time.monotonic()+d)
def mesh(a):return next(c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
def aim(a):state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),mesh(a).get_world_location()))
def press(down):unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',down)
def move(x,y,z=298.15):state['player'].set_actor_location(unreal.Vector(x,y,z),False,True)
def finish():
    if 'pc' in state:press(False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/GarageKeyIsolation/test_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>90:raise RuntimeError('Garage key check timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            doors=[a for a in actors if a.get_class().get_name()=='BP_Door_WithKey_C']
            garage=next(a for a in doors if a.get_name()=='BP_Door_WithKey_C_1')
            key=next(a for a in actors if a.get_name()=='BP_Key_C_1')
            others=[a for a in doors if a!=garage]
            entrance=next(a for a in actors if a.get_name()=='BP_Door2_C_1')
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),garage=garage,key=key,others=others,entrance=entrance,entrance_collision=mesh(entrance).get_collision_enabled(),zero_doors=[a for a in others if a.get_editor_property('DoorIndex')==0],door_index=0)
            check('Garage door and existing garage key both use ID 2',garage.get_editor_property('DoorIndex')==key.get_editor_property('KeyIndex')==2)
            check('Only garage door matches garage key',all(d.get_editor_property('DoorIndex')!=2 for d in others))
            check('All key doors start locked',all(not d.get_editor_property('Unlocked?') for d in doors))
            for wrong in [0,1]:
                garage.call_method('Unlock',args=(wrong,));check('Garage rejects key ID '+str(wrong),not garage.get_editor_property('Unlocked?'))
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            move(1850,-150);step(1)
        elif s==1:aim(state['garage']);press(True);step(2,.1)
        elif s==2:press(False);step(3,.5)
        elif s==3:
            check('Garage E before pickup stays closed',not state['garage'].get_editor_property('DoorOpen'))
            check('Garage names its key',any(str(t.text)=='Requires Garage Key' and t.is_visible() for t in state['garage'].get_components_by_class(unreal.TextRenderComponent)))
            move(1830,1350);step(4)
        elif s==4:aim(state['key']);state['retries']=0;step(5)
        elif s==5:
            focused=state['key'].get_component_by_class(unreal.TextRenderComponent).is_visible()
            if not focused and state['retries']<8:aim(state['key']);state['retries']+=1;step(5,.2);return
            check('Existing garage key can be aimed at within pickup range',focused);press(True);step(6,.1)
        elif s==6:press(False);step(7,.5)
        elif s==7:
            check('Garage key collected through actual E input',not any(a.get_name()=='BP_Key_C_1' for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)))
            check('Garage alone unlocks',state['garage'].get_editor_property('Unlocked?') and all(not d.get_editor_property('Unlocked?') for d in state['others']))
            check('Ordinary entrance collision remains unchanged',mesh(state['entrance']).get_collision_enabled()==state['entrance_collision'])
            move(1850,-150);step(8)
        elif s==8:aim(state['garage']);press(True);step(9,.1)
        elif s==9:press(False);step(10,.8)
        elif s==10:
            check('Garage opens with E after its own key',state['garage'].get_editor_property('DoorOpen') and mesh(state['garage']).get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION)
            step(11,0)
        elif s==11:
            door=state['zero_doors'][state['door_index']];state['current']=door
            pos=unreal.MathLibrary.transform_location(door.get_actor_transform(),unreal.Vector(-95,-70,98.15))
            player.set_actor_location(pos,False,True);step(12)
        elif s==12:aim(state['current']);press(True);step(13,.1)
        elif s==13:press(False);step(14,.4)
        elif s==14:
            door=state['current']
            check('Garage key cannot open '+door.get_name(),not door.get_editor_property('Unlocked?') and not door.get_editor_property('DoorOpen'))
            check('Denied door feedback '+door.get_name(),any(str(t.text)=='Key required' and t.is_visible() for t in door.get_components_by_class(unreal.TextRenderComponent)))
            state['door_index']+=1
            if state['door_index']<len(state['zero_doors']):step(11,0)
            else:
                study=next(d for d in state['others'] if d.get_editor_property('DoorIndex')==1)
                study.call_method('Unlock',args=(1,))
                check('Existing key ID 1 still unlocks its own door',study.get_editor_property('Unlocked?'))
                check('ID 0 doors remain locked after both existing key IDs',all(not d.get_editor_property('Unlocked?') for d in state['zero_doors']))
                report['passed']=True;finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
