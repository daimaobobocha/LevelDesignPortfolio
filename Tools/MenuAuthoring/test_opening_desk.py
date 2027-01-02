"""Offscreen PIE smoke test for the opening desk. Use -YardGraybox and/or -TestDeskQuit."""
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
    import tempfile,os
    out=os.path.join(tempfile.gettempdir(),'RE01Basement')
    os.makedirs(out,exist_ok=True)
    u.log('FILES screenshots '+out)
    def snap(label):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,os.path.join(out,level+'_'+label+'.png'))
        u.log('FILES '+level+' '+label+' '+str(cam.get_camera_location()))
    ctrl=next(x for x in actors if x.get_class().get_name()=='BP_MenuInput_C')
    start_menu=ctrl.get_editor_property('MenuWidget')
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    w,h=pc.get_viewport_size()
    def wait(t):
        until=time.monotonic()+t
        while time.monotonic()<until:yield
    def mouse(x,y):
        pc.set_mouse_location(int(w*x),int(h*y))
    def click(esc=False):
        u.log("FILES focus "+str(start_menu.has_keyboard_focus())+" "+str(pc.get_mouse_position()))
        assert u.MenuValidationLibrary.dispatch_desk_input(pc,esc)
    mouse(.1,.1)
    lamp=next(a.get_component_by_class(u.PointLightComponent) for a in actors if a.actor_has_tag('CellWritingRoom') and a.get_component_by_class(u.PointLightComponent) and a.get_component_by_class(u.PointLightComponent).get_editor_property('attenuation_radius')<70)
    samples=[]
    for _ in range(70):
        samples.append(lamp.get_editor_property('intensity'))
        yield
    u.log('FILES flame range '+str((min(samples),max(samples))))
    assert max(samples)-min(samples)>.15
    yield from wait(9)
    snap('deskWide')
    mouse(.57,.63)
    yield from wait(.8)
    click()
    yield from wait(1.2)
    mouse(.2,.25)
    yield from wait(.4)
    snap('deskPaper')
    assert cam.get_camera_location().x<920
    mouse(.395,.562)
    yield from wait(.15)
    click()
    yield from wait(.2)
    assert u.GameplayStatics.is_game_paused(world)
    for ypos,label in [(.52,'deskStart'),(.605,'deskQuit'),(.85,'deskClear')]:
        mouse(.395,ypos)
        yield from wait(.35)
        snap(label)
    click(True)
    yield from wait(1.2)
    snap('deskBack')
    assert abs(cam.get_camera_location().z+2455.15)<.2
    mouse(.57,.63)
    yield from wait(.2)
    click()
    yield from wait(1.2)
    if '-TestDeskQuit' in u.SystemLibrary.get_command_line():
        mouse(.395,.605)
        yield from wait(.35)
        click()
        u.log('FILES quit clicked')
        yield from wait(1.5)
        assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
        u.log('FILES quit verified')
        return
    mouse(.395,.52)
    yield from wait(.25)
    click()
    for _ in range(15):yield
    snap('entered')
    assert not u.GameplayStatics.is_game_paused(world)
    assert cam.get_camera_location().z>-1000
    ctrl.call_method('TogglePause')
    for _ in range(5):yield
    pause=ctrl.get_editor_property('MenuWidget')
    assert u.GameplayStatics.is_game_paused(world) and not pause.get_editor_property('bStartMenu')
    snap('pauseCheck')
    assert u.MenuValidationLibrary.dispatch_widget_key(pause,'Escape',False)
    for _ in range(5):yield
    assert not u.GameplayStatics.is_game_paused(world) and cam.get_camera_location().z>-1000
    u.log('FILES '+level+' opening-play-pause-resume OK')
def end():
    u.unregister_slate_post_tick_callback(handle)
    if editor.is_in_play_in_editor():editor.editor_request_end_play()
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
