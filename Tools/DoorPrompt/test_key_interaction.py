"""Isolated disposable PIE tests for key input; progression is tested separately."""
import unreal,time,json,traceback
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='KeyGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[]}
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(name,value):
    report['checks'].append({'name':name,'passed':bool(value)});assert value,name
def step(s,delay=.35):state.update(stage=s,ready=time.monotonic()+delay)
def place(distance):state['key'].set_actor_location(state['camera'].get_camera_location()+unreal.Vector(distance,0,-40),False,True)
def press(next_stage):
    unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True)
    state['release_to']=next_stage;state['ready']=time.monotonic()+.08
def uncollected(name):
    check(name,not state['key'].get_editor_property('KeyCollected') and all(not d.get_editor_property('Unlocked?') for d in state['doors']))
def finish():
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/ProgressionTest/interaction_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>90:raise RuntimeError('Interaction test timeout')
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
            state['key']=next(a for a in actors if a.get_name()=='BP_Key_C_1')
            state['garage_index']=state['key'].get_editor_property('KeyIndex')
            state['key_name']=state['key'].get_name();state['text']=state['key'].get_component_by_class(unreal.TextRenderComponent)
            state['doors']=[a for a in actors if a.get_class().get_name()=='BP_Door_WithKey_C']
            state['pc']=unreal.GameplayStatics.get_player_controller(world,0)
            state['camera']=unreal.GameplayStatics.get_player_camera_manager(world,0)
            state['blocker']=next(c for a in actors if a.get_class().get_name()=='BP_Door_C' for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            player.set_actor_location(unreal.Vector(50000,0,200),False,True)
            state['pc'].set_control_rotation(unreal.Rotator(0,0,0));step(1)
        elif s==1:
            place(100);state['pc'].set_control_rotation(unreal.Rotator(0,60,0));step(2)
        elif s==2:
            check('Looking away hides prompt',not state['text'].is_visible());press(3)
        elif s==3:
            uncollected('E while looking away does not collect or unlock');place(200);state['pc'].set_control_rotation(unreal.Rotator(0,0,0));step(4)
        elif s==4:
            check('Out of range hides prompt',not state['text'].is_visible());press(5)
        elif s==5:
            uncollected('E beyond 1.5m does not collect or unlock');place(100)
            state['blocker'].set_world_location(state['camera'].get_camera_location()+unreal.Vector(50,0,0),False,True)
            state['blocker'].set_world_rotation(unreal.Rotator(0,0,0),False,True)
            state['blocker'].set_world_scale3d(unreal.Vector(.1,1,1));step(6)
        elif s==6:
            check('Obstruction hides prompt',not state['text'].is_visible());press(7)
        elif s==7:
            uncollected('E through obstruction does not collect or unlock')
            state['blocker'].set_world_location(unreal.Vector(0,0,-50000),False,True)
            state['key'].set_actor_location(player.get_actor_location()+unreal.Vector(0,0,-40),False,True);step(8)
        elif s==8:
            uncollected('Touching key without E no longer collects');place(100);step(9)
        elif s==9:
            check('Focused key shows press E',state['text'].is_visible() and str(state['text'].text)=='Garage Key\nPress E')
            uncollected('Aiming alone does not collect');press(10)
        elif s==10:
            present=any(a.get_name()==state['key_name'] for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor))
            check('Focused E destroys collected key',not present)
            check('Only matching KeyIndex doors unlock',all(d.get_editor_property('Unlocked?')==(d.get_editor_property('DoorIndex')==state['garage_index']) for d in state['doors']))
            report['passed']=True;finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
