"""PIE checks for camera clearance, the two alternative escapes and the opposite kitchen door.
Run with -ExecutePythonScript on both levels (-YardGraybox) and repeat with -GalleryFirst.
Use -KitchenFirst to reverse the intercepts or -LoseEarly to evade both.
Use -SightRecent, -SightExpired, -SightObscured, -SightNoLook or -SightMoving
to isolate the kitchen sight rule. -GalleryFirst selects the other entrance.
The pawn crosses the fence using movement input. Teleports isolate each encounter trigger.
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
    def enemies():
        return [a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Pawn) if a.actor_has_tag('BalconyAmbush')]
    def now():return u.GameplayStatics.get_time_seconds(world)
    def wait(t):
        end=now()+t
        while now()<end:
            assert not u.GameplayStatics.is_game_paused(world),'Unexpected pause during escape'
            yield
    def aim(v):
        pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),v))
        yield from wait(.25)
    def press():
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.08)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
        yield from wait(.6)
    def move(x,y,z=598):
        p.set_actor_location(u.Vector(x,y,z),False,True)
        yield from wait(.28)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    # Keep first-frame travel bounded when the editor is compiling shaders.
    u.SystemLibrary.execute_console_command(world,'t.MaxFPS 60')
    yield from wait(.45)
    gallery='GalleryFirst' in u.SystemLibrary.get_command_line()
    stairs=(925,-152,453)
    tv=(1140,735,599)
    kitchen=(551,1248,298)
    hall=(151,785,298)
    routes=[('landing',stairs,(360,-130,610),(1,0,0)),('BP_Door_OneSide_C_8',tv,(353,452,610),(1,0,0))]
    kitchens=[('BP_Door_OneSide_C_1',kitchen,(151,685,310),(0,1,0)),('BP_Door_C_3',hall,(620,1250,310),(-1,0,0))]
    cap=p.get_component_by_class(u.CapsuleComponent)
    def eye():
        return cam.get_camera_location().z-p.get_actor_location().z
    standing=eye()
    p.crouch()
    yield from wait(.36)
    for pitch in (0,-60,65,0):
        pc.set_control_rotation(u.Rotator(pitch=pitch,yaw=0))
        yield from wait(.13)
        assert 5<eye()<cap.get_scaled_capsule_half_height()-6,eye()
    u.log('CHECK crouched eye %.2f cap %.2f'%(eye(),cap.get_scaled_capsule_half_height()))
    p.un_crouch()
    yield from wait(.35)
    assert abs(standing-eye())<1
    cover=one('BP_FenceCover_C')
    yield from move(2150,1641.25,199)
    for _ in range(2):yield from aim(u.Vector(2004,1641.25,167))
    yield from press()
    yield from wait(1.6)
    assert cover.get_editor_property('bOpened')
    pc.set_control_rotation(u.Rotator(yaw=180))
    p.crouch()
    yield from wait(.22)
    start=now()
    heights=[]
    while p.get_actor_location().x>1870:
        assert now()-start<4,p.get_actor_location()
        p.add_movement_input(u.Vector(-1,0,0),1,True)
        if abs(p.get_actor_location().x-1990)<55:
            heights.append(eye())
            assert eye()<cap.get_scaled_capsule_half_height()-5
        yield
    assert len(heights)>2
    p.un_crouch()
    yield from wait(.3)
    u.log('CHECK crawl through eye '+str((min(heights),max(heights))))
    assert cap.get_scaled_capsule_half_height()>90
    for point in (stairs,tv,kitchen):
        yield from move(*point)
        assert not enemies()
    u.log('CHECK no early ambush')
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
    yield from move(-56,-85)
    mode=next((k for k in ('Recent','Expired','Obscured','NoLook','Moving')
               if '-Sight'+k in u.SystemLibrary.get_command_line()),None)
    # Keep the pursuer off camera for the original door interception checks.
    pc.set_control_rotation(u.Rotator(yaw=-90 if mode else 0))
    yield from wait(.25)
    m=one('BP_ChaseAudioManager_C')
    cp=one('BP_CheckpointStart_C')
    assert not m.get_editor_property('bChaseAudioActive')
    yield from move(-56,150)
    e,=enemies()
    assert m.get_editor_property('bChaseAudioActive')
    def getleaf(name):
        a=next(a for a in actors if a.get_name()==name)
        return next(c for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='Cube')
    if mode:
        route=kitchens[gallery]
        door=getleaf(route[0])
        assert door.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
        # Hold the pursuer still for precise timing tests. Moving uses normal AI.
        if mode!='Moving':
            e.get_component_by_class(u.CharacterMovementComponent).disable_movement()
            e.set_actor_location(u.Vector(-56,855,599),False,True)
        yield from wait(.35)
        if mode=='Obscured':
            yield from move(514,1084)
        if mode!='NoLook':
            yield from aim(e.get_actor_location()+u.Vector(0,0,20))
            hit=u.SystemLibrary.line_trace_single(world,cam.get_camera_location(),e.get_actor_location()+u.Vector(0,0,20),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[p,e],u.DrawDebugTrace.NONE,True)
            u.log('CHECK occluded='+str(bool(hit))+' enemy='+str(e.get_actor_location()))
            assert bool(hit)==(mode=='Obscured')
        start_away=now()
        pc.set_control_rotation(u.Rotator(yaw=-90))
        yield from wait(7.7 if mode=='Expired' else 7.3 if mode=='Recent' else .4)
        before=e.get_actor_location()
        u.log('CHECK entry after '+str(now()-start_away)+' route='+route[0])
        p.set_actor_location(u.Vector(*route[1]),False,True)
        yield from wait(.20)
        def redirected():return (e.get_actor_location()-before).length()>200
        assert enemies()==[e] and not cp.get_editor_property('bIsDead')
        u.log('CHECK redirected='+str(redirected())+' door='+str(door.get_collision_enabled()))
        if mode=='Moving':
            assert not redirected() and door.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
            assert m.get_editor_property('bChaseAudioActive')
            assert (before-e.get_actor_location()).length()>1
        elif mode=='Recent':
            assert not redirected()
            assert door.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
            yield from wait(.8)
            assert not redirected()
            yield from move(775,665,298)
            yield from move(*kitchens[not gallery][1])
            assert not redirected() and enemies()==[e]
            yield from move(*routes[gallery][1])
            assert redirected() and enemies()==[e]
            u.log('CHECK no delayed interception, upstairs still works')
        else:
            assert redirected() and door.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        u.log('CHECK PASS kitchen sight '+mode+' '+level)
        return
    def challenge(route):
        name,place,center,face=route
        c=None if name=='landing' else getleaf(name)
        assert c is None or c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION,name
        p.set_actor_location(u.Vector(*place),False,True)
        t=now()
        yield from wait(.1)
        foe,=enemies()
        def prog():return sum(a*b for a,b in zip((foe.get_actor_location()-u.Vector(*center)).to_tuple(),face))
        u.log('CHECK '+name+' leaf '+str(c.get_collision_enabled() if c else 'open')+' enemy '+str(foe.get_actor_location())+' player '+str(p.get_actor_location()))
        assert c is None or c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION,name
        assert abs(prog())<135
        while prog()<80 and now()-t<2.4:yield
        u.log('CHECK passed sill '+name+' '+str(foe.get_actor_location())+' %.3fs'%(now()-t))
        assert prog()>=80,name
        assert not cp.get_editor_property('bIsDead')
    def no_redirect(point):
        before=e.get_actor_location()
        p.set_actor_location(u.Vector(*point),False,True)
        yield from wait(.12)
        assert enemies()==[e] and (e.get_actor_location()-before).length()<160,point
        assert not cp.get_editor_property('bIsDead')
    def upstairs():
        yield from challenge(routes[gallery])
        yield from no_redirect(routes[not gallery][1])
        yield from no_redirect(routes[gallery][1])
    def kitchen_route():
        yield from challenge(kitchens[gallery])
        assert enemies()==[e]
        # Both kitchen entrances lead past the body. Let AI path following
        # close the distance before moving the player out of contact range.
        t=now()
        samples=[]
        while (e.get_actor_location()-p.get_actor_location()).length()>175:
            pos=e.get_actor_location()
            if now()-t>=.2*len(samples):samples.append((round(pos.x),round(pos.y)))
            assert now()-t<6,samples
            assert abs(pos.x-330)>55 or abs(pos.y-1040)>91,pos
            yield
        u.log('CHECK kitchen detour '+str(samples))
        # Exit, then re-enter on the far side instead of teleporting back into melee.
        yield from no_redirect((780,650,298))
        yield from no_redirect(kitchens[not gallery][1])
    args=u.SystemLibrary.get_command_line()
    if 'LoseEarly' not in args:
        for route in ((kitchen_route,upstairs) if 'KitchenFirst' in args else (upstairs,kitchen_route)):
            yield from route()
            assert enemies()==[e]
    # Wait out the Blueprint's real loss timeout, including with both chances unused.
    yield from move(-5000,-5000,300)
    t=now()
    while enemies() and now()-t<14:yield
    assert not enemies(),'Pursuer failed to despawn'
    for loc in (stairs,tv,kitchen,hall,(-56,150)):
        yield from move(*loc)
        assert not enemies(),'Encounter restarted'
    u.log('CHECK PASS '+level+' gallery='+str(gallery))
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
