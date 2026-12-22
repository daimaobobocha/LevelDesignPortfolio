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
def step(s):state.update(stage=s,ready=time.monotonic()+0.35)
def place(distance):
    camera=state['camera'].get_camera_location()
    state['key'].set_actor_location(camera+unreal.Vector(distance,0,-40),False,True)
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (root/('Saved/DoorPrompt/key_'+report['map']+'.json')).write_text(json.dumps(report,indent=2))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:
            if time.monotonic()-state['start']>45:raise RuntimeError('PIE timeout')
            return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            menu.get_editor_property('MenuWidget').call_method('ResumeGame')
            keys=[a for a in actors if a.get_class().get_name()=='BP_Key_C']
            check('Existing keys have prompt component',len(keys)>0 and all(len(k.get_components_by_class(unreal.TextRenderComponent))==1 for k in keys))
            state['key']=keys[0];state['text']=keys[0].get_component_by_class(unreal.TextRenderComponent)
            check('Exact requested label',str(state['text'].text)=={1:'Storage Room Key',2:'Garage Key'}[state['key'].get_editor_property('KeyIndex')]+'\nPress E')
            state['controller']=unreal.GameplayStatics.get_player_controller(world,0)
            state['camera']=unreal.GameplayStatics.get_player_camera_manager(world,0)
            state['door']=next(a for a in actors if a.get_class().get_name()=='BP_Door_C')
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            player.set_actor_location(unreal.Vector(50000,0,200),False,True)
            state['controller'].set_control_rotation(unreal.Rotator(0,0,0));step(1)
        elif s==1:
            if state['camera'].get_camera_location().x<49000:
                step(1);return
            place(100);step(2)
        elif s==2:
            cube=state['key'].get_component_by_class(unreal.StaticMeshComponent)
            report['debug']={'tick':state['key'].is_actor_tick_enabled(),'camera':str(state['camera'].get_camera_location()),'rotation':str(state['camera'].get_camera_rotation()),'cube':str(cube.get_world_location()),'collision':str(cube.get_collision_enabled()),'visibility_response':str(cube.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY))}
            check('Aimed at key within 1.5m shows prompt',state['text'].is_visible())
            location=state['text'].get_world_location()
            direction=(state['camera'].get_camera_location()-location).normal()
            check('Prompt faces camera',state['text'].get_forward_vector().dot(direction)>0.99)
            state['controller'].set_control_rotation(unreal.Rotator(0,50,0));step(3)
        elif s==3:
            check('Looking away hides prompt',not state['text'].is_visible())
            state['controller'].set_control_rotation(unreal.Rotator(0,0,0));place(200);step(4)
        elif s==4:
            check('Beyond 1.5m hides prompt',not state['text'].is_visible())
            place(164);step(5)
        elif s==5:
            check('Near surface at 149cm shows prompt',state['text'].is_visible())
            place(166);step(6)
        elif s==6:
            check('Near surface at 151cm hides prompt',not state['text'].is_visible())
            place(100)
            cube=next(c for c in state['door'].get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
            state['blocker']=cube
            cube.set_world_location(state['camera'].get_camera_location()+unreal.Vector(50,0,0),False,True)
            cube.set_world_rotation(unreal.Rotator(0,0,0),False,True)
            cube.set_world_scale3d(unreal.Vector(0.1,1,1));step(7)
        elif s==7:
            check('Occluding door hides prompt',not state['text'].is_visible())
            state['blocker'].set_world_location(unreal.Vector(0,0,-50000),False,True);step(8)
        elif s==8:
            check('Removing obstruction restores prompt',state['text'].is_visible())
            place(-100);step(9)
        elif s==9:
            check('Key behind player stays hidden',not state['text'].is_visible())
            report['passed']=True;finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
