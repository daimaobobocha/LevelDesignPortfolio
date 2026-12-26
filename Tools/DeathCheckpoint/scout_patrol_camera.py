"""Temporary camera scouts; no level saves, all images outside the repository."""
import unreal,tempfile,time
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_PatrolCameraScout_'))
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
cam=api.spawn_actor_from_class(unreal.CameraActor,unreal.Vector(1650,70,430))
name=cam.get_name()
shots=[((1650,70,430),(1100,700,270),100),((1400,40,430),(1100,700,270),105),((1800,750,360),(1100,400,280),110),((800,60,430),(1250,700,280),105)]
state={'frame':0}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def tick(dt):
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    pc=unreal.GameplayStatics.get_player_controller(world,0) if world else None
    if not pc:return
    if 'cam' not in state:
        state['cam']=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.CameraActor) if a.get_name()==name)
        for widget in unreal.WidgetLibrary.get_all_widgets_of_class(world,unreal.UserWidget,True):widget.remove_from_parent()
        pc.set_view_target_with_blend(state['cam'],0)
        unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    index=state['frame']//12
    if index>=len(shots):
        unreal.log('SCOUT_OUTPUT '+str(out));unreal.unregister_slate_post_tick_callback(handle)
        editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor();return
    pos,look,fov=shots[index];cam=state['cam']
    cam.set_actor_location(unreal.Vector(*pos),False,True)
    cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*pos),unreal.Vector(*look)),False)
    cam.get_component_by_class(unreal.CameraComponent).set_field_of_view(fov)
    if state['frame']%12==11:unreal.MenuValidationLibrary.capture_gameplay_frame(pc,str(out/('camera_%d.png'%index)))
    state['frame']+=1
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
