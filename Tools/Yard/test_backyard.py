import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_Backyard_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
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
    assert len(uses('SM_Fence_Cedar'))==22
    broken,=uses('SM_Fence_Cedar_Broken')
    assert (broken.get_actor_location()-u.Vector(-100,1500,100)).length()<.1
    pile,=uses('SM_BlackBinBags')
    center,extent=pile.get_actor_bounds(False)
    assert center.x+extent.x < -190 and center.y-extent.y > 1508
    assert str(pile.static_mesh_component.get_collision_profile_name())=='NoCollision'
    gate,=uses('SM_Gate_CedarGarden')
    assert (gate.get_actor_location()-u.Vector(-1320,1120,100)).length()<.1
    assert len(uses('SM_BackyardGround'))==1
    capsule=p.get_component_by_class(u.CapsuleComponent)
    radius=capsule.get_scaled_capsule_radius()
    for x in (-167,-14):
        hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,1560,210),u.Vector(x,1440,210),
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
        assert hit and broken in hit.to_tuple(),x
    def walk(x,y):
        for _ in range(750):
            pos=p.get_actor_location()
            assert capsule.get_scaled_capsule_half_height()>90 and 190<pos.z<211,pos
            delta=u.Vector(x-pos.x,y-pos.y,0)
            if delta.length()<5:break
            p.add_movement_input(delta/delta.length(),.8,True)
            yield
        else:raise AssertionError(('blocked by cedar',x,y,p.get_actor_location()))
        movement.stop_movement_immediately()
    p.set_actor_location(u.Vector(270,1600,199),False,True)
    for _ in range(16):yield
    route=[(270,1600),(-83,1600),(-83,1440),(-83,1150),(-428,1150)]
    for path in (route,route[::-1]):
        for target in path:yield from walk(*target)
        u.log('WIN cedar standing passage '+level+' '+str(p.get_actor_location()))
    movement.disable_movement()
    for start,end in [((-1180,1120),(-430,1120)),((-430,1120),(-430,250)),((-430,250),(-365,250))]:
        assert not u.SystemLibrary.capsule_trace_single(world,u.Vector(*start,198),u.Vector(*end,198),radius,92,
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
    for label,x,y,z,aim in [('gate',-820,1090,197,(-1320,1120,192)),('yard',-2200,520,1650,(-760,150,145)),('layout',-1590,150,1870,(-760,150,100))]:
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




