"""Exercise exploration, per-room door access, and persistence using real saved BPs in PIE.
Test teleports and unlock calls affect disposable PIE actors only; no assets are saved.
"""
import json, time, traceback
from pathlib import Path
import unreal

result={'checks':[]}
state={'stage':0,'start':time.monotonic()}
report=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()))/'MapAuthoring/exploration_pie_results.json'
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
auto_run='MapExplorationAutoTest' in unreal.SystemLibrary.get_command_line()
if auto_run: unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    result['checks'].append({'name':name,'passed':bool(value)})
    if not value: raise AssertionError(name)

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    report.write_text(json.dumps(result,indent=2),encoding='utf-8')
    unreal.log('MAP_EXPLORATION_TEST '+json.dumps(result))
    if auto_run:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

def known(): return {i for i,r in state['rooms'].items() if r.get_editor_property('bDiscovered')}
def show():
    state['input'].call_method('ToggleMap')
    state['widget']=state['input'].get_editor_property('MapWidget')
    return state['widget']
def close(): state['widget'].call_method('CloseMap')
def panel(rid): return state['widget'].get_editor_property('RoomPanel_'+str(rid))
def marker(side): return state['widget'].get_editor_property('DoorMarker_%02d'%side.get_editor_property('DisplayIndex'))
def visible(w): return w.get_visibility()!=unreal.SlateVisibility.HIDDEN
def sides(door,room=None):
    return [s for s in state['sides'] if s.get_editor_property('DoorActor').get_name()==door and (room is None or s.get_editor_property('Room').get_editor_property('RoomId')==room)]
def green(s):
    c=marker(s).get_editor_property('brush_color')
    return c.g>c.r
def move(x,y,z): state['player'].set_actor_location(unreal.Vector(x,y,z+state['half']),False,True)
def next_stage(n): state.update(stage=n,since=time.monotonic(),since_game=unreal.GameplayStatics.get_time_seconds(state['world']))

