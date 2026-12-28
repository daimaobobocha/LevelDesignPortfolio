import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_CarTest_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
level='LVL_LevelBuild_Graybox' if 'CarGraybox' in u.SystemLibrary.get_command_line() else 'LVL_LevelBuild'
assert editor.load_level('/Game/'+level)
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic()
task=None
def verify(world,p):
    assert u.GameplayStatics.get_current_level_name(world)==level
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor)
    pc=u.GameplayStatics.get_player_controller(world,0)
    cam=u.GameplayStatics.get_player_camera_manager(world,0)
    next(x for x in actors if x.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    car,=[a for a in actors if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name()=='SM_GarageHatch']
    assert (car.get_actor_location()-u.Vector(1455,-682,100)).length()<.2
    p.get_component_by_class(u.CharacterMovementComponent).disable_movement()
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    for label,x,y,z in [('front',1860,-425,265),('rear',1055,-961,215)]:
        p.set_actor_location(u.Vector(x,y,z),False,True)
        for _ in range(14):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),u.Vector(1455,-682,168)))
            yield
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
    radius=p.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_radius()
    def blocked(x,y,xx,yy):
        return u.SystemLibrary.capsule_trace_single(world,u.Vector(x,y,202),u.Vector(xx,yy,202),radius,94,
            u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True) is not None
    assert blocked(1740,-682,1455,-682)
    for x in (1195,1730):
        assert not blocked(x,-620,x,-775),x
    u.log('GARAGE PLAY PASS '+level+' radius '+str(radius))

def end():
    u.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    u.SystemLibrary.quit_editor()
def tick(dt):
    global task
    try:
        assert time.monotonic()-start<300
        if task is None:
            world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            p=u.GameplayStatics.get_player_character(world,0) if world else None
            if not p:return
            task=verify(world,p)
        next(task)
    except StopIteration:end()
    except Exception:u.log_error(traceback.format_exc());end()
handle=u.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()

