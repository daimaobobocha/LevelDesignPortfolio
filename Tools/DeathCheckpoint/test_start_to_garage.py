"""Fresh PIE progression: normal movement and player E input, no teleports/unlock calls."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
gray='ProgressionGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','events':[],'teleports':0,'forced_unlocks':0}

shots=Path(tempfile.mkdtemp(prefix='RE01_GaragePlaytest_'))
out=shots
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
walk(480,1250);route.append(('aim_key','BP_FlashLight_C_1','Flashlight collected from tabletop with E'))
walk(500,1250);door('BP_Door_C_3','Leave flashlight room');walk(770,1250);walk(800,450)
walk(1300,450);walk(1300,-150);walk(1230,-150);walk(930,-150);walk(650,-150,'Climb main stairs');walk(510,-130);walk(470,-130)
door('BP_Door_C_1','Enter upstairs dark corridor');walk(240,-130);walk(0,-130);walk(-80,0)
walk(-80,1350,'Traverse upstairs dark hall');walk(-56,1380);door('BP_Door_C_9','Dark hall to balcony')
walk(-56,1560);walk(700,1586);door('BP_Door_C_8','Balcony to upstairs room')
walk(1000,1586);walk(1000,1046);walk(930,1046);door('BP_Door_OneSide_C_7','Allowed side into key room')
walk(650,1046);walk(680,1100);walk(680,1280);route.append(('aim_key','BP_Key_C_2','Upstairs key 1 collected with E'))
walk(680,1100);walk(370,1150);walk(150,1150);door('BP_Door_OneSide_C_3','Key room exit from allowed side')
walk(-80,1150);walk(-80,0);walk(0,-130);walk(240,-130);door('BP_Door_C_1','Leave dark corridor')
walk(510,-130);walk(650,-150);walk(1230,-150,'Descend main stairs');walk(1750,-150,'Approach aisle between sofa and sideboard');walk(1750,700);walk(1850,770)
door('BP_Door_WithKey_C_7','Key 1 opens downstairs locked room');walk(1850,1050)
walk(1850,980);door('BP_Door_WithKey_C_7','Exit downstairs key room')
walk(1750,700);walk(1740,410);route.append(('safe',))
walk(1780,410);route.append(('aim_key','BP_Key_C_1','Garage key collected from safe'))
walk(1750,410);walk(1750,-150);walk(1850,-150);door('BP_Door_WithKey_C_1','Open garage entrance')
walk(1850,-460,'Enter garage');route.append(('finish',))

# Stop briefly after each first visit to let the room overlap update.
stops={(150,240):'01_entry',(440,450):'02_bath',(770,150):'03_hall',(480,1250):'04_flashlight',
       (930,-150):'05_stairs',(680,1280):'06_upstairs',(1850,1050):'07_study_key_room',(1850,-460):'08_garage'}
expected_first_floor = set()
first_visits = dict(zip(stops.values(), (104,105,103,101,110,None,102,108)))
for index in reversed(range(len(route))):
    action=route[index]
    if action[0]=='walk' and action[1:3] in stops and not any(a[:3]==action[:3] for a in route[:index]):
        route.insert(index+1,('map',stops[action[1:3]]))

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
        if now-state['start']>480:raise RuntimeError('Progression timeout')
        if now<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        if not state['initialized']:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),actors={a.get_name():a for a in actors},movement=player.get_component_by_class(unreal.CharacterMovementComponent),initialized=True)
            # Use each level's saved prop positions, never reposition a pickup.
            study=state['actors']['BP_Key_C_2']
            state['board_key']=study.get_actor_location().x>650
            if not state['board_key']:
                k=route.index(('map','06_upstairs'))
                route[k-1:k]=[('walk',370,1100,''),('walk',370,1190,'')]
                k=route.index(('map','06_upstairs'))
                if route[k+2][:3]==('walk',680,1100):del route[k+2]
            flashlight=mesh(state['actors']['BP_FlashLight_C_1']).get_world_location()
            k=route.index(('map','04_flashlight'))+1
            if flashlight.y<1000:
                route[k:k]=[('walk',500,900,''),('walk',365,865,'')]
                route[k+3:k+3]=[('walk',500,900,'')]
            else:
                route.insert(k,('walk',400,1310,''))
            secret=state['actors']['BP_Door1_C_1']
            assert not door_open(secret) and not secret.get_component_by_class(unreal.BoxComponent).get_editor_property('generate_overlap_events')
            assert not any(t.is_visible() and not t.get_editor_property('hidden_in_game') for t in secret.get_components_by_class(unreal.TextRenderComponent))
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget')
            assert menu.is_in_viewport() and unreal.GameplayStatics.is_game_paused(world)
            capture('start_menu');unreal.MenuValidationLibrary.dispatch_widget_key(menu,'Enter')
            state.update(action_start=now,ready=now+.5)
            log('Started fresh game');return
        assert player.get_editor_property('Current HP')>0,'Player died during route'
        action=route[state['index']];kind=action[0];pos=player.get_actor_location()
        if kind=='map':
            if state['sub']==0:
                state.update(ready=now+.4,sub=1)
            elif state['sub']==1:
                m=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor) if a.get_class().get_name()=='BP_FullMapInput_C')
                m.call_method('ToggleMap')
                state.update(widget=m.get_editor_property('MapWidget'),ready=now+.5,sub=2)
            else:
                rooms=sorted(r.get_editor_property('RoomId') for r in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.load_class(None,'/Game/UI/Map/BP_MapRoom.BP_MapRoom_C')) if r.get_editor_property('bDiscovered'))
                assert state['widget'].is_in_viewport() and not {106,109}.intersection(rooms)
                entered=first_visits[action[1]]
                if entered is not None:
                    expected_first_floor.add(entered)
                assert {room for room in rooms if room<200} == expected_first_floor, rooms
                for name in ('RoomPanel_109','DoorMarker_00','DoorMarker_01'):
                    assert state['widget'].get_editor_property(name).get_render_opacity()==0,name
                capture(action[1]);log(action[1],rooms=rooms)
                state['widget'].call_method('CloseMap');next_step()
        elif kind=='safe':
            safe=next(a for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor) if a.get_class().get_name()=='BP_CodeSafe_C')
            if state['sub']==0:
                camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,safe.get_actor_location()+unreal.Vector(-25,0,23)))
                state.update(sub=1,ready=now+.65)
            elif state['sub']==1:
                unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',True);state.update(sub=2,ready=now+.15)
            elif state['sub']==2:
                unreal.MenuValidationLibrary.set_player_key(state['pc'],'E',False);state.update(sub=3,ready=now+.5)
            elif state['sub'] in (3,4):
                w=safe.get_editor_property('KeypadWidget')
                assert w and w.is_in_viewport()
                status=str(w.get_editor_property('StatusText').get_text())
                assert status==('Enter the 6-digit code' if state['sub']==3 else 'Incorrect code. Try again.'),status
                capture('english_safe' if state['sub']==3 else 'wrong_code')
                for k in (['One','Two','Three','Four'] if state['sub']==3 else ['Zero One Two Three Four Five Six Seven Eight Nine'.split()[int(d)] for d in safe.get_editor_property('CorrectCode')])+['Enter']:
                    unreal.MenuValidationLibrary.dispatch_widget_key(w,k)
                state.update(sub=state['sub']+1,ready=now+.7)
            else:
                assert safe.get_editor_property('bUnlocked')
                log('Safe opened');next_step()
        elif kind=='walk':
            delta=unreal.Vector(action[1]-pos.x,action[2]-pos.y,0)
            if delta.length()<15:
                state['movement'].stop_movement_immediately();log(action[3] or 'Waypoint');next_step();return
            state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(pos,pos+delta))
            player.add_movement_input(delta.normal(),min(.8,delta.length()/105),False)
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
            if state['sub']<=1:
                target=mesh(actor).get_world_location()
                if action[1]=='BP_Key_C_2' and state['board_key']:
                    target=unreal.MathLibrary.transform_location(mesh(actor).get_world_transform(),unreal.Vector(-9,4,0))
            if state['sub']==0:
                camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,target));state.update(sub=1,ready=now+.3,aim_retries=0)
            elif state['sub']==1:
                visible=actor.get_component_by_class(unreal.TextRenderComponent).is_visible()
                # Camera position shifts as the first-person rig rotates. Refine
                # aim from its settled position when targeting a thin pickup.
                if not visible and state['aim_retries']<12:
                    camera=unreal.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
                    state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera,target))
                    state.update(aim_retries=state['aim_retries']+1,ready=now+.15);return
                log('Key press E prompt',key=action[1],visible=visible);capture('key_prompt_'+action[1])
                if not visible and 'FlashLight' in action[1]:
                    log('Optional flashlight unavailable');next_step();return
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
            report['garage_to_107_unlocked']=state['actors']['BP_Door_WithKey_C_3'].get_editor_property('Unlocked?')
            assert not door_open(state['actors']['BP_Door1_C_1'])
            report['passed']=True;log('Reached garage through normal route');capture('inside_garage');finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
