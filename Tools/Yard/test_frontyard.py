import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_Frontyard_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
level='LVL_LevelBuild_Graybox' if 'YardGraybox' in u.SystemLibrary.get_command_line() else 'LVL_LevelBuild'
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
    movement=p.get_component_by_class(u.CharacterMovementComponent)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    def uses(asset):
        return [a for a in actors if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name()==asset]
    assert len(uses('SM_Fence_Cedar'))==23
    gate,=uses('SM_Gate_CedarGarden')
    assert (gate.get_actor_location()-u.Vector(-1320,1120,100)).length()<.1
    assert len(uses('SM_BackyardGround'))==1
    assert len(uses('SM_Fence_Steel'))==26 and len(uses('SM_FrontStep'))==5
    assert len(uses('SM_FrontyardGround'))==1
    front,=uses('SM_Gate_Steel')
    assert (front.get_actor_location()-u.Vector(3420,-700,100)).length()<.1
    radius=p.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_radius()
    for start,end in [((2110,-700),(3350,-700)),((2540,-700),(2540,150))]:
        assert not u.SystemLibrary.capsule_trace_single(world,u.Vector(*start,198),u.Vector(*end,198),radius,92,
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
    p.set_actor_location(u.Vector(2550,150,200),False,True)
    for direction,target,height in [(-1,2220,296),(1,2550,196)]:
        for _ in range(120):
            if (p.get_actor_location().x-target)*direction>=0:break
            p.add_movement_input(u.Vector(direction,0,0),.85,True)
            yield
        for _ in range(10):yield
        loc=p.get_actor_location()
        u.log('YARD PLAY steps '+str(loc))
        assert abs(loc.z-height)<9 and (loc.x-target)*direction>=0,loc
    movement.disable_movement()
    for label,x,y,z,aim in [('gate',2830,-670,197,(3420,-700,192)),('yard',4390,-390,1890,(2860,200,145)),('path',3100,0,260,(2260,60,173))]:
        p.set_actor_location(u.Vector(x,y,z),False,True)
        for _ in range(22):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),u.Vector(*aim)))
            yield
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
    u.log('YARD PLAY PASS '+level)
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





