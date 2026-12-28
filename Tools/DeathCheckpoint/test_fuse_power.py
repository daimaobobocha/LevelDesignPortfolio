"""PIE with real E / F input. Pass -FuseGraybox for graybox and -PanelFirst to reverse order. Add -Magazine for the reading interaction."""
import unreal as u,time,traceback
from pathlib import Path
import tempfile
out=Path(tempfile.mkdtemp(prefix="RE01_FuseTest_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
level='LVL_LevelBuild_Graybox' if 'FuseGraybox' in u.SystemLibrary.get_command_line() else 'LVL_LevelBuild'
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
    panel=one('BP_ElectricalBox_C')
    computer=one('BP_StudyComputer_C')
    safe=one('BP_CodeSafe_C')
    code=safe.get_editor_property('CorrectCode')
    assert len(code)==4 and code.isdigit() and code!='0000',code
    monitor=computer.get_component_by_class(u.WidgetComponent)
    fill=[a for a in actors if a.actor_has_tag('UpstairsPowerFill')]
    first='PanelFirst' in u.SystemLibrary.get_command_line()
    prefix=level+('_panel_' if first else '_box_')
    parts={c.get_name():c for c in panel.get_components_by_class(u.SceneComponent)}
    prompt=parts['FusePrompt']
    def state(name):return panel.get_editor_property(name)
    def notices():
        return [str(w.get_editor_property('Message').text) for w in u.WidgetLibrary.get_all_widgets_of_class(world,u.UserWidget,True) if w.get_class().get_name()=='WBP_FuseNotice_C']
    def wait(t):
        end=u.GameplayStatics.get_time_seconds(world)+t
        while u.GameplayStatics.get_time_seconds(world)<end:yield
    def capture(label):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(prefix+label+'.png')))
        u.log('FUSE '+label+' '+str((state('bOpened'),state('bHasFuse'),state('bFuseInstalled'),prompt.is_visible(),str(prompt.text),notices())))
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
    lamps=[c for a in actors if a.get_class().get_name() in ('BP_Light_C','BP_Light1_C','BP_Light2_C','BP_Lamp_C') for c in a.get_components_by_class(u.LightComponent)]
    upstairs=[c for c in lamps if c.get_world_location().z>=500]
    below=[c for c in lamps if c not in upstairs]
    boxes=[a.get_component_by_class(u.BoxComponent) for a in actors if a.get_class().get_name()=='BP_DarkArea_C']
    dark=[c for c in boxes if c.get_world_location().z>=500]
    other=[c for c in boxes if c not in dark]
    def floor1():return [c.is_visible() for c in below],[c.get_collision_enabled() for c in other]
    original=floor1()
    assert len(upstairs)>0 and not any(c.is_visible() for c in upstairs)
    assert not state('bHasFuse') and not state('bFuseInstalled') and not parts['FuseCartridge'].is_visible()
    assert not parts['ServiceLight'].is_visible()
    assert not monitor.is_visible()
    assert fill and all(a.get_editor_property('hidden') for a in fill)
    normal=panel.get_actor_forward_vector()
    target=panel.get_actor_location()
    def visit_panel():
        near=target+normal*123
        yield from move(near.x,near.y)
        yield from aim(target)
    def open_panel():
        yield from visit_panel()
        capture('closed')
        assert parts['InteractionText'].is_visible()
        yield from press('E')
        assert not state('bOpened') and not state('bFuseInstalled')
        yield from press('F')
        assert state('bOpened')
        yield from wait(.6)
        capture('required')
        assert parts['ServiceLight'].is_visible()
        assert prompt.is_visible() and 'Fuse required' in str(prompt.text)
        yield from aim(parts['FuseHolder'].get_world_location())
        assert prompt.is_visible()
        assert not state('bFuseInstalled')
    def study(label):
        yield from move(565,1215,598.15)
        yield from aim(u.Vector(730,1280,650))
        yield from wait(.55)
        capture(label)
    yield from study('dark')
    if first:
        yield from open_panel()
        yield from press('E')
        assert not state('bFuseInstalled') and not any(c.is_visible() for c in upstairs)
    yield from move(1810,1350)
    yield from aim(next(c for c in box.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='ToolChestLid').get_world_location())
    yield from press('E')
    yield from wait(.53)
    capture('acquired')
    assert state('bHasFuse') and notices()==['Fuse acquired']
    assert not state('bFuseInstalled')
    yield from press('E')
    yield from wait(1.5)
    assert not notices() and state('bHasFuse')
    if not first:yield from open_panel()
    else:yield from visit_panel()
    capture('install')
    assert prompt.is_visible() and 'Press E' in str(prompt.text)
    yield from aim(target+u.Vector(0,0,180))
    yield from press('E')
    assert not state('bFuseInstalled') and not prompt.is_visible()
    far=target+normal*300
    yield from move(far.x,far.y)
    yield from aim(target)
    yield from press('E')
    assert not state('bFuseInstalled') and not prompt.is_visible()
    yield from visit_panel()
    yield from aim(parts['FuseHolder'].get_world_location())
    yield from press('E')
    yield from wait(.3)
    capture('powered')
    u.log('FUSE lights '+str((sum(c.is_visible() for c in upstairs),len(upstairs),len(below),len(dark),len(other))))
    assert state('bFuseInstalled') and not state('bHasFuse') and not prompt.is_visible()
    assert parts['FuseCartridge'].is_visible() and not panel.is_actor_tick_enabled()
    assert len(notices())==1 and 'restored' in notices()[0]
    assert all(c.is_visible() for c in upstairs)
    assert all(c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION for c in dark)
    assert computer.get_editor_property('bPowerRestored')
    assert monitor.is_visible() and all(not a.get_editor_property('hidden') for a in fill)
    assert safe.get_editor_property('CorrectCode')==code
    yield from press('E')
    yield from press('F')
    yield from wait(1.25)
    assert not notices() and state('bFuseInstalled') and not state('bHasFuse')
    yield from study('lit')
    assert all(c.is_visible() for c in upstairs) and floor1()==original
    assert p.get_component_by_class(u.DarkAreaFlashlightComponent).get_editor_property('active_box_count')==0
    if '-Magazine' in u.SystemLibrary.get_command_line():
        mag,=[a for a in actors if isinstance(a,u.StudyMagazine)]
        def reader_frames(n):
            for _ in range(n):yield
        def tap(k):
            u.MenuValidationLibrary.set_player_key(pc,k,True)
            yield from reader_frames(3)
            u.MenuValidationLibrary.set_player_key(pc,k,False)
            yield from reader_frames(4)
        target=mag.get_actor_location()+u.Vector(0,0,.7)
        yield from move(258,1210,598.15)
        yield from aim(target)
        assert not mag.get_editor_property('bFocused')
        yield from move(439,1072,598.15)
        motion=p.get_component_by_class(u.CharacterMovementComponent)
        motion.set_movement_mode(u.MovementMode.MOVE_WALKING)
        yield from wait(.6)
        assert abs(p.get_actor_location().z-598)<3
        yield from aim(target+u.Vector(0,60,0))
        yield from tap('E')
        assert not mag.get_editor_property('bReading')
        yield from aim(target)
        yield from wait(.55)
        capture('focus')
        assert mag.get_editor_property('bFocused')
        for k in ['E','Escape']:
            yield from tap('E')
            capture('rules')
            assert mag.get_editor_property('bReading') and u.GameplayStatics.is_game_paused(world)
            yield from tap(k)
            assert not mag.get_editor_property('bReading') and not u.GameplayStatics.is_game_paused(world)
            yield from wait(.4)
        yield from aim(target+u.Vector(0,-55,0))
        assert not mag.get_editor_property('bFocused')
        motion.disable_movement()
        yield from move(461,1057,598.15)
        yield from aim(target)
        yield from wait(.4)
        capture('cover')
        u.log('READ_PASS '+level)
    yield from move(590,1072,598.15)
    yield from aim(u.MathLibrary.transform_location(computer.get_actor_transform(),u.Vector(0,20.7,24.5)))
    yield from wait(.6)
    capture('lit_monitor')
    assert monitor.get_user_widget_object() and not u.GameplayStatics.is_game_paused(world)
    yield from press('E')
    # Login pauses world time, so UI checks advance by rendered frames.
    def frames(count=8):
        for _ in range(count):yield
    def login():
        return [w for w in u.WidgetLibrary.get_all_widgets_of_class(world,u.UserWidget,True)
                if w.get_class().get_name()=='WBP_StudyLogin_C']
    def key(*keys):
        for name in keys:
            assert u.MenuValidationLibrary.dispatch_widget_key(screen,name,False),name
    def check_exit():
        assert not u.GameplayStatics.is_game_paused(world) and not login()
        yield from wait(1.0)
        assert pc.get_view_target()==p and not pc.is_move_input_ignored() and not pc.is_look_input_ignored()
        assert not computer.get_editor_property('bCheckingPower')
    yield from frames(35)
    capture('computer')
    screen,=login()
    assert pc.get_view_target()==computer and u.GameplayStatics.is_game_paused(world)
    assert not notices() and not screen.get_editor_property('bAuthenticated')
    assert not screen.get_editor_property('Desktop').is_visible()
    assert str(screen.get_editor_property('Hint').text).splitlines()==['Hint:', 'Find the checkmating move.']
    assert not str(screen.get_editor_property('Feedback').text)
    def check_code():
        assert screen.get_editor_property('bAuthenticated')
        assert screen.get_editor_property('Desktop').is_visible()
        assert str(screen.get_editor_property('SafeCode').text)==code
    u.log('FUSE focus '+str(screen.has_keyboard_focus()))
    key('G','One','H','One','Enter')
    yield from frames()
    capture('incorrect')
    assert not screen.get_editor_property('bAuthenticated')
    assert 'Incorrect' in str(screen.get_editor_property('Feedback').text)
    assert not screen.get_editor_property('MoveInput')
    assert not screen.get_editor_property('Desktop').is_visible()
    key('Escape')
    yield from check_exit()
    yield from press('E')
    yield from frames(35)
    screen,=login()
    key('E','NumPadOne','A','BackSpace','F','One','H')
    yield from frames()
    capture('typed')
    assert screen.get_editor_property('MoveInput')=='e1f1'
    assert not str(screen.get_editor_property('Feedback').text)
    if first:
        assert u.MenuValidationLibrary.click_widget_button(screen,'VerifyButton')
    else:
        key('Enter')
    yield from frames()
    capture('unlocked')
    check_code()
    assert u.MenuValidationLibrary.click_widget_button(screen,'ExitButton')
    yield from check_exit()
    yield from press('E')
    yield from frames(35)
    screen,=login()
    key('A','BackSpace')
    check_code()
    capture('reopened')
    key('Escape')
    yield from check_exit()
    # Keyboard bindings normalize letters. Exercise the raw input on fresh login
    # widgets as well, so the previous successful login cannot mask a failure.
    for notation in ('E1F1','e1F1','E1f1','e1f1'):
        # Create is BlueprintInternalUseOnly and has no Python convenience wrapper.
        screen=u.get_default_object(u.WidgetLibrary).call_method('Create',args=(world,screen.get_class(),pc))
        screen.add_to_viewport(250)
        yield from frames(2)
        assert not screen.get_editor_property('bAuthenticated')
        for letter in notation:
            screen.call_method('TypeMove',args=(letter,))
        assert screen.get_editor_property('MoveInput')==notation
        screen.call_method('VerifyMove')
        yield from frames(2)
        check_code()
        screen.remove_from_parent()
        u.log('FUSE login accepted '+notation)
    front=safe.get_actor_location()+safe.get_actor_forward_vector()*145
    yield from move(front.x,front.y)
    yield from aim(u.MathLibrary.transform_location(safe.get_actor_transform(),u.Vector(25,0,23)))
    assert safe.get_editor_property('bFocused')
    u.MenuValidationLibrary.set_player_key(pc,'F',True)
    yield from frames(4)
    u.MenuValidationLibrary.set_player_key(pc,'F',False)
    yield from frames()
    keypad=safe.get_editor_property('KeypadWidget')
    assert keypad.is_in_viewport()
    for attempt in ('0000',code):
        for digit in attempt:
            assert u.MenuValidationLibrary.click_widget_button(keypad,'Digit'+digit)
        assert u.MenuValidationLibrary.click_widget_button(keypad,'SubmitButton')
        yield from frames()
        assert safe.get_editor_property('bUnlocked')==(attempt==code)
    yield from wait(.8)
    assert not u.GameplayStatics.is_game_paused(world)
    capture('safe_open')
    u.log('POWER same code unlocked safe '+code)
    u.log('FUSE PASS '+prefix+' '+str(out))
def end():
    u.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    u.SystemLibrary.quit_editor()
def tick(dt):
    global task
    try:
        assert time.monotonic()-start<(180 if "-Magazine" in u.SystemLibrary.get_command_line() else 70)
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
