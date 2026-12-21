"""Disposable PIE visual/interaction checks at the existing key placements."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='KeyGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[],'method':'Isolated PIE at original key positions; player relocation, actual E input'}
shots=Path(tempfile.mkdtemp(prefix='RE01_KeyVisual_'))
state={'stage':0,'ready':0,'start':time.monotonic(),'index':1}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(s,d=.3):state.update(stage=s,ready=time.monotonic()+d)
def mesh(a):return next(c for c in a.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
def aim(a):state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),mesh(a).get_world_location()))
def capture(n):
    p=shots/(n+'.png')
    if unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p)):report['screenshots'].append(str(p))
def finish():
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/KeyVisual/test_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>80:raise RuntimeError('Key test timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage'];i=state['index']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),keys={a.get_editor_property('KeyIndex'):a for a in actors if a.get_class().get_name()=='BP_Key_C'},doors={a.get_name():a for a in actors if a.get_class().get_name()=='BP_Door_WithKey_C'})
            state['garage_index']=state['doors']['BP_Door_WithKey_C_1'].get_editor_property('DoorIndex')
            check('Both existing keys use brass key mesh',len(state['keys'])==2 and all(mesh(k).static_mesh.get_name()=='SM_BrassKey' for k in state['keys'].values()))
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement();step(1)
        elif s==1:
            key=state['keys'][i];state['name']=key.get_name()
            offset=unreal.Vector(0,-100,58) if i==1 else unreal.Vector(110,0,38)
            player.set_actor_location(key.get_actor_location()+offset,False,True);step(2)
        elif s==2:aim(state['keys'][i]);state['retries']=0;step(3,.6)
        elif s==3:
            key=state['keys'][i];visible=key.get_component_by_class(unreal.TextRenderComponent).is_visible()
            if not visible and state['retries']<6:
                aim(key);state['retries']+=1;step(3,.15);return
            check('Key '+str(i)+' aimed prompt visible',visible);capture('key_'+str(i)+'_before')
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);step(4,.08)
        elif s==4:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);step(5,.35)
        elif s==5:
            check('Key '+str(i)+' collected by E',not any(a.get_name()==state['name'] for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)))
            check('Matching doors unlocked for key '+str(i),all(d.get_editor_property('Unlocked?') for d in state['doors'].values() if d.get_editor_property('DoorIndex')==i))
            if i==1:check('Garage remains locked before its own key',not state['doors']['BP_Door_WithKey_C_1'].get_editor_property('Unlocked?'))
            state['door']=state['doors']['BP_Door_WithKey_C_7' if i==1 else 'BP_Door_WithKey_C_1']
            player.set_actor_location(unreal.Vector(1850,770 if i==1 else -150,298.15),False,True);step(6)
        elif s==6:aim(state['door']);step(7)
        elif s==7:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);step(8,.08)
        elif s==8:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);step(9,.5)
        elif s==9:
            check('Corresponding door opens with E for key '+str(i),mesh(state['door']).get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION)
            if i==1:state['index']=state['garage_index'];step(1)
            else:report['passed']=True;finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
