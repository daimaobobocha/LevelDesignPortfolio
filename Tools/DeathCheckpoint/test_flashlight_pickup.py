import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='FlashlightGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[],'screenshots':[]}
shots=Path(tempfile.mkdtemp(prefix='RE01_TableFlashlight_'))
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):report['checks'].append({'name':n,'passed':bool(v)});assert v,n
def step(s,d=.35):state.update(stage=s,ready=time.monotonic()+d)
def capture(name):
    p=shots/(name+'.png')
    if unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p)):report['screenshots'].append(str(p))
def aim():state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),state['body'].get_world_location()))
def press(s):unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state.update(release=s,ready=time.monotonic()+.08)
def owned():return state['control'].get_editor_property('has_collected_flashlight')
def lit():return state['hand'].is_visible() and not state['hand'].hidden_in_game
def finish():
    if 'pc' in state:unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False)
    unreal.unregister_slate_post_tick_callback(handle)
    (shots/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    unreal.log('CHECK pickup '+str((report['map'],report.get('passed'),report.get('error'),str(shots))))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>100:raise RuntimeError('Flashlight test timeout')
        if now<state['ready']:return
        if 'release' in state:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);step(state.pop('release'));return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            pickup=next(a for a in actors if a.get_class().get_name()=='BP_FlashLight_C')
            state.update(player=player,pickup=pickup,name=pickup.get_name(),pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0),control=player.get_component_by_class(unreal.DarkAreaFlashlightComponent),body=next(c for c in pickup.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Sphere'),text=pickup.get_component_by_class(unreal.TextRenderComponent))
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            state['control'].set_editor_property('log_transitions',True)
            state['stand']=unreal.Vector(400,1310,298.15) if pickup.get_actor_location().y>1000 else unreal.Vector(365,865,298.15)
            spot=pickup.get_component_by_class(unreal.SpotLightComponent)
            # Changing a PIE editor property can reconstruct the character's Blueprint components.
            hand=state['hand']=player.get_component_by_class(unreal.SpotLightComponent)
            check('Pickup matches hand beam',all(getattr(spot,k)==getattr(hand,k) for k in ('intensity','inner_cone_angle','outer_cone_angle','attenuation_radius'))
                  and all(getattr(spot.light_color,k)==getattr(hand.light_color,k) for k in 'rgb'))
            check('Custom flashlight mesh replaces sphere',state['body'].static_mesh.get_name()=='SM_Flashlight')
            check('Pickup has visible beam mesh',any(c.get_name()=='PickupLightBeam' and c.is_visible() for c in pickup.get_components_by_class(unreal.StaticMeshComponent)))
            check('Pickup has working spotlight',pickup.get_component_by_class(unreal.SpotLightComponent).is_visible() and pickup.get_component_by_class(unreal.SpotLightComponent).intensity>0)
            check('Placed on tabletop',abs(pickup.get_actor_location().z-309.6)<.1)
            player.set_actor_location(unreal.Vector(-80,500,600),False,True);step(1)
        elif s==1:
            check('Dark area stays unlit before collection',state['control'].active_box_count>0 and not owned() and not lit())
            player.set_actor_location(state['stand'],False,True);step(2)
        elif s==2:aim();step(3,.8)
        elif s==3:
            check('Within 1.5m aimed prompt visible',state['text'].is_visible());capture('tabletop_before_pickup')
            check('Aiming alone does not collect',not owned())
            state['pc'].set_control_rotation(unreal.Rotator(pitch=0,yaw=-90,roll=0));step(4)
        elif s==4:
            check('Looking away hides prompt',not state['text'].is_visible());press(5)
        elif s==5:
            check('E looking away does not collect',not owned());player.set_actor_location(unreal.Vector(400,1180,298.15),False,True);step(6)
        elif s==6:aim();step(7)
        elif s==7:
            check('Beyond extended reach hides prompt',not state['text'].is_visible());press(8)
        elif s==8:
            check('E out of range does not collect',not owned());player.set_actor_location(state['body'].get_world_location(),False,True);step(9)
        elif s==9:
            check('Touch does not auto-collect',not owned());player.set_actor_location(state['stand'],False,True);step(10)
        elif s==10:aim();step(11)
        elif s==11:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);step(12,.08)
        elif s==12:
            check('Interaction hides prompt immediately',not state['text'].is_visible())
            check('Ownership waits for pickup delay',not owned())
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);step(13,.3)
        elif s==13:
            check('E pickup unlocks flashlight',owned())
            check('Model and pickup light removed together',not any(a.get_name()==state['name'] for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)))
            capture('tabletop_after_pickup')
            player.set_actor_location(unreal.Vector(-80,500,600),False,True);step(14)
        elif s==14:
            check('Dark area requires the switch',not lit())
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'Q',True);step(17,.1)
        elif s==17:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'Q',False)
            check('Q switches existing light on',lit())
            player.set_actor_location(unreal.Vector(200,-430,600),False,True);step(15)
        elif s==15:
            check('Upstairs right-turn dark corridor stays lit',lit());capture('dark_corridor_after_pickup')
            player.set_actor_location(unreal.Vector(1300,450,298.15),False,True);state['control'].refresh_flashlight()
            check('Leaving darkness keeps manual setting',lit() and not state['control'].pending_turn_off);step(16)
        elif s==16:
            check('Still on outside',lit())
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'Q',True);step(18,.1)
        elif s==18:
            unreal.MenuValidationLibrary.set_player_key(state['pc'],'Q',False)
            check('Q switches light off',not lit());report['passed']=True;finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
