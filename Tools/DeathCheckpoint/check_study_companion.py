"""PIE visual and interaction check of the study decoration in each saved map."""
import unreal,time,json,tempfile,traceback
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='BoardGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[]}
shots=Path(tempfile.mkdtemp(prefix='RE01_StudyCompanion_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'stage':0,'ready':0,'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(name,value):
    report['checks'].append({'name':name,'passed':bool(value)});assert value,name
def step(n,delay=.5):state.update(stage=n,ready=time.monotonic()+delay)
def aim(target):
    state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),target))
def capture(name):
    p=shots/(name+'.png');check('capture '+name,unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p)));report['screenshots'].append(str(p))
def teleport(x,y):state['player'].set_actor_location(unreal.Vector(x,y,598.15),False,True)
def mesh(actor):return next(c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
def key_target():
    # Aim at exposed brass on the bow; the user's board-mounted key has strips
    # crossing the shaft at the mesh origin.
    return unreal.MathLibrary.transform_location(mesh(state['key_actor']).get_world_transform(),unreal.Vector(-9,4,0))
def opened():return mesh(state['door']).get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION
def key(down):unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',down)
def finish():
    if 'pc' in state:key(False)
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/StudyWhiteboard/companion_check_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>80:raise RuntimeError('Study check timed out')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            original=[a for a in actors if a.get_class().get_name()=='BP_StudyWhiteboard_C']
            companion=[a for a in actors if a.get_class().get_name()=='BP_StudyPaperBoard_C']
            check('Exactly one original and one new whiteboard',len(original)==len(companion)==1)
            check('Original board has no password and keeps diagonal placement',not str(original[0].get_component_by_class(unreal.TextRenderComponent).text) and (original[0].get_actor_location()-unreal.Vector(722,1250,500)).length()<.1 and original[0].get_actor_forward_vector().y<-.13)
            check('Chess print is visible',any(p.static_mesh and p.static_mesh.get_name()=='SM_WhiteboardChessNotes' and p.is_visible() for p in original[0].get_components_by_class(unreal.StaticMeshComponent)))
            check('Paper board has no duplicate password',not str(companion[0].get_component_by_class(unreal.TextRenderComponent).text))
            for board in original+companion:
                parts=board.get_components_by_class(unreal.StaticMeshComponent)
                check(board.get_class().get_name()+' four caster wheels',sum(p.get_name().startswith('CasterWheel') for p in parts)==4)
            check('Full paper mesh is visible',any(p.static_mesh and p.static_mesh.get_name()=='SM_WhiteboardFullPaper' and p.is_visible() for p in companion[0].get_components_by_class(unreal.StaticMeshComponent)))
            door=next(a for a in actors if a.get_name()=='BP_Door_OneSide_C_7')
            expected='M_PrototypeGrid'
            check('Study door uses its original panel material in PIE',mesh(door).get_material(0).get_name()==expected)
            check('Both keys remain',len([a for a in actors if a.get_class().get_name()=='BP_Key_C'])==2)
            state.update(player=player,door=door,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),movement=player.get_component_by_class(unreal.CharacterMovementComponent),key_actor=next(a for a in actors if a.get_name()=='BP_Key_C_2'))
            state['movement'].disable_movement();teleport(380,1000)
            unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages');step(1)
        elif s==1:aim(unreal.Vector(640,1330,650));step(2,2)
        elif s==2:capture('both_whiteboards');teleport(680,1100);step(3)
        elif s==3:aim(unreal.Vector(520,1364,655));step(4,1.5)
        elif s==4:capture('paper_board');teleport(560,1046);step(5)
        elif s==5:aim(unreal.Vector(818,1046,640));step(6,1.5)
        elif s==6:capture('wall_material_door');teleport(723,1046);step(7)
        elif s==7:key(True);step(8,.12)
        elif s==8:key(False);step(9,.8)
        elif s==9:
            check('Single-sided door still refuses study-side E',not opened());teleport(930,1046);step(10)
        elif s==10:aim(unreal.Vector(818,1046,640));key(True);step(11,.12)
        elif s==11:key(False);step(12,1)
        elif s==12:
            check('Single-sided door still opens from allowed side',opened())
            state['movement'].set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            route=[(650,1046),(664,1240),(665,1280),(664,1240),(680,1100)]
            # Use the key's saved location: the art map can have a user-placed
            # wall/board key, whereas the Graybox still uses the tabletop position.
            route += [(664,1240)] if state['key_actor'].get_actor_location().x>650 else [(370,1100),(370,1190)]
            state.update(route=route,waypoint=0,walk_start=now);step(13,0)
        elif s==13:
            if now-state['walk_start']>25:raise RuntimeError('Study route blocked at '+str(player.get_actor_location().to_tuple()))
            x,y=state['route'][state['waypoint']];pos=player.get_actor_location();delta=unreal.Vector(x-pos.x,y-pos.y,0)
            if delta.length()<12:
                state['movement'].stop_movement_immediately();state['waypoint']+=1
                if state['waypoint']==len(state['route']):
                    check('Walk through door, approach boards, return and reach key',True);aim(key_target());state['aim_retries']=0;step(14)
            else:player.add_movement_input(delta.normal(),.5,False)
        elif s==14:
            visible=state['key_actor'].get_component_by_class(unreal.TextRenderComponent).is_visible()
            if not visible and state['aim_retries']<8:
                aim(key_target());state['aim_retries']+=1;step(14,.2);return
            if not visible:
                capture('key_pickup_check')
                cam=state['camera'].get_camera_location();target=mesh(state['key_actor']).get_world_location()
                forward=unreal.MathLibrary.get_forward_vector(state['camera'].get_camera_rotation())
                hit=unreal.SystemLibrary.line_trace_single(world,cam,cam+forward*150,unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[player],unreal.DrawDebugTrace.NONE,True)
                report['key_debug']={'player':player.get_actor_location().to_tuple(),'camera':cam.to_tuple(),'mesh':target.to_tuple(),'distance':(target-cam).length(),'trace':str(hit.to_tuple()) if hit else None}
            check('Study key still reachable and shows E prompt',visible);key(True);step(15,.12)
        elif s==15:key(False);step(16,.5)
        elif s==16:
            check('Study key still collects with E',not any(a.get_name()=='BP_Key_C_2' for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)))
            report['passed']=True;finish()
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
