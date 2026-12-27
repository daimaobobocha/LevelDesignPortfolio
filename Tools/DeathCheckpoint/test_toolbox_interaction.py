"""PIE test for the study-house toolbox. Pass -ToolboxGraybox for the alternate map."""
import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_ToolboxTest_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
level='LVL_LevelBuild_Graybox' if 'ToolboxGraybox' in u.SystemLibrary.get_command_line() else 'LVL_LevelBuild'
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
    def one(name):
        a,=[x for x in actors if x.get_class().get_name()==name]
        return a
    box=one('BP_Toolbox_C')
    parts={c.get_name():c for c in box.get_components_by_class(u.SceneComponent)}
    prompt=parts['InteractionText']
    pivot=parts['LidPivot']
    handle=parts['CarryHandle']
    lid=parts['ToolChestLid']
    def local(x,y,z):
        return u.MathLibrary.transform_location(box.get_actor_transform(),u.Vector(x,y,z))
    def angle():
        # Euler pitch folds back past vertical, so measure rotation about the hinge.
        import math
        v=pivot.get_forward_vector()
        f=box.get_actor_forward_vector()
        return math.degrees(math.atan2(v.z,v.x*f.x+v.y*f.y))
    def wait(t):
        end=time.monotonic()+t
        while time.monotonic()<end:yield
    def capture(label):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
        u.log('TOOLBOX '+level+' '+label+' prompt='+str(prompt.is_visible())+' pitch='+str(angle()))
    def aim(target):
        for i in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target))
            yield from wait(.28)
    def move(x,y):
        p.set_actor_location(u.Vector(x,y,298.15),False,True)
        yield from wait(.28)
    def press():
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.10)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
        yield from wait(.08)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    u.SystemLibrary.execute_console_command(world,'t.MaxFPS 30')
    yield from wait(.45)
    p.get_component_by_class(u.CharacterMovementComponent).disable_movement()
    assert str(prompt.text)=='Press E'
    assert abs(angle())<.01
    assert lid.get_attach_parent()==pivot and handle.get_attach_parent()==pivot
    original=lid.get_world_location()
    yield from move(1950,1350)
    yield from aim(original)
    capture('far')
    assert not prompt.is_visible()
    yield from press()
    assert not box.get_editor_property('bOpened')
    yield from move(1810,1350)
    yield from aim(local(0,0,13))
    capture('body')
    assert prompt.is_visible()
    yield from aim(local(0,0,126))
    capture('away')
    assert not prompt.is_visible()
    yield from press()
    assert not box.get_editor_property('bOpened')
    yield from aim(handle.get_world_location())
    capture('handle')
    assert prompt.is_visible()
    yield from aim(original)
    capture('closed')
    assert prompt.is_visible()
    yield from press()
    capture('opening')
    assert box.get_editor_property('bOpened') and not prompt.is_visible()
    assert 0<angle()<100
    yield from wait(.70)
    capture('open')
    assert abs(angle()-100)<.1 and abs(box.get_editor_property('OpenAngle')-100)<.1
    assert not box.is_actor_tick_enabled()
    assert lid.get_world_location().z>original.z+10 and not prompt.is_visible()
    yield from move(1796,1350)
    yield from aim(local(0,0,22))
    yield from press()
    capture('inside')
    assert not prompt.is_visible() and abs(angle()-100)<.1
    u.log('TOOLBOX PASS '+level+' toolbox range, aim, E, lid movement, repeat input. '+str(out))
def end():
    u.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    u.SystemLibrary.quit_editor()
def tick(dt):
    global task
    try:
        assert time.monotonic()-start<70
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
