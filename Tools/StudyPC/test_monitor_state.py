"""PIE monitor persistence and checkpoint regression. Add -YardGraybox for the second map."""
import unreal as u
import time,traceback
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
args=u.SystemLibrary.get_command_line()
level='LVL_LevelBuild_Graybox' if 'YardGraybox' in args else 'LVL_LevelBuild'
assert editor.load_level('/Game/'+level)
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic()
task=None
def verify(world,p):
    assert u.GameplayStatics.get_current_level_name(world)==level
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor)
    pc=u.GameplayStatics.get_player_controller(world,0)
    cp,=[a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C']
    menu,=[a for a in actors if a.get_class().get_name()=='BP_MenuInput_C']
    movement=p.get_component_by_class(u.CharacterMovementComponent)
    cls=u.load_class(None,'/Game/Gameplay/Checkpoint/BP_CheckpointTrigger.BP_CheckpointTrigger_C')
    def one(name):
        return next(a for a in actors if u.SystemLibrary.is_valid(a) and a.get_class().get_name()==name)
    def remaining():return len(u.GameplayStatics.get_all_actors_of_class(world,cls))
    def wait(dt):
        until=time.monotonic()+dt
        while time.monotonic()<until:yield
    def move(pos):
        movement.stop_movement_immediately()
        p.set_actor_location(pos,False,True)
        yield from wait(.32)
    def retry(expected,key):
        nonlocal world,actors,pc,p,cp,movement,menu
        assert (cp.get_actor_location()-expected).length()<.1
        yield from move(u.Vector(1000,650,298))
        u.MenuValidationLibrary.set_player_key(pc,'Zero',True)
        yield from wait(.15)
        u.MenuValidationLibrary.set_player_key(pc,'Zero',False)
        yield from wait(.25)
        widget=cp.get_editor_property('DeathWidget')
        assert cp.get_editor_property('bIsDead') and widget.is_in_viewport() and u.GameplayStatics.is_game_paused(world)
        assert u.MenuValidationLibrary.dispatch_widget_key(widget,key)
        world=actors=pc=p=cp=movement=menu=widget=None
        yield from wait(.8)
        world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
        assert world and u.GameplayStatics.get_current_level_name(world)==level
        p=u.GameplayStatics.get_player_character(world,0)
        actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor)
        pc=u.GameplayStatics.get_player_controller(world,0)
        cp=one('BP_CheckpointStart_C')
        movement=p.get_component_by_class(u.CharacterMovementComponent)
        yield from wait(.35)
        assert not cp.get_editor_property('bIsDead') and not u.GameplayStatics.is_game_paused(world)
        assert p.get_editor_property('Current HP')==p.get_editor_property('Max HP')
        assert movement.movement_mode==u.MovementMode.MOVE_WALKING
        assert (p.get_actor_location()-expected).length()<6,(p.get_actor_location(),expected)
        if expected.x<1000:assert abs(pc.get_control_rotation().yaw+90)<2 or abs(pc.get_control_rotation().yaw-270)<2
        u.log('CHECK '+key+' respawn '+str(p.get_actor_location()))
    def approach(pos):
        # Walk through the cedar gap or along the window-side kitchen aisle.
        sign=-1 if pos.x<0 else 1
        yield from move(u.Vector(-83,1600,199) if sign<0 else u.Vector(150,815,299))
        assert (p.get_actor_location()-pos).length()>150
        t=time.monotonic()
        while (pos.y-p.get_actor_location().y)*sign>10:
            assert time.monotonic()-t<5,p.get_actor_location()
            p.add_movement_input(u.Vector(0,sign,0),.65,True)
            yield
        movement.stop_movement_immediately()
        yield from wait(.25)
    menu.get_editor_property('MenuWidget').call_method('ResumeGame')
    yield from wait(.55)
    assert remaining()==2
    a,b=u.Vector(-75,1380,199),u.Vector(150,1040,299)
    def part(a,name):
        return next(c for c in a.get_components_by_class(u.SceneComponent) if c.get_name()==name)
    def aim(pos):
        for _ in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(u.GameplayStatics.get_player_camera_manager(world,0).get_camera_location(),pos))
            yield from wait(.24)
    def press():
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.11)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
        yield from wait(.95)
    def power():
        box=one('BP_Toolbox_C')
        panel=one('BP_ElectricalBox_C')
        yield from move(u.Vector(1810,1350,298))
        yield from aim(part(box,'ToolChestLid').get_world_location())
        yield from press()
        assert panel.get_editor_property('bHasFuse')
        loc=panel.get_actor_location()+panel.get_actor_forward_vector()*123
        yield from move(u.Vector(loc.x,loc.y,298))
        yield from aim(panel.get_actor_location())
        yield from press()
        assert panel.get_editor_property('bOpened')
        yield from aim(part(panel,'FuseHolder').get_world_location())
        yield from press()
        verify_power(True)
    def verify_power(on):
        box=one('BP_Toolbox_C')
        panel=one('BP_ElectricalBox_C')
        monitor=one('BP_StudyComputer_C')
        assert panel.get_editor_property('bFuseInstalled')==on and box.get_editor_property('bOpened')==on
        assert part(panel,'FuseCartridge').is_visible()==on
        assert monitor.get_editor_property('bPowerRestored')==on and part(monitor,'PoweredScreen').is_visible()==on
        lights=[c for obj in actors if u.SystemLibrary.is_valid(obj) and obj.get_class().get_name() in ('BP_Light_C','BP_Light1_C','BP_Light2_C','BP_Lamp_C') for c in obj.get_components_by_class(u.LightComponent) if c.get_world_location().z>=500]
        assert lights and all(c.is_visible()==on for c in lights)
        u.log('CHECK power '+str(on)+' '+str(part(box,'LidPivot').get_world_rotation())+' '+str(part(panel,'PanelHinge').get_world_rotation()))
    from pathlib import Path
    import tempfile
    project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert not Path(tempfile.gettempdir()).resolve().is_relative_to(project)
    out=Path(tempfile.mkdtemp(prefix='RE01_Monitor_'))
    u.log('CHECK frames '+str(out))
    def computer():return one('BP_StudyComputer_C')
    def monitor():return part(computer(),'PoweredScreen').get_user_widget_object()
    def capture(label):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(label+'.png')))
    def enter():
        yield from move(u.Vector(590,1072,598.15))
        yield from aim(u.MathLibrary.transform_location(computer().get_actor_transform(),u.Vector(0,20.7,24.5)))
        yield from wait(.3)
        assert computer().get_editor_property('bMonitorFocused')
        yield from press()
        assert pc.get_view_target()==computer() and u.GameplayStatics.is_game_paused(world)
        assert login().is_in_viewport()
    def login():return computer().get_editor_property('LoginScreen')
    def key(*keys):
        for k in keys:assert u.MenuValidationLibrary.dispatch_widget_key(login(),k,False)
    def click(name):
        assert u.MenuValidationLibrary.click_widget_button(login(),name)
    def snapshot(w):
        def prop(k):return w.get_editor_property(k)
        assert str(prop('BirthdayDateFormat').text)=='mm/dd/yy'
        assert prop('BirthdayDateFormat').get_parent()==prop('BirthdayDate').get_parent()
        return (prop('bAuthenticated'),prop('MoveInput'),[str(prop(n).text) for n in ('Feedback','MoveDisplay','BirthdayDate')],
                [prop(n).get_visibility() for n in ('Desktop','ChatWindow','MailWindow','BirthdayLetter','UnreadBadge','UnreadMark','InboxPane','InboxSelection','DraftsSelection','SentSelection','TrashSelection')])
    def leave(label,button=False):
        state=snapshot(login())
        if button:click('ExitButton')
        else:key('Escape')
        yield from wait(1.2)
        assert not u.GameplayStatics.is_game_paused(world) and pc.get_view_target()==p
        assert not pc.is_move_input_ignored() and not pc.is_look_input_ignored()
        capture(label)
        assert state==snapshot(monitor()),(state,snapshot(monitor()))
        u.log('CHECK monitor matches '+label)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    yield from approach(a)
    yield from power()
    yield from enter()
    key('E','One')
    yield from leave('partial')
    yield from enter()
    assert login().get_editor_property('MoveInput')=='e1'
    key('F','One','Enter')
    assert login().get_editor_property('bAuthenticated')
    yield from leave('desktop',True)
    yield from enter()
    click('MailButton')
    click('BirthdayButton')
    assert login().get_editor_property('BirthdayLetter').is_visible()
    yield from wait(.25)
    capture('date_format')
    saved=snapshot(login())
    yield from leave('letter')
    yield from approach(b)
    yield from enter()
    assert snapshot(login())==saved
    click('TrashFolder')
    yield from leave('trash')
    yield from enter()
    click('ChatButton')
    yield from leave('chat',True)
    yield from retry(b,'R')
    verify_power(True)
    assert snapshot(monitor())==saved and snapshot(login())==saved
    yield from enter()
    assert snapshot(login())==saved
    yield from leave('restored')
    u.log('CHECK PASS monitor '+level)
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
