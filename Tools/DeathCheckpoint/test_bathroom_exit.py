"""PIE from the saved start. Optional -KitchenEarly or -KitchenLate entry checks."""
import unreal, time, traceback

editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
started=time.monotonic()
run=None

def scenario(world,p):
    args=unreal.SystemLibrary.get_command_line()
    early='KitchenEarly' in args
    late='KitchenLate' in args
    level=unreal.GameplayStatics.get_current_level_name(world)
    assert level==('LVL_LevelBuild_Graybox' if 'KitchenGray' in args else 'LVL_LevelBuild'),level
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    by={a.get_name():a for a in actors}
    enemy,=[a for a in actors if a.actor_has_tag('LivingRoomPatrol')]
    manager=next(a for a in actors if a.get_class().get_name()=='BP_ThreatWarningManager_C')
    widget=manager.get_editor_property('ThreatWidget')
    label=widget.get_editor_property('ThreatLabel')
    warning=manager.get_component_by_class(unreal.AudioComponent)
    pc=unreal.GameplayStatics.get_player_controller(world,0)
    movement=p.get_component_by_class(unreal.CharacterMovementComponent)
    now=lambda:unreal.GameplayStatics.get_time_seconds(world)
    def log(msg):unreal.log('BATH_EXIT %.3f '%now()+msg)
    prop=enemy.get_editor_property
    def dormant():
        assert prop('hidden') and not enemy.get_actor_enable_collision()
        assert not prop('bSpawnWarningPending') and not warning.is_playing()
        assert widget.get_render_opacity()==0 and not prop('bBathroomExitTriggered')
    def wait(seconds):
        until=now()+seconds
        while now()<until:yield
    def walk(x,y):
        start=now()
        while True:
            pos=p.get_actor_location()
            delta=unreal.Vector(x-pos.x,y-pos.y,0)
            if delta.length()<(22 if y==650 else 14):
                movement.stop_movement_immediately()
                return
            assert now()-start<7,('blocked',x,y,pos)
            pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(pos,pos+delta))
            p.add_movement_input(delta.normal(),min(1.0 if early else .9,delta.length()/85),False)
            yield
    def door(name):
        actor=by[name]
        mesh=next(c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
        target=mesh.get_world_location()
        if name=='BP_Door_C_4':
            assert (target-unreal.Vector(619,151,310)).length()<2,target
        pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location(),target))
        yield from wait(.3)
        unreal.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.12)
        unreal.MenuValidationLibrary.set_player_key(pc,'E',False)
        yield from wait(.85)
        assert mesh.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION,name
        log('opened '+name)
    unreal.SystemLibrary.execute_console_command(world,'t.MaxFPS 45')
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    yield from wait(.5)
    dormant()
    for action in [(-430,250),(-110,240),'BP_Door2_C_1',(150,240),(160,450),'BP_Door_C_2',(440,450),(440,150),(510,150),'BP_Door_C_4']:
        yield from (door(action) if isinstance(action,str) else walk(*action))
        dormant()
    yield from wait(3.3)
    dormant()
    log('silent with door open on bathroom side')
    crossed=trigger=None
    for _ in walk(725,150):
        if p.get_actor_location().x>=619 and crossed is None:crossed=now()
        if prop('bBathroomExitTriggered') and trigger is None:
            trigger=now()
            log('triggered at '+str(p.get_actor_location()))
        yield
    assert crossed and trigger and 0<=trigger-crossed<.2,(crossed,trigger)
    # Only the default route doubles back. Cancellation tests head straight to the kitchen.
    if not (early or late):
        yield from walk(540,150)
    yield from walk(780,150)
    assert now()-trigger<3 and not prop('bSpawnWarningPending')
    assert abs(prop('KitchenEncounterStart')-trigger)<.15
    if early or late:
        yield from walk(780,1250)
        yield from door('BP_Door_C_3')
        if late:
            yield from walk(695,1250)
            while now()-trigger<7:
                if now()-trigger<4.9:
                    assert not prop('bSpawnWarningPending') and not warning.is_playing()
                yield
            assert prop('bSpawnWarningPending') and warning.is_playing() and str(label.get_text())=='HIDE'
            log('HIDE active before late kitchen entry')
        else:
            assert not prop('bSpawnWarningPending') and not warning.is_playing()
        for _ in walk(490,1250):
            if p.get_actor_location().x>605:assert unreal.SystemLibrary.is_valid(enemy)
            if early:assert not warning.is_playing()
            yield
        log('kitchen entered after %.3f s'%(now()-trigger))
        assert now()-trigger<10 and not unreal.SystemLibrary.is_valid(enemy)
        assert not warning.is_playing()
        yield from walk(780,1250)
        yield from walk(780,650)
        while now()-trigger<12:
            assert not warning.is_playing() and not widget.get_render_opacity()
            yield
        assert not any(a.actor_has_tag('LivingRoomPatrol') for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor))
        log('PASS '+('late' if late else 'early')+' cancellation after leaving kitchen '+level)
        return
    while not prop('bSpawnWarningPending'):
        assert prop('hidden') and not enemy.get_actor_enable_collision()
        assert not warning.is_playing() and widget.get_render_opacity()==0
        assert now()-trigger<5.2
        yield
    start=now()
    log('warning delay %.3f'%(start-trigger))
    assert 4.95<=start-trigger<5.15
    yield from wait(.2)
    assert warning.is_playing() and str(label.get_text())=='HIDE' and widget.get_render_opacity()==1
    yield from walk(780,650)
    yield from walk(1000,650)
    while prop('bSpawnWarningPending'):
        assert prop('hidden') and not enemy.get_actor_enable_collision() and now()-start<5.2
        yield
    log('warning length %.3f spawn after %.3f kitchen %s'%(now()-start,now()-trigger,enemy.get_actor_location()))
    assert 9.95<=now()-trigger<10.15
    assert 4.95<=now()-start<5.15 and not prop('hidden') and enemy.get_actor_enable_collision()
    assert enemy.get_actor_location().x<550
    while not str(prop('EnemyState')).endswith(': 2>'):
        assert now()-start<15
        yield
    yield from wait(.15)
    assert not warning.is_playing() and str(label.get_text())=='RUN' and widget.get_render_opacity()==1
    log('PASS natural chase '+unreal.GameplayStatics.get_current_level_name(world))

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def tick(dt):
    global run
    try:
        assert time.monotonic()-started<100,'PIE timeout'
        if run is None:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not player:return
            run=scenario(world,player)
        next(run)
    except StopIteration:finish()
    except Exception:
        unreal.log_error('BATH_EXIT FAIL '+traceback.format_exc())
        finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
