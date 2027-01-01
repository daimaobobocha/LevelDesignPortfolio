"""Run in UE PIE on both house levels (-YardGraybox). Use -ReversePoints for the other order."""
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
    def retry(expected,key,health=None):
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
        assert p.get_editor_property('Current HP')==(health if health is not None else p.get_editor_property('Max HP'))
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
    if 'TypewriterTest' in args:
        import tempfile
        from pathlib import Path
        u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
        out=Path(tempfile.mkdtemp(prefix='Typewriter_'))
        u.log('SAVE path '+str(out))
        def shot(name):
            if 'SaveShots' in args:
                assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(name+'.png')))
        def aim(target):
            cam=u.GameplayStatics.get_player_camera_manager(world,0)
            for _ in range(2):
                pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target))
                yield from wait(.2)
        def e():
            u.MenuValidationLibrary.set_player_key(pc,'E',True)
            yield from wait(.12)
            u.MenuValidationLibrary.set_player_key(pc,'E',False)
            yield from wait(.25)
        machine,=[a for a in actors if a.actor_has_tag('SaveTypewriter')]
        target=machine.get_actor_location()+u.Vector(0,0,16)
        before=cp.get_actor_location()
        yield from move(u.Vector(1850,1115,298))
        yield from aim(target)
        shot('room')
        yield from move(u.Vector(1820,1213,298))
        yield from aim(target+u.Vector(0,-100,15))
        yield from e()
        assert (cp.get_actor_location()-before).length()<1
        for hp in (325,190):
            machine,=[a for a in actors if a.actor_has_tag('SaveTypewriter')]
            yield from aim(target)
            if hp==325:shot('focus')
            assert machine.static_mesh_component.get_editor_property('render_custom_depth')
            panel=one('BP_ElectricalBox_C')
            if hp==325:panel.call_method('ReceiveFuse')
            assert panel.get_editor_property('bHasFuse')
            code=one('BP_CodeSafe_C').get_editor_property('CorrectCode')
            u.GameplayStatics.apply_damage(p,p.get_editor_property('Current HP')-hp,pc,p,u.DamageType)
            yield from wait(.18)
            u.log('SAVE damaged '+str(p.get_editor_property('Current HP')))
            assert p.get_editor_property('Current HP')==hp
            yield from e()
            shot('saved')
            u.log('SAVE anchor '+str(cp.get_actor_location())+' hp '+str(p.get_editor_property('Current HP')))
            yield from retry(u.Vector(1846,1213,298),'R',hp)
            assert one('BP_ElectricalBox_C').get_editor_property('bHasFuse')
            assert one('BP_CodeSafe_C').get_editor_property('CorrectCode')==code
            assert remaining()==2
            u.log('SAVE restored '+str(p.get_editor_property('Current HP')))
        u.log('SAVE PASS '+level)
        return
    assert remaining()==2
    code=one('BP_CodeSafe_C').get_editor_property('CorrectCode')
    def keys():
        return [a for a in actors if u.SystemLibrary.is_valid(a) and a.get_class().get_name()=='BP_Key_C']
    key_count=len(keys())
    def checkstate(fuse,unlocked):
        assert one('BP_CodeSafe_C').get_editor_property('CorrectCode')==code
        assert one('BP_ElectricalBox_C').get_editor_property('bHasFuse')==fuse
        assert one('BP_CodeSafe_C').get_editor_property('bUnlocked')==unlocked
        u.log('CHECK restored fuse='+str(fuse)+' unlocked='+str(unlocked)+' remaining='+str(remaining()))
    def verify_items(saved):
        assert len(keys())==key_count-int(saved)
        assert p.get_component_by_class(u.DarkAreaFlashlightComponent).get_editor_property('has_collected_flashlight')==saved
        assert bool(u.GameplayStatics.get_all_actors_of_class(world,u.load_class(None,'/Game/Actors/BP_FlashLight.BP_FlashLight_C')))!=saved
        assert one('BP_Door_WithKey_C').get_editor_property('bHandleColorsRevealed')==saved
        u.log('CHECK key count, handle, flashlight OK saved='+str(saved))
    def take_items():
        flash=one('BP_FlashLight_C')
        body=next(c for c in flash.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='Sphere')
        yield from move(u.Vector(365,865,298) if body.get_world_location().y<1000 else u.Vector(400,1310,298))
        cam=u.GameplayStatics.get_player_camera_manager(world,0)
        for _ in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),body.get_world_location()))
            yield from wait(.3)
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.12)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
        yield from wait(.5)
        assert p.get_component_by_class(u.DarkAreaFlashlightComponent).get_editor_property('has_collected_flashlight')
        keys()[0].destroy_actor()
        one('BP_Door_WithKey_C').call_method('RevealHandleColors')
    one('BP_ElectricalBox_C').call_method('ReceiveFuse')
    yield from retry(cp.get_actor_location(),'R')
    checkstate(False,False)
    assert remaining()==2
    a,b=u.Vector(-75,1380,199),u.Vector(150,1040,299)
    if 'ReversePoints' in args:a,b=b,a
    yield from approach(a)
    assert remaining()==1,remaining()
    one('BP_ElectricalBox_C').call_method('ReceiveFuse')
    one('BP_CodeSafe_C').call_method('UnlockSafe')
    yield from take_items()
    yield from retry(a,'Enter')
    checkstate(False,False)
    verify_items(False)
    yield from take_items()
    assert remaining()==1
    one('BP_ElectricalBox_C').call_method('ReceiveFuse')
    one('BP_CodeSafe_C').call_method('UnlockSafe')
    yield from approach(b)
    assert remaining()==0,remaining()
    yield from retry(b,'R')
    checkstate(True,True)
    verify_items(True)
    assert remaining()==0
    yield from approach(a)
    yield from retry(b,'Enter')
    checkstate(True,True)
    verify_items(True)
    assert remaining()==0
    u.log('CHECK PASS '+level+' first='+str(a))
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


