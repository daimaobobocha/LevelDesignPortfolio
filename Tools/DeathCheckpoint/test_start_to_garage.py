"""Fresh PIE progression: normal movement and player E input, no teleports/unlock calls."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='ProgressionGraybox' in unreal.SystemLibrary.get_command_line()
garage_key_xy=(1720,1350)
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','events':[],'teleports':0,'forced_unlocks':0}
out=root/'Saved/ProgressionTest';out.mkdir(exist_ok=True)
shots=Path(tempfile.mkdtemp(prefix='RE01_GaragePlaytest_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'start':time.monotonic(),'ready':0,'index':0,'initialized':False,'action_start':0,'sub':0}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
route=[]
def walk(x,y,label=''):route.append(('walk',x,y,label))
def door(name,label):route.append(('door',name,label))
def pickup(name,label):route.append(('pickup',name,label))
walk(-430,250,'Outside approach');walk(-110,240,'Entrance steps');door('BP_Door2_C_1','Front entrance')
walk(150,240);walk(160,450);door('BP_Door_C_2','Hall to side room')
walk(440,450);walk(440,150);walk(510,150);door('BP_Door_C_4','Side room to atrium')
walk(770,150);walk(770,1250);door('BP_Door_C_3','Flashlight room')
walk(480,1250);walk(400,1310);route.append(('aim_key','BP_FlashLight_C_1','Flashlight collected from tabletop with E'))
walk(500,1250);door('BP_Door_C_3','Leave flashlight room');walk(770,1250);walk(800,450)
walk(1300,450);walk(1300,-150);walk(1230,-150);walk(650,-150,'Climb main stairs');walk(510,-130);walk(470,-130)
door('BP_Door_C_1','Enter upstairs dark corridor');walk(240,-130);walk(0,-130);walk(-80,0)
walk(-80,1350,'Traverse upstairs dark hall');walk(-56,1380);door('BP_Door_C_9','Dark hall to balcony')
walk(-56,1560);walk(700,1586);door('BP_Door_C_8','Balcony to upstairs room')
walk(1000,1586);walk(1000,1046);walk(930,1046);door('BP_Door_OneSide_C_7','Allowed side into key room')
walk(650,1046);walk(370,1190);route.append(('aim_key','BP_Key_C_2','Upstairs key 1 collected with E'))
walk(370,1150);walk(150,1150);door('BP_Door_OneSide_C_3','Key room exit from allowed side')
walk(-80,1150);walk(-80,0);walk(0,-130);walk(240,-130);door('BP_Door_C_1','Leave dark corridor')
walk(510,-130);walk(650,-150);walk(1230,-150,'Descend main stairs');walk(1750,-150,'Approach aisle between sofa and sideboard');walk(1750,700);walk(1850,770)
door('BP_Door_WithKey_C_7','Key 1 opens downstairs locked room');walk(1850,1050)
walk(1830,1350,'Approach key from accessible side of cabinet')
route.append(('aim_key','BP_Key_C_1','Garage key 2 collected with E from beside cabinet'))
walk(1850,1050);walk(1850,980);door('BP_Door_WithKey_C_7','Exit downstairs key room')
walk(1750,700);walk(1750,-150);walk(1850,-150);door('BP_Door_WithKey_C_1','Open garage entrance')
walk(1850,-460,'Enter garage');route.append(('finish',))

def log(event,**extra):
    report['events'].append(dict(step=state['index'],event=event,position=state['player'].get_actor_location().to_tuple(),**extra))
    (out/('progress_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    unreal.log('PROGRESSION '+event+' step='+str(state['index']))
def capture(name):
    path=shots/(name+'.png')
    if unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(path)):report.setdefault('screenshots',[]).append(str(path))
def finish():
    unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False) if 'pc' in state else None
    unreal.unregister_slate_post_tick_callback(handle)
    (out/('result_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def next_step():
    state.update(index=state['index']+1,sub=0,action_start=time.monotonic(),ready=time.monotonic()+.12)
def mesh(actor):return next(c for c in actor.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()==('Sphere' if actor.get_class().get_name()=='BP_FlashLight_C' else 'Cube'))
def door_open(actor):return mesh(actor).get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION

def tick(dt):
    try:
        now=time.monotonic()
        if now-state['start']>420:raise RuntimeError('Progression timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        if not state['initialized']:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),actors={a.get_name():a for a in actors},movement=player.get_component_by_class(unreal.CharacterMovementComponent),initialized=True)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget')
            assert menu.is_in_viewport() and unreal.GameplayStatics.is_game_paused(world)
            capture('start_menu');unreal.MenuValidationLibrary.dispatch_widget_key(menu,'Enter')
            state.update(action_start=now,ready=now+.5)
            log('Started fresh game');return
        assert player.get_editor_property('Current HP')>0,'Player died during route'
        action=route[state['index']];kind=action[0];pos=player.get_actor_location()
        if kind=='walk':
            delta=unreal.Vector(action[1]-pos.x,action[2]-pos.y,0)
            if delta.length()<15:
                state['movement'].stop_movement_immediately();log(action[3] or 'Waypoint');next_step();return
            state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(pos,pos+delta))
            player.add_movement_input(delta.normal(),.8,False)
            if now-state['action_start']>12:
                report['blocked_action']=list(action)
                report['blocked_state']={'paused':unreal.GameplayStatics.is_game_paused(world),'movement_mode':str(state['movement'].movement_mode),'keys_remaining':[a.get_name() for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor) if a.get_class().get_name()=='BP_Key_C'],'garage_unlocked':state['actors']['BP_Door_WithKey_C_1'].get_editor_property('Unlocked?')}
                capture('blocked_walk');raise RuntimeError('Movement blocked at '+str(pos.to_tuple()))
        elif kind=='door':
            actor=state['actors'][action[1]]
            if state['sub']==0:
                if door_open(actor):log(action[2]+' (already open)');next_step();return
                target=mesh(actor).get_world_location();camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,target))
                texts=actor.get_components_by_class(unreal.TextRenderComponent)
                log('Attempt '+action[2],prompt=[str(t.text) for t in texts if t.is_visible()],distance=player.get_distance_to(actor))
                unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state.update(sub=1,ready=now+.1)
            elif state['sub']==1:
                unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);state.update(sub=2,ready=now+.8)
            else:
                opened=door_open(actor)
                log(action[2],opened=opened,prompt=[str(t.text) for t in actor.get_components_by_class(unreal.TextRenderComponent)])
                capture('door_'+action[1]+'_'+str(state['index']))
                assert opened,'E did not open '+action[1]
                next_step()
        elif kind=='pickup':
            actor=state['actors'][action[1]]
            if state['sub']==0:state.update(sub=1,ready=now+.5)
            else:
                collected=not any(a.get_name()==action[1] for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor))
                log(action[2],collected=collected)
                capture(action[1]+'_pickup')
                assert collected,'Contact did not collect '+action[1]
                next_step()
        elif kind=='aim_key':
            actor=state['actors'][action[1]]
            if state['sub']==0:
                camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,mesh(actor).get_world_location()));state.update(sub=1,ready=now+.3,aim_retries=0)
            elif state['sub']==1:
                visible=actor.get_component_by_class(unreal.TextRenderComponent).is_visible()
                # Camera position shifts as the first-person rig rotates. Refine
                # aim from its settled position when targeting a thin pickup.
                if not visible and state['aim_retries']<8:
                    camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                    state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,mesh(actor).get_world_location()))
                    state.update(aim_retries=state['aim_retries']+1,ready=now+.15);return
                log('Key press E prompt',key=action[1],visible=visible);capture('key_prompt_'+action[1])
                assert visible,'Key prompt must be visible from accessible approach'
                unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state.update(sub=2,ready=now+.1)
            elif state['sub']==2:
                unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);state.update(sub=3,ready=now+.5)
            else:
                collected=not any(a.get_name()==action[1] for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor))
                log(action[2],collected=collected)
                assert collected,'E did not collect '+action[1]
                next_step()
        else:
            assert 940<pos.x<1960 and -1100<pos.y<-300,'Not inside garage'
            report['passed']=True;log('Reached garage through normal route');capture('inside_garage');finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
