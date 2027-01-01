"""PIE validation for the balcony ambush. Use -YardGraybox or -OpenFirst to vary the scenario."""
import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_Balcony_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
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
    door=next(a for a in actors if a.get_name()=='BP_Door_C_9')
    leaf=next(m for m in door.get_components_by_class(u.StaticMeshComponent) if m.get_name()=='Cube')
    def enemies():
        return [a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Pawn) if a.actor_has_tag('BalconyAmbush')]
    def now():return u.GameplayStatics.get_time_seconds(world)
    def wait(t):
        end=now()+t
        while now()<end:yield
    def aim(v):
        pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),v))
        yield from wait(.25)
    def press():
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.08)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
        yield from wait(.6)
    def capture(label):
        u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
    def move(x,y,z=598):
        p.set_actor_location(u.Vector(x,y,z),False,True)
        yield from wait(.28)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    # Keep first-frame travel bounded when the editor is compiling shaders.
    u.SystemLibrary.execute_console_command(world,'t.OverrideFPS 30')
    yield from wait(.45)
    u.log('AMB door '+str(door.get_actor_location())+' '+str(leaf.get_world_location()))
    yield from move(-56,200)
    assert not enemies(),'Ambush before flashlight pickup'
    yield from move(-56,1380)
    assert not enemies()
    if 'OpenFirst' in u.SystemLibrary.get_command_line():
        yield from press()
        assert leaf.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    else:
        assert leaf.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
    flash=one('BP_FlashLight_C')
    body=next(c for c in flash.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='Sphere')
    u.log('AMB flash '+str(body.get_world_location()))
    yield from move(365,865,298) if body.get_world_location().y<1000 else move(400,1310,298)
    yield from wait(.5)
    for _ in range(2):yield from aim(body.get_world_location())
    u.log('AMB prompt '+str(flash.get_component_by_class(u.TextRenderComponent).is_visible()))
    yield from press()
    yield from wait(.45)
    assert p.get_component_by_class(u.DarkAreaFlashlightComponent).get_editor_property('has_collected_flashlight')
    # With the flashlight equipped the old trigger must still stay safe.
    yield from move(-56,1360)
    assert not enemies(),'Enemy appeared at point-blank range'
    yield from move(-56,-85)
    yield from aim(u.Vector(-56,1500,660))
    assert not enemies()
    cp=one('BP_CheckpointStart_C')
    def alive():return not cp.get_editor_property('bIsDead')
    def sprint(down):
        for key in ('LeftShift','W'):u.MenuValidationLibrary.set_player_key(pc,key,down)
    sprint(True)
    start=now()
    while not enemies():
        assert now()-start<2,p.get_actor_location()
        yield
    e,=enemies()
    t=now()
    separation=e.get_actor_location().y-p.get_actor_location().y
    assert separation>1300,separation
    assert p.get_velocity().y>400,p.get_velocity()
    u.log('AMB start '+str((p.get_actor_location(),e.get_actor_location(),e.get_controller(),e.get_editor_property('hidden'))))
    assert e.get_controller() and not e.get_editor_property('hidden')
    assert abs(e.get_actor_location().x+56)<30 and 1500<e.get_actor_location().y<1660
    assert not e.get_editor_property('bSpawnWarningPending')
    # Keep sprinting toward danger for a full second before reacting.
    yield from wait(.6)
    warning=one('BP_ThreatWarningManager_C').get_editor_property('ThreatWidget')
    assert str(warning.get_editor_property('ThreatLabel').get_text())=='RUN'
    capture('doorway')
    yield from wait(.5)
    assert alive()
    u.log('AMB reaction %.2fs, initial distance %.2fm'%(now()-t,separation/100))
    # Turn over a quarter second instead of instantly reversing input.
    turn=now()
    while now()-turn<.25:
        pc.set_control_rotation(u.Rotator(yaw=90-180*(now()-turn)/.25))
        yield
    pc.set_control_rotation(u.Rotator(yaw=-90))
    while p.get_actor_location().y>0:
        assert alive() and now()-t<5,('Could not retreat',p.get_actor_location())
        assert str(e.get_editor_property('EnemyState')).endswith(': 2>'),'Expected chase from spawn'
        yield
    sprint(False)
    assert alive() and e.get_actor_location().y<1270,('Enemy stuck',e.get_actor_location())
    capture('corridor')
    u.log('AMB crossed '+str(e.get_actor_location()))
    e.destroy_actor()
    yield from wait(.3)
    yield from move(-56,200)
    yield from wait(.4)
    assert not enemies(),'Ambush repeated on return'
    u.log('AMB PASS '+level)

def end():
    u.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    # Allow the queued PIE shutdown to finish before tearing down the editor.
    def shutdown(dt):
        if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():return
        u.unregister_slate_post_tick_callback(close_handle)
        u.EditorPythonScripting.set_keep_python_script_alive(False)
        u.SystemLibrary.quit_editor()
    close_handle=u.register_slate_post_tick_callback(shutdown)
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