def tick(dt):
    try:
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        stage=state['stage']
        if stage==0:
            if not world or not unreal.GameplayStatics.get_player_character(world,0):
                if time.monotonic()-state['start']>45: raise RuntimeError('PIE did not start')
                return
            player=unreal.GameplayStatics.get_player_character(world,0)
            menus=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.load_class(None,'/Game/UI/Menu/BP_MenuInput.BP_MenuInput_C'))
            if menus: menus[0].get_editor_property('MenuWidget').call_method('ResumeGame')
            room_class=unreal.load_class(None,'/Game/UI/Map/BP_MapRoom.BP_MapRoom_C')
            side_class=unreal.load_class(None,'/Game/UI/Map/BP_MapDoorSide.BP_MapDoorSide_C')
            input_class=unreal.load_class(None,'/Game/UI/Map/BP_FullMapInput.BP_FullMapInput_C')
            state.update(world=world,player=player,half=player.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height(),
                         rooms={r.get_editor_property('RoomId'):r for r in unreal.GameplayStatics.get_all_actors_of_class(world,room_class)},
                         sides=unreal.GameplayStatics.get_all_actors_of_class(world,side_class),
                         input=unreal.GameplayStatics.get_all_actors_of_class(world,input_class)[0])
            result['loaded_room_ids']=sorted(state['rooms'])
            check('21 room regions loaded',len(state['rooms'])==21)
            # The former 204/210 door is an open passage. Later indices still
            # address their original widgets in WBP_FullMap.
            indices=sorted(s.get_editor_property('DisplayIndex') for s in state['sides'])
            check('Only active door slots loaded',indices==[i for i in range(50) if i not in (5,6)])
            check('All door references valid',all(unreal.SystemLibrary.is_valid(s.get_editor_property('DoorActor')) for s in state['sides']))
            check('Fresh game has no explored rooms',not known())
            w=show()
            check('Map still pauses game',unreal.GameplayStatics.is_game_paused(world))
            check('All rooms and walls initially hidden',all(not visible(panel(i)) for i in state['rooms']))
            check('All doors initially hidden',all(not visible(marker(s)) for s in state['sides']))
            w.call_method('ShowSecondFloor')
            check('Switching to unvisited second floor reveals nothing',not known() and all(not visible(panel(i)) for i in state['rooms']))
            close(); move(320,1080,202); next_stage(1)
        elif unreal.GameplayStatics.get_time_seconds(world)-state['since_game']<.15:
            if time.monotonic()-state['since']>30: raise RuntimeError('Game time did not advance for room tick')
            return
        elif stage==1:
            check('Walking into room 101 discovers it while map is closed',known()=={101})
            w=show()
            check('Only room 101 drawn',visible(panel(101)) and all(not visible(panel(i)) for i in state['rooms'] if i!=101))
            normal=sides('BP_Door_C_3',101)[0]
            check('Normal door green from discovered room',visible(marker(normal)) and green(normal))
            one=sides('BP_Door_OneSide_C_1',101)[0]
            check('Allowed side of one-sided door is green before unlocking',green(one))
            check('Undiscovered opposite side of door is hidden',not visible(marker(sides('BP_Door_OneSide_C_1',104)[0])))
            close(); move(150,200,202); next_stage(2)
        elif stage==2:
            check('Entering second room preserves first room',known()=={101,104})
            show(); blocked=sides('BP_Door_OneSide_C_1',104)[0]
            check('One-sided door red from blocked room',visible(marker(blocked)) and not green(blocked))
            check('Asymmetric ordinary trigger door remains red from inaccessible side',not green(sides('BP_Door2_C_1',104)[0]))
            close(); move(151,755,202); next_stage(3)
        elif stage==3:
            blocked=sides('BP_Door_OneSide_C_1',104)[0]
            door=blocked.get_editor_property('DoorActor')
            check('Actual allowed-side overlap unlocks the original one-sided door',door.get_editor_property('othersideopened?'))
            show()
            check('Both discovered sides turn green after one-sided unlock',all(green(s) for s in sides('BP_Door_OneSide_C_1')))
            close(); move(1300,450,202); next_stage(4)
        elif stage==4:
            check('Main room discovery adds only room 103',known()=={101,103,104})
            show(); keyside=sides('BP_Door_WithKey_C_7',103)[0]
            check('Locked key door is red',visible(marker(keyside)) and not green(keyside))
            door=keyside.get_editor_property('DoorActor'); key=door.get_editor_property('DoorIndex')
            door.call_method('Unlock',args=(key+999,))
            state['widget'].call_method('RefreshExploration')
            check('Wrong key leaves door red',not green(keyside))
            door.call_method('Unlock',args=(key,))
            state['widget'].call_method('RefreshExploration')
            check('Correct original Unlock event turns door green',door.get_editor_property('Unlocked?') and green(keyside))
            check('Unlocking does not reveal the room behind the door',102 not in known() and not visible(panel(102)))
            close(); move(440,1180,502); next_stage(5)
        elif stage==5:
            check('Entering upstairs room adds only room 201',known()=={101,103,104,201})
            w=show()
            check('Second floor still auto-selects',w.get_editor_property('FloorSwitcher').get_active_widget_index()==1)
            check('Only visited upstairs room is visible',visible(panel(201)) and all(not visible(panel(i)) for i in state['rooms'] if i>=200 and i!=201))
            w.call_method('ShowFirstFloor')
            check('First floor exploration survives floor switching',all(visible(panel(i)) for i in [101,103,104]))
            check('Map viewing does not explore rooms',known()=={101,103,104,201})
            close(); show()
            check('Repeated map opening preserves explored rooms',known()=={101,103,104,201} and visible(panel(201)))
            close()
            check('Closing map resumes game',not unreal.GameplayStatics.is_game_paused(world))
            result['passed']=True; finish()
    except Exception:
        result['passed']=False; result['error']=traceback.format_exc(); finish()

handle=unreal.register_slate_post_tick_callback(tick)
if not editor.is_in_play_in_editor(): editor.editor_request_begin_play()
