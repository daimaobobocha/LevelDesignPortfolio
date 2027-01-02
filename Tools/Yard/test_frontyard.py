import unreal as u,time,traceback
from pathlib import Path
import tempfile
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'))
from road_layout import SETBACK, BARRIER, CAR, PASS_FLAT, drive_width
out=Path(tempfile.mkdtemp(prefix="RE01_Frontyard_")) if Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() in Path(__file__).resolve().parents else Path(__file__).parent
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
    movement=p.get_component_by_class(u.CharacterMovementComponent)
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages')
    def uses(asset):
        return [a for a in actors if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name()==asset]
    assert len(uses('SM_Fence_Cedar'))==22
    assert len(uses('SM_Fence_Cedar_Broken'))==1
    gate,=uses('SM_Gate_CedarGarden')
    assert (gate.get_actor_location()-u.Vector(-1320,1120,100)).length()<.1
    assert len(uses('SM_BackyardGround'))==1
    assert len(uses('SM_Fence_Steel'))==25 and len(uses('SM_FrontStep'))==5
    panel,=uses('SM_Fence_Steel_Crawl')
    assert (panel.get_actor_location()-u.Vector(1990,1641.25,100)).length()<.1
    cap=p.get_component_by_class(u.CapsuleComponent)
    cover,=[a for a in actors if a.get_class().get_name()=='BP_FenceCover_C']
    prompt=cover.get_component_by_class(u.TextRenderComponent)
    sheet=cover.get_component_by_class(u.StaticMeshComponent)
    warning=u.load_asset('/Game/Props/Yard/M_WarningPrint')
    assert warning and warning in sheet.get_materials()
    def wait(t):
        end=u.GameplayStatics.get_time_seconds(world)+t
        while u.GameplayStatics.get_time_seconds(world)<end:yield
    def press():
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.06)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
    def aim(x,target):
        p.set_actor_location(u.Vector(x,1641.25,199),False,True)
        yield from wait(.21)
        for _ in range(2):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),target))
            yield from wait(.16)
    def capture(tag):
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+tag+'.png')))
    target=u.Vector(2004,1641.25,167)
    yield from aim(2360,target)
    capture('covered')
    assert not prompt.is_visible()
    yield from press()
    assert not cover.get_editor_property('bOpened')
    yield from aim(2140,u.Vector(2004,1641.25,407))
    assert not prompt.is_visible()
    yield from press()
    assert not cover.get_editor_property('bOpened')
    yield from aim(2140,target)
    p.crouch()
    for _ in range(280):
        p.add_movement_input(u.Vector(-1,0,0),1,True)
        yield
        if p.get_actor_location().x<2044:break
    yield from wait(.1)
    assert 2040<p.get_actor_location().x<2045,p.get_actor_location()
    u.log('WIN covered opening blocks crouched player')
    p.un_crouch()
    yield from aim(2150,target)
    capture('prompt')
    assert prompt.is_visible() and str(prompt.text)=='Press E'
    yield from press()
    yield from wait(.16)
    assert cover.get_editor_property('bOpened') and not prompt.is_visible()
    capture('lifting')
    assert sheet.get_world_location().z>185,sheet.get_world_location()
    yield from press()
    yield from wait(.27)
    capture('turning')
    yield from wait(.85)
    capture('open')
    assert (sheet.get_world_location()-u.Vector(2104,1767.25,168.5)).length()<1,sheet.get_world_location()
    assert abs(sheet.get_world_rotation().yaw+90)<1,sheet.get_world_rotation()
    yield from aim(2360,u.Vector(2020,1680,184))
    capture('aside')
    assert not prompt.is_visible()
    u.log('WIN fence cover placed aside '+level)
    for direction in (-1,1):
        p.set_actor_location(u.Vector(1990-direction*130,1641.25,199),False,True)
        for _ in range(15):yield
        def advance():
            p.add_movement_input(u.Vector(direction,0,0),1,True)
        for _ in range(95):
            advance()
            yield
        assert -55<direction*(p.get_actor_location().x-1990)<-32,p.get_actor_location()
        p.crouch()
        for _ in range(400):
            if direction*(p.get_actor_location().x-1990)>=-4:break
            advance()
            yield
        assert abs(p.get_actor_location().x-1990)<12,p.get_actor_location()
        movement.stop_movement_immediately()
        p.un_crouch()
        for _ in range(12):yield
        assert cap.get_scaled_capsule_half_height()<55
        for _ in range(400):
            if direction*(p.get_actor_location().x-1990)>105:break
            advance()
            yield
        movement.stop_movement_immediately()
        assert direction*(p.get_actor_location().x-1990)>100,p.get_actor_location()
        assert cap.get_scaled_capsule_half_height()>90
        u.log('WIN standing blocked, crouch through, stood outside '+str(direction))
    assert len(uses('SM_SideLawn'))==1
    meadow,=[a for a in actors if a.get_class().get_name()=='BP_SideLawn_C']
    assert len(meadow.get_components_by_class(u.BoxComponent))==2
    # Walk the open strip on the wall side of both porch columns.
    radius=cap.get_scaled_capsule_radius()
    for x0,sign in [(1830,-1),(-115,1)]:
        p.set_actor_location(u.Vector(x0,1564,199),False,True)
        for _ in range(12):yield
        for _ in range(1800):
            if (p.get_actor_location().x-(1800 if sign>0 else -100))*sign>0:break
            p.add_movement_input(u.Vector(sign,0,0),1,True)
            yield
        else:raise AssertionError(('side walk blocked',p.get_actor_location()))
        movement.stop_movement_immediately()
        u.log('WIN walked porch '+level+' '+str(sign))
    # Test both player-only barriers, including the return at the wood fence.
    for x0,y0,dx,dy,limit in [(1000,1580,0,1,1790),(1835,1600,0,1,1790),(-70,1640,-1,0,200)]:
        p.set_actor_location(u.Vector(x0,y0,199),False,True)
        for _ in range(12):yield
        for _ in range(130):
            p.add_movement_input(u.Vector(dx,dy,0),1,True)
            yield
        movement.stop_movement_immediately()
        pos=p.get_actor_location()
        assert abs(dx*pos.x+dy*pos.y+radius-limit)<3,pos
        u.log('WIN grass stopped player '+str(pos))
    assert len(uses('SM_FrontyardGround'))==1
    front,=uses('SM_Gate_Steel')
    assert (front.get_actor_location()-u.Vector(3420,-700,100)).length()<.1
    radius=p.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_radius()
    barrier,=uses('SM_TimberWireBarrier')
    assert warning in barrier.static_mesh_component.get_materials()
    assert (barrier.get_actor_location()-u.Vector(*BARRIER)).length()<.1
    x,y,_=BARRIER
    for dy in (-165,0,165):
        hit=u.SystemLibrary.capsule_trace_single(world,u.Vector(x-160,y+dy,198),u.Vector(x+160,y+dy,198),
                radius,92,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
        assert hit and barrier in hit.to_tuple(),dy
    car,=[a for a in actors if a.get_class().get_name()=='BP_CrownVictoriaPolice_C']
    # The dressed level has the same police cruiser farther along the driveway.
    parked=u.Vector(*CAR)
    if level=='LVL_LevelBuild':parked.x=7640
    assert (car.get_actor_location()-parked).length()<.1
    beams=car.get_components_by_class(u.SpotLightComponent)
    assert len(beams)==2 and all(c.is_visible() and c.get_forward_vector().x<-.97 for c in beams)
    cx=parked.x
    hit=u.SystemLibrary.capsule_trace_single(world,u.Vector(cx+360,parked.y,198),u.Vector(cx,parked.y,198),
        radius,92,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
    assert hit and car in hit.to_tuple()
    # The unlit yard car leaves the walkway side of the driveway open.
    for asset,count in [('SM_Parked4x4',1),('SM_PicnicTable',1),('SM_PicnicChair',4),
                        ('SM_WoodenGardenSwing',1)]:
        props=uses(asset)
        assert len(props)==count,asset
        for prop in props:
            assert prop.static_mesh_component.get_collision_response_to_channel(
                u.CollisionChannel.ECC_PAWN)==u.CollisionResponseType.ECR_BLOCK
            pos=prop.get_actor_location()
            hit=u.SystemLibrary.line_trace_single(world,pos+u.Vector(0,0,310),pos+u.Vector(0,0,10),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
            assert hit and prop in hit.to_tuple(),asset
    for start,end in [((2110,-700),(2360,-540)),((2360,-540),(3320,-540)),
                      ((3320,-540),(3320,-700)),((2540,-540),(2540,150)),
                      ((2540,150),(2420,1400)),((2420,1400),(2150,1640)),
                      ((3220,150),(3220,1030)),((3220,1030),(2430,1030)),
                      ((3490,y),(x-160,y)),((x+160,y),(cx-310,y)),((cx+310,y),(4350+SETBACK,y)),
                      ((cx-310,y+117),(cx+310,y+117)),
                      ((x-150,y+240),(x+150,y+240))]:
        assert not u.SystemLibrary.capsule_trace_single(world,u.Vector(*start,198),u.Vector(*end,198),radius,92,
                u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
    p.set_actor_location(u.Vector(2550,150,200),False,True)
    for direction,target,height in [(-1,2220,296),(1,2550,196)]:
        for _ in range(120):
            if (p.get_actor_location().x-target)*direction>=0:break
            p.add_movement_input(u.Vector(direction,0,0),.85,True)
            yield
        for _ in range(10):yield
        loc=p.get_actor_location()
        u.log('YARD PLAY steps '+str(loc))
        assert abs(loc.z-height)<9 and (loc.x-target)*direction>=0,loc
    assert len(uses('SM_Roadway'))==len(uses('SM_RoadApproach'))==1
    assert len(uses('SM_RoadLantern'))==7
    weeds,=[a for a in actors if a.get_class().get_name()=='BP_DrivewayWeeds_C']
    blocks=weeds.get_components_by_class(u.BoxComponent)
    assert blocks and all(c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)
                          ==u.CollisionResponseType.ECR_BLOCK for c in blocks)
    # Test actual player movement. The grass boxes deliberately ignore visibility traces.
    def walk(target):
        for _ in range(1200):
            loc=p.get_actor_location()
            delta=u.Vector(target[0]-loc.x,target[1]-loc.y,0)
            assert loc.z>175,loc
            if delta.length()<10:break
            p.add_movement_input(delta/delta.length(),1,True)
            yield
        else:raise AssertionError(('road blocked',target,p.get_actor_location()))
        movement.stop_movement_immediately()
    # Follow the footpath to the fence, then skirt the barrier on +Y only.
    host=next(a for a in actors if a.actor_has_tag('HouseInteractions'))
    boundary=next(c for c in host.get_components_by_class(u.BoxComponent) if c.get_name()=='SpawnBarrier')
    stop=boundary.get_world_location().x-boundary.get_scaled_box_extent().x-radius
    route=[(2550,150),(3498,150),(3498,y),(x-500,y),(x-270,y+137),
           (x-150,y+240),(x+150,y+240),(x+335,y+117),(cx+350,y+117),
           (stop-30,y+117)]
    for path in (route,route[::-1]):
        for target in path:yield from walk(target)
        if path is route:
            for _ in range(60):
                p.add_movement_input(u.Vector(1,0,0),1,True)
                yield
            assert abs(p.get_actor_location().x-stop)<2,p.get_actor_location()
            movement.stop_movement_immediately()
        u.log('WIN walked '+level+' '+str(p.get_actor_location()))
    # Both long edges and the expanded shoulder must stop the pawn.
    edge_mid=(drive_width(x-PASS_FLAT,1)+drive_width(x+PASS_FLAT,1))/2+12
    for at,side,offset,edge in [(x-805,-1,0,198),(x-805,1,0,198),(x,1,240,edge_mid)]:
        p.set_actor_location(u.Vector(at,y+offset,201),False,True)
        for _ in range(12):yield
        for _ in range(125):
            p.add_movement_input(u.Vector(0,side,0),1,True)
            yield
        loc=p.get_actor_location()
        assert abs(side*(loc.y-y)+radius-edge)<3,loc
        u.log('WIN grass blocked '+str(loc))
        movement.stop_movement_immediately()
    # The other end of the barrier still meets solid grass.
    p.set_actor_location(u.Vector(x-250,y-150,201),False,True)
    for _ in range(115):
        p.add_movement_input(u.Vector(1,0,0),1,True)
        yield
    assert x-200<p.get_actor_location().x<x-75,p.get_actor_location()
    u.log('WIN opposite side blocked '+level)
    movement.disable_movement()
    for label,x,y,z,aim in [
            ('gate',3060,-670,197,(3420,-700,192)),
            ('yard',4390,-390,1890,(2860,200,145)),
            ('path',3100,0,260,(2260,60,173)),
            ('walk',2345,150,280,(3740,150,100)),
            ('exit',3150,150,197,(4190+SETBACK,150,130)),
            ('road',4185+SETBACK,-230,198,(4690+SETBACK,990,145)),
            ('return',5040+SETBACK,100,198,(2510,150,275)),
            ('overview',3790+SETBACK/2,-2150-SETBACK/2,2050+SETBACK/2,(3790+SETBACK/2,100,100))]:
        p.set_actor_location(u.Vector(x,y,z),False,True)
        for _ in range(22):
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),u.Vector(*aim)))
            yield
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
    u.log('YARD PLAY PASS '+level)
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





