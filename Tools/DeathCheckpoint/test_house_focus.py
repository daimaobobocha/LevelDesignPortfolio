"""Run with -ExecutePythonScript on either house map, -UseFixedTimeStep -FPS=30."""
import unreal as u
import traceback, tempfile, time
from pathlib import Path

out=Path(tempfile.mkdtemp(prefix='RE01_Outline_'))
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic()
job=None

def check(w,p):
    actors=u.GameplayStatics.get_all_actors_of_class(w,u.Actor)
    pc=u.GameplayStatics.get_player_controller(w,0)
    cam=u.GameplayStatics.get_player_camera_manager(w,0)
    move=p.get_component_by_class(u.CharacterMovementComponent)
    def one(name):return next(a for a in actors if a.get_class().get_name()==name)
    one('BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    host=next(a for a in actors if a.actor_has_tag('HouseInteractions'))
    def barrier():return any(c.get_name()=='FlashlightBarrier' for c in host.get_components_by_class(u.BoxComponent))
    def frames(n):
        for _ in range(n):yield
    def snap(name):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(name+'.png')))
        u.log('GLOW '+name+' '+str(p.get_actor_location()))
    def mesh(a,name):return next(c for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_name()==name)
    def marked(c):return c.get_editor_property('render_custom_depth') and c.get_editor_property('custom_depth_stencil_value')==237
    def aim(target):
        for i in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target))
            yield from frames(4)
    def place(pos,target):
        move.stop_movement_immediately()
        p.set_actor_location(pos,False,True)
        yield from frames(6)
        yield from aim(target)
    def tap(key):
        u.MenuValidationLibrary.set_player_key(pc,key,True)
        yield from frames(3)
        u.MenuValidationLibrary.set_player_key(pc,key,False)
        yield from frames(10)
    def cross():
        move.set_movement_mode(u.MovementMode.MOVE_WALKING)
        for i in range(90):
            p.add_movement_input(u.Vector(-1,0,0),.7,False)
            yield
            if p.get_actor_location().x<265:break
        move.stop_movement_immediately()
    u.SystemLibrary.execute_console_command(w,'DisableAllScreenMessages')
    u.log('GLOW path '+str(out))
    yield from frames(15)
    entrance=u.Vector(360,-130,610)
    assert not barrier()
    assert not any(a.get_name()=='BP_Door_C_1' for a in actors)
    assert not p.get_component_by_class(u.DarkAreaFlashlightComponent).get_editor_property('has_collected_flashlight')
    at=u.Vector(520,-130,598.15)
    # Verify the full landing, including both sides of the former doorway.
    for y in (-210,-130,110,235):
        yield from place(u.Vector(at.x,y,at.z),u.Vector(entrance.x,y,entrance.z))
        if y==-130:snap('opening')
        yield from cross()
        assert p.get_actor_location().x<300 and abs(p.get_actor_location().z-598)<4
    snap('crossed')
    u.log('HALL PASS '+u.GameplayStatics.get_current_level_name(w))
    move.disable_movement()
    # Aim just outside the cover at a distance beyond the former two-metre limit.
    mag=one('StudyMagazine')
    target=mag.get_actor_location()+u.Vector(0,0,.7)
    yield from place(u.Vector(210,1151,598.15),target)
    assert not mag.get_editor_property('bFocused')
    yield from place(u.Vector(275,1151,598.15),target+u.Vector(0,15,0))
    assert 200<(target-cam.get_camera_location()).length()<230
    assert mag.get_editor_property('bFocused') and marked(mesh(mag,'Cover'))
    yield from tap('E')
    assert mag.get_editor_property('bReading')
    yield from tap('Escape')
    yield from aim(target+u.Vector(0,34,0))
    assert not mag.get_editor_property('bFocused')
    flash=one('BP_FlashLight_C')
    light=mesh(flash,'Sphere')
    stand=u.Vector(365,865,298.15) if light.get_world_location().y<1000 else u.Vector(400,1310,298.15)
    yield from place(stand,light.get_world_location())
    yield from frames(12)
    snap('flash')
    assert marked(light) and not marked(mesh(flash,'PickupLightBeam'))
    yield from aim(light.get_world_location()+u.Vector(100,0,0))
    assert not marked(light)
    snap('off')
    yield from aim(light.get_world_location())
    yield from tap('E')
    assert not barrier() and p.get_component_by_class(u.DarkAreaFlashlightComponent).get_editor_property('has_collected_flashlight')
    yield from place(at,entrance)
    yield from cross()
    snap('passed')
    assert p.get_actor_location().x<300
    move.disable_movement()
    box=one('BP_Toolbox_C')
    panel=one('BP_ElectricalBox_C')
    safe=one('BP_CodeSafe_C')
    pcdesk=one('BP_StudyComputer_C')
    key=next(a for a in actors if a.get_name()=='BP_Key_C_2')
    def front(a):
        pt=a.get_actor_location()+a.get_actor_forward_vector()*125
        return u.Vector(pt.x,pt.y,298.15)
    board=key.get_actor_location().x>650
    keypos=u.Vector(680,1280,598.15) if board else u.Vector(370,1190,598.15)
    keytarget=u.MathLibrary.transform_location(mesh(key,'Cube').get_world_transform(),u.Vector(-9,4,0)) if board else mesh(key,'Cube').get_world_location()
    for name,a,part,pos,target in [
        ('toolbox',box,'ToolChestBody',u.Vector(1810,1350,298.15),mesh(box,'ToolChestLid').get_world_location()),
        ('safe',safe,'SafeDoor',front(safe),u.MathLibrary.transform_location(safe.get_actor_transform(),u.Vector(25,0,23))),
        ('panel',panel,'Enclosure',front(panel),panel.get_actor_location()),
        ('magazine',mag,'Cover',u.Vector(397,1151,598.15),mag.get_actor_location()+u.Vector(0,0,.7)),
        ('computer',pcdesk,'Monitor',u.Vector(400,1204,598.15),u.MathLibrary.transform_location(pcdesk.get_actor_transform(),u.Vector(0,20.7,24.5))),
        ('key',key,'Cube',keypos,keytarget)]:
        yield from place(pos,target)
        for _ in range(5):
            if marked(mesh(a,part)):break
            yield from aim(target)
        snap(name)
        assert marked(mesh(a,part)),(name,a.get_actor_location(),target)
        if a==panel:
            yield from tap('E')
            yield from frames(24)
            yield from aim(mesh(panel,'FuseHolder').get_world_location())
            assert marked(mesh(panel,'Enclosure'))
            snap('fuse')
    u.log('GLOW PASS '+u.GameplayStatics.get_current_level_name(w))

def tick(dt):
    global job
    try:
        assert time.monotonic()-start<240
        if job is None:
            w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            p=u.GameplayStatics.get_player_character(w,0) if w else None
            if not p:return
            job=check(w,p)
        next(job)
        return
    except StopIteration:pass
    except Exception:u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    u.SystemLibrary.quit_editor()
handle=u.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
