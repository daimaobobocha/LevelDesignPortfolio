"""Test the landing sighting in PIE. Use -YardGraybox and/or -WatchWalk.
Run with rendering enabled for view-dependent checks.
"""
import unreal as u,time,traceback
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
    panel=one('BP_ElectricalBox_C')
    parts={c.get_name():c for c in panel.get_components_by_class(u.SceneComponent)}
    def state(name):return panel.get_editor_property(name)
    def wait(t):
        end=u.GameplayStatics.get_time_seconds(world)+t
        while u.GameplayStatics.get_time_seconds(world)<end:yield
    def aim(target):
        for i in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target))
            yield from wait(.20)
    def move(x,y,z=298.15):
        p.set_actor_location(u.Vector(x,y,z),False,True)
        yield from wait(.22)
    def press(key):
        u.MenuValidationLibrary.set_player_key(pc,key,True)
        yield from wait(.1)
        u.MenuValidationLibrary.set_player_key(pc,key,False)
        yield from wait(.14)
    for s in ['DisableAllScreenMessages','t.MaxFPS 30']:u.SystemLibrary.execute_console_command(world,s)
    yield from wait(.35)
    p.get_component_by_class(u.CharacterMovementComponent).disable_movement()
    normal=panel.get_actor_forward_vector()
    target=panel.get_actor_location()
    def visit_panel():
        near=target+normal*123
        yield from move(near.x,near.y)
        yield from aim(target)
    def open_panel_for_walk():
        yield from visit_panel()
        yield from press('E')
        yield from wait(.65)
        assert state('bOpened')
    # Exercise the same E interaction that installs the fuse.
    panel.call_method('ReceiveFuse')
    yield from open_panel_for_walk()
    yield from aim(parts['FuseHolder'].get_world_location())
    yield from press('E')
    assert state('bFuseInstalled')
    def walkers():
        return [a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Character) if a.actor_has_tag('PowerWalk')]
    w,=walkers()
    mesh=w.get_component_by_class(u.SkeletalMeshComponent)
    u.log('WALK mesh '+str(mesh.get_skeletal_mesh_asset())+' '+str(mesh.get_materials()))
    def leaf(n):
        a=next(a for a in actors if a.get_name()==n)
        return next(c for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='Cube')
    bedroom=leaf('BP_Door_OneSide_C_0')
    balcony=leaf('BP_Door_C_9')
    def closed(c):return c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
    u.log('WALK doors '+str((closed(bedroom),closed(balcony))))
    assert not closed(bedroom) and closed(balcony)
    assert mesh.get_skeletal_mesh_asset()
    watch='WatchWalk' in u.SystemLibrary.get_command_line()
    now=lambda:u.GameplayStatics.get_time_seconds(world)
    started=now()
    def view(x,y,z):
        p.set_actor_location(u.Vector(x,y,z),False,True)
    view(1110,765,598)
    landing=None
    shots=set()
    while u.SystemLibrary.is_valid(w):
        loc=w.get_actor_location()
        if loc.y<625 and loc.x<650 and 'stairs' not in shots:
            view(784,-130,554)
            shots.add('stairs')
        on_landing=abs(loc.x-530)<.01 and abs(loc.y+120)<.01
        if on_landing and landing is None:
            landing=now()
            u.log('WALK landing '+str(now()-started))
        if landing and not watch:pc.set_control_rotation(u.Rotator(yaw=0))
        else:pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),loc+u.Vector(0,0,16)))
        if landing and loc.x<40 and 'hallcam' not in shots:
            view(-36,25,598)
            shots.add('hallcam')
        def take(name):
            if name not in shots:
                shots.add(name)
                u.log('WALK '+name+' '+str(loc.to_tuple()))
        if loc.x>1450 and loc.y<850:take('bedroom')
        if 900<loc.x<1060:take('rail')
        if on_landing and watch and now()-landing>.4:take('landing')
        if landing and now()-landing>2.25:
            assert watch
            if 650<loc.y<850:take('hall')
            if loc.y>1490:
                take('balcony')
                assert not closed(balcony)
        assert now()-started<32
        yield
    u.log('WALK gone '+str((now()-landing,loc.to_tuple(),closed(bedroom),closed(balcony))))
    assert not walkers()
    if watch:assert loc.y>1560 and 'balcony' in shots
    else:assert 1.95<now()-landing<2.1 and on_landing
    yield from wait(.6)
    assert closed(bedroom) and closed(balcony)
    u.log('WALK PASS '+level+' '+str(watch))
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
