"""Check upstairs lights and room coverage, then walk the corridor seams in PIE."""
import unreal, time, json, traceback, tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='CoverageGraybox' in unreal.SystemLibrary.get_command_line()
render='CoverageRender' in unreal.SystemLibrary.get_command_line()
screenshots=Path(tempfile.mkdtemp(prefix='RE01_CorridorTest_'))
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'walk_samples':0}
report['rendered']=render
report['screenshots']=[]
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assert editor.load_level('/Game/'+report['map'])
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    report['checks'].append({'name':name,'passed':bool(value)})
    assert value,name
def later(stage,seconds=.4):state.update(stage=stage,ready=time.monotonic()+seconds)
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (screenshots/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    unreal.log('UPSTAIRS '+str((report['map'],report['passed'],report['walk_samples'],report.get('error'),str(screenshots))))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def lit():return state['light'].is_visible() and not state['light'].get_editor_property('hidden_in_game') and state['light'].get_editor_property('intensity')>0 and state['control'].get_editor_property('is_flashlight_on')

def capture(player,name):
    if render:
        path=screenshots/(name+'.png')
        assert unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(path)),'Viewport capture failed'
        report['screenshots'].append(str(path))

def tick(dt):
    try:
        if time.monotonic()-state['start']>90:raise RuntimeError('Test timeout')
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
            state['control']=player.get_component_by_class(unreal.DarkAreaFlashlightComponent)
            state['control'].set_editor_property('log_transitions',True)
            state['light']=player.get_component_by_class(unreal.SpotLightComponent)
            state['movement']=player.get_component_by_class(unreal.CharacterMovementComponent)
            state['movement'].disable_movement()
            state['pickup']=next(a for a in actors if a.get_class().get_name()=='BP_FlashLight_C')
            areas=[a for a in actors if a.get_class().get_name()=='BP_DarkArea_C']
            check('One entrance corner fix',sum('FlashlightCoverage_2F_EntranceRightTurn' in [str(t) for t in a.tags] for a in areas)==1)
            lamps=[c for a in actors if a.get_class().get_name() in ('BP_Light_C','BP_Light1_C','BP_Light2_C','BP_Lamp_C')
                   for c in a.get_components_by_class(unreal.LightComponent) if c.get_world_location().z>=500]
            check('All upstairs fixtures off',bool(lamps) and not any(c.is_visible() for c in lamps))
            later(1)
        elif s==1:
            player.set_actor_location(unreal.Vector(200,-430,600),False,True);later(2)
        elif s==2:
            check('Corner covered before pickup',state['control'].get_editor_property('active_box_count')>0)
            check('Pickup remains required',not state['control'].get_editor_property('has_collected_flashlight') and not lit())
            capture(player,'before_pickup')
            pickup=state['pickup'].get_actor_location()
            player.set_actor_location(unreal.Vector(pickup.x+(0 if gray else 65),pickup.y+(-100 if gray else 95),298.15),False,True);later(12)
        elif s==12:
            pc=unreal.GameplayStatics.get_player_controller(world,0)
            camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
            pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,state['pickup'].get_actor_location()));later(13)
        elif s==13:
            unreal.MenuValidationLibrary.set_player_key(unreal.GameplayStatics.get_player_controller(world,0),'E',True);later(14,.08)
        elif s==14:
            unreal.MenuValidationLibrary.set_player_key(unreal.GameplayStatics.get_player_controller(world,0),'E',False);later(3,.4)
        elif s==3:
            check('Actual tabletop E interaction unlocks flashlight',state['control'].get_editor_property('has_collected_flashlight'))
            check('Pickup leaves switch off',not lit())
            state['control'].toggle_flashlight()
            player.set_actor_location(unreal.Vector(60,-180,600),False,True)
            state['movement'].set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            later(4)
        elif s==4:
            check('Existing entrance area stays lit',lit())
            state['targets']=[(60,-430),(300,-430),(60,-430),(60,-180)]
            state['waypoint']=0;state['walk_start']=time.monotonic();later(5,0)
        elif s==5:
            assert lit(),'Flashlight went off during corner traversal'
            assert state['control'].get_editor_property('active_box_count')>0,'No active Box during walk'
            report['walk_samples']+=1
            target=state['targets'][state['waypoint']];pos=player.get_actor_location()
            delta=unreal.Vector(target[0]-pos.x,target[1]-pos.y,0)
            if delta.length()<12:
                state['movement'].stop_movement_immediately()
                check('Reached walking waypoint '+str(state['waypoint']),True)
                if state['waypoint']==1:later(6,.6)
                else:
                    state['waypoint']+=1
                    if state['waypoint']==len(state['targets']):
                        if state.get('gallery'):later(7)
                        else:
                            # The south corridor and landing are separated by a wall.
                            # Start the second walk at the top of the stairs.
                            player.set_actor_location(unreal.Vector(560,-150,600),False,True)
                            state.update(gallery=True,targets=[(560,200),(560,750),(910,750)],waypoint=0,walk_start=time.monotonic())
                            later(5,.25)
            else:
                if time.monotonic()-state['walk_start']>20:raise RuntimeError('Walk blocked at '+str(pos.to_tuple()))
                unreal.GameplayStatics.get_player_controller(world,0).set_control_rotation(unreal.MathLibrary.find_look_at_rotation(pos,pos+delta))
                player.add_movement_input(delta.normal(),.3,False)
        elif s==6:
            check('Still lit while stopped beyond corner',lit())
            capture(player,'gallery_turn_lit' if state.get('gallery') else 'right_turn_lit')
            state['waypoint']+=1;later(5,0)
        elif s==7:
            check('Return through seam stays lit',lit())
            capture(player,'return_lit')
            state['movement'].disable_movement()
            player.set_actor_location(unreal.Vector(340,-430,600),False,True);later(8)
        elif s==8:
            check('Far end of dark corridor covered',lit())
            # Newly covered XY should not activate the downstairs floor.
            player.set_actor_location(unreal.Vector(200,-430,196),False,True)
            state['control'].refresh_flashlight()
            check('Exit preserves switch',lit() and not state['control'].get_editor_property('pending_turn_off'))
            later(9)
        elif s==9:
            check('Downstairs outside stays on',lit() and state['control'].get_editor_property('active_box_count')==0)
            capture(player,'outside_on')
            player.set_actor_location(unreal.Vector(510,200,600),False,True);later(10)
        elif s==10:
            check('Main staircase gallery now covered',lit() and state['control'].get_editor_property('active_box_count')>0)
            player.set_actor_location(unreal.Vector(-80,500,600),False,True);later(11)
        elif s==11:
            check('Original north dark hall still lights',lit())
            report['passed']=True;finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
