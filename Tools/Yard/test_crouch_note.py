"""PIE validation for the fence and safe. Use -YardGraybox for the second map."""
import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_CrouchNote_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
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
    def one(name):
        a,=[x for x in actors if x.get_class().get_name()==name]
        return a
    cover=one('BP_FenceCover_C')
    safe=one('BP_CodeSafe_C')
    note=next(c for c in safe.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='BirthdayNote')
    assert note.get_attach_parent().get_name()=='DoorHinge'
    assert note.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    host=next(a for a in actors if a.actor_has_tag('HouseInteractions'))
    def triggers():
        return [c for c in host.get_components_by_class(u.BoxComponent) if c.get_name()=='CrouchTrigger']
    def capture(label):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
    def frames(count=6):
        for _ in range(count):yield
    def wait(t):
        end=u.GameplayStatics.get_time_seconds(world)+t
        while u.GameplayStatics.get_time_seconds(world)<end:yield
    def aim(target):
        for _ in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target))
            yield from wait(.23)
    def press(key):
        u.MenuValidationLibrary.set_player_key(pc,key,True)
        yield from frames(2)
        u.MenuValidationLibrary.set_player_key(pc,key,False)
        yield from frames(3)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    p.set_actor_location(u.Vector(2160,1641,199),False,True)
    yield from wait(.65)
    yield from aim(u.Vector(2004,1641,167))
    assert not triggers()
    yield from press('E')
    assert cover.get_editor_property('bOpened')
    yield from wait(1.4)
    assert len(triggers())==1
    capture('armed')
    for _ in range(100):
        p.add_movement_input(u.Vector(-1,0,0),.45,True)
        yield
        if not triggers():break
    assert not triggers()
    p.get_component_by_class(u.CharacterMovementComponent).stop_movement_immediately()
    t=u.GameplayStatics.get_time_seconds(world)
    yield from wait(.35)
    capture('hint')
    yield from wait(max(0,t+2.55-u.GameplayStatics.get_time_seconds(world)))
    capture('late')
    yield from wait(.9)
    capture('expired')
    p.set_actor_location(u.Vector(2180,1641,199),False,True)
    yield from wait(.3)
    p.set_actor_location(u.Vector(2090,1641,199),False,True)
    yield from wait(.35)
    assert not triggers()
    capture('again')
    yield from press('C')
    yield from wait(.25)
    u.log('TRIGGER PASS '+level+' height '+str(p.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_half_height()))
    p.un_crouch()
    yield from wait(.3)
    pos=safe.get_actor_location()+safe.get_actor_forward_vector()*121
    p.set_actor_location(u.Vector(pos.x,pos.y,298),False,True)
    yield from wait(.45)
    yield from aim(note.get_world_location())
    yield from wait(.45)
    capture('note')
    before=note.get_world_location()
    yield from aim(u.MathLibrary.transform_location(safe.get_actor_transform(),u.Vector(25,0,23)))
    yield from press('E')
    keypad=safe.get_editor_property('KeypadWidget')
    assert keypad and keypad.is_in_viewport()
    for digit in safe.get_editor_property('CorrectCode'):
        assert u.MenuValidationLibrary.click_widget_button(keypad,'Digit'+digit)
    assert u.MenuValidationLibrary.click_widget_button(keypad,'SubmitButton')
    yield from wait(1)
    assert safe.get_editor_property('bUnlocked') and (note.get_world_location()-before).length()>10
    capture('unlocked')
    u.log('BIRTHDAY PASS '+level)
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
