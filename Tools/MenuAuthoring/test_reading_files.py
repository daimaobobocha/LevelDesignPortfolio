"""PIE test for the pause archive, magazine, mail and typewriter retry.
Run via -ExecutePythonScript with MapBlueprintAuthoring enabled, then repeat with -YardGraybox.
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
    import tempfile,os
    out=tempfile.mkdtemp(prefix='RE01Files_')
    u.log('FILES screenshots '+out)
    def snap(label):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,os.path.join(out,level+'_'+label+'.png'))
        u.log('FILES '+level+' '+label+' '+str(cam.get_camera_location()))
    start_menu=next(x for x in actors if x.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget')
    for _ in range(6):yield
    assert str(start_menu.get_editor_property('PrimaryButton_Label').get_text())=='Start Game'
    snap('start')
    start_menu.call_method('ResumeGame')
    start_menu=None
    def one(name):
        a,=[x for x in actors if x.get_class().get_name()==name]
        return a
    def now():return u.GameplayStatics.get_time_seconds(world)
    def wait(t):
        end=now()+t
        while now()<end:
            assert not u.GameplayStatics.is_game_paused(world),'Unexpected pause while moving'
            yield
    def aim(v):
        pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),v))
        yield from wait(.25)
    def move(x,y,z=598):
        p.set_actor_location(u.Vector(x,y,z),False,True)
        yield from wait(.28)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    # Keep first-frame travel bounded when the editor is compiling shaders.
    u.SystemLibrary.execute_console_command(world,'t.MaxFPS 60')
    yield from wait(.45)
    menu=one('BP_MenuInput_C')
    def frames(n=5):
        for _ in range(n):yield
    def click(widget,name):
        assert u.MenuValidationLibrary.click_widget_button(widget,name),name
        yield from frames()
    def tap(k):
        u.MenuValidationLibrary.set_player_key(pc,k,True)
        yield from frames(3)
        u.MenuValidationLibrary.set_player_key(pc,k,False)
        yield from frames()
    def review(full):
        menu.call_method('OpenPauseMenu')
        yield from frames()
        w=menu.get_editor_property('MenuWidget')
        assert u.GameplayStatics.is_game_paused(world)
        assert str(w.get_editor_property('MenuTitle').get_text())=='Paused'
        assert str(w.get_editor_property('PrimaryButton_Label').get_text())=='Resume'
        snap('pause')
        yield from click(w,'FilesButton')
        f,=[x for x in u.WidgetLibrary.get_all_widgets_of_class(world,u.ReadingFiles,False) if x.is_visible()]
        snap('index' if full else 'empty')
        if not full:
            assert not u.MenuValidationLibrary.click_widget_button(f,'ChessFile')
            assert not u.MenuValidationLibrary.click_widget_button(f,'MailFile')
        else:
            yield from click(f,'ChessFile')
            snap('rules')
            yield from click(f,'NextPage')
            snap('example')
            yield from click(f,'PrevPage')
            yield from click(f,'FilesBack')
            yield from click(f,'MailFile')
            snap('mail')
            yield from click(f,'FilesBack')
        yield from click(f,'FilesBack')
        assert not f.is_visible() and u.GameplayStatics.is_game_paused(world)
        yield from click(w,'PrimaryButton')
        assert not u.GameplayStatics.is_game_paused(world)
    yield from review(False)
    one('BP_ElectricalBox_C').call_method('RestoreUpstairsPower')
    p.get_component_by_class(u.CharacterMovementComponent).disable_movement()
    mag=one('StudyMagazine')
    yield from move(405,1151,598.15)
    yield from aim(mag.get_actor_location()+u.Vector(0,0,.7))
    yield from wait(.45)
    assert mag.get_editor_property('bFocused')
    yield from tap('E')
    assert mag.get_editor_property('bReading')
    yield from tap('Escape')
    computer=one('BP_StudyComputer_C')
    yield from move(400,1204,598.15)
    yield from aim(u.MathLibrary.transform_location(computer.get_actor_transform(),u.Vector(0,20.7,24.5)))
    yield from wait(.6)
    yield from tap('E')
    yield from frames(36)
    screen,=[w for w in u.WidgetLibrary.get_all_widgets_of_class(world,u.UserWidget,True) if w.get_class().get_name()=='WBP_StudyLogin_C']
    for name in ['E','One','F','One','Enter']:
        assert u.MenuValidationLibrary.dispatch_widget_key(screen,name,False)
    yield from frames()
    assert screen.get_editor_property('bAuthenticated')
    yield from click(screen,'MailButton')
    yield from click(screen,'BirthdayButton')
    u.log('FILES date '+str(screen.get_editor_property('BirthdayDate').text))
    yield from click(screen,'ExitButton')
    yield from wait(.6)
    yield from review(True)
    cp=one('BP_CheckpointStart_C')
    machine,=[a for a in actors if a.actor_has_tag('SaveTypewriter')]
    yield from move(1820,1213,298)
    yield from aim(machine.get_actor_location()+u.Vector(0,0,16))
    yield from tap('E')
    assert (cp.get_actor_location()-u.Vector(1846,1213,298)).length()<2,cp.get_actor_location()
    yield from move(1000,650,298)
    yield from tap('Zero')
    assert cp.get_editor_property('bIsDead')
    snap('death')
    assert u.MenuValidationLibrary.dispatch_widget_key(cp.get_editor_property('DeathWidget'),'R')
    pc=p=world=actors=menu=cam=cp=screen=computer=machine=mag=None
    yield from frames(36)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor)
    pc=u.GameplayStatics.get_player_controller(world,0)
    p=u.GameplayStatics.get_player_character(world,0)
    cam=u.GameplayStatics.get_player_camera_manager(world,0)
    menu=one('BP_MenuInput_C')
    assert not u.GameplayStatics.is_game_paused(world)
    assert (p.get_actor_location()-u.Vector(1846,1213,298)).length()<10
    yield from review(True)
    u.log('FILES PASS '+level)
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
