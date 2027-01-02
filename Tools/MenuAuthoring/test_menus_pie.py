"""Exercise saved Blueprint menus in disposable PIE; no authored assets are saved.
Use -MenuAutoTest -ExecutePythonScript=".../test_menus_pie.py" to run unattended.
"""
import json, time, traceback
from pathlib import Path
import unreal

editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
report=root/'Saved/MenuAuthoring/menu_pie_results.json'
result={'checks':[]}
state={'stage':0,'since':time.monotonic()}
auto_run='MenuAutoTest' in unreal.SystemLibrary.get_command_line()
if auto_run: unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    result['checks'].append({'name':name,'passed':bool(value)})
    if not value: raise AssertionError(name)

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    if editor.is_in_play_in_editor(): editor.editor_request_end_play()
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    unreal.log('GAME_MENU_TEST '+json.dumps(result))
    if auto_run:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

def menu(): return state['input'].get_editor_property('MenuWidget')
def visible(w): return w is not None and w.is_in_viewport()
def clock(): return unreal.GameplayStatics.get_time_seconds(state['world'])
def next_stage(n): state.update(stage=n,since=time.monotonic(),game_time=clock())
def paused(): return unreal.GameplayStatics.is_game_paused(state['world'])
def map_widget(): return state['map_input'].get_editor_property('MapWidget')

def tick(dt):
    try:
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        stage=state['stage']
        if stage==0:
            player=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not player:
                if time.monotonic()-state['since']>45: raise RuntimeError('PIE did not start')
                return
            menu_class=unreal.load_class(None,'/Game/UI/Menu/BP_MenuInput.BP_MenuInput_C')
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,menu_class)
            map_class=unreal.load_class(None,'/Game/UI/Map/BP_FullMapInput.BP_FullMapInput_C')
            state.update(world=world,player=player,input=actors[0],pc=unreal.GameplayStatics.get_player_controller(world,0),
                         map_input=unreal.GameplayStatics.get_all_actors_of_class(world,map_class)[0])
            check('Exactly one menu controller placed',len(actors)==1)
            check('Existing shooter character preserved',player.get_class().get_name()=='BP_ShooterCharacter_C')
            check('Start menu is visible on fresh Play',visible(menu()) and menu().get_editor_property('bStartMenu'))
            check('Start menu pauses gameplay',paused())
            check('Start menu shows mouse',state['pc'].get_editor_property('show_mouse_cursor'))
            check('Start menu has primary and quit buttons',menu().get_editor_property('PrimaryButton') is not None and menu().get_editor_property('QuitButton') is not None)
            check('Start button has English text',str(menu().get_editor_property('PrimaryButton_Label').get_text())=='Start Game')
            menu().call_method('HandlePauseShortcut')
            check('Pause keys cannot bypass the start menu',paused() and visible(menu()))
            state['map_input'].call_method('ToggleMap')
            check('Map cannot open over start menu',not visible(map_widget()))
            console_keys=[str(unreal.InputLibrary.key_get_display_name(k)) for k in unreal.InputSettings.get_input_settings().get_editor_property('console_keys')]
            result['console_keys']=console_keys
            check('Console moved away from pause key',console_keys==['F10'])
            next_stage(1)
        elif stage==1 and time.monotonic()-state['since']>.3:
            check('Game time frozen on start screen',abs(clock()-state['game_time'])<.001)
            menu().call_method('ResumeGame')
            check('Start action removes menu and unpauses',not visible(menu()) and not paused())
            check('Starting restores mouse capture mode',not state['pc'].get_editor_property('show_mouse_cursor'))
            next_stage(2)
        elif stage==2:
            if clock()-state['game_time']<.15:
                if time.monotonic()-state['since']>30: raise RuntimeError('Game time did not resume')
                return
            check('Gameplay time advances after start',clock()>state['game_time'])
            state['input'].call_method('TogglePause')
            check('Pause opens pause variant',visible(menu()) and not menu().get_editor_property('bStartMenu') and paused())
            check('Pause title and button updated',str(menu().get_editor_property('MenuTitle').get_text())=='Paused' and str(menu().get_editor_property('PrimaryButton_Label').get_text())=='Resume')
            state['map_input'].call_method('ToggleMap')
            check('Map cannot open over pause menu',not visible(map_widget()))
            next_stage(3)
        elif stage==3 and time.monotonic()-state['since']>.3:
            check('Game time frozen while paused',abs(clock()-state['game_time'])<.001)
            menu().call_method('HandlePauseShortcut')
            check('Pause shortcut resumes gameplay',not paused() and not visible(menu()))
            state['map_input'].call_method('ToggleMap')
            check('Map still opens and pauses after resume',paused() and visible(map_widget()))
            t=clock(); old_map=map_widget(); old_map.call_method('PauseFromMap')
            check('Map-to-pause removes map and shows pause menu',not visible(old_map) and visible(menu()) and not menu().get_editor_property('bStartMenu'))
            check('Map-to-pause keeps simulation stopped',paused() and abs(clock()-t)<.001)
            menu().call_method('ResumeGame')
            check('Resuming from map-to-pause restores gameplay',not paused() and not visible(menu()))
            state['map_input'].call_method('ToggleMap'); map_widget().call_method('CloseMap')
            check('M-style map closing still resumes',not paused() and not visible(map_widget()))
            for i in range(3):
                state['input'].call_method('TogglePause')
                check(f'Reopen pause {i+1}',paused() and visible(menu()))
                state['input'].call_method('TogglePause')
                check(f'Resume pause {i+1}',not paused() and not visible(menu()))
            unreal.GameplayStatics.set_game_paused(world,True)
            state['input'].call_method('TogglePause')
            check('Another system pause is preserved',paused() and not visible(menu()))
            unreal.GameplayStatics.set_game_paused(world,False)
            state['input'].call_method('TogglePause')
            next_stage(4)
            menu().call_method('QuitGame')
        elif stage==4:
            if not editor.is_in_play_in_editor():
                check('Quit button action ends PIE without closing editor',True)
                result['passed']=True; finish()
            elif time.monotonic()-state['since']>10:
                raise RuntimeError('QuitGame did not end PIE')
    except Exception:
        result['passed']=False; result['error']=traceback.format_exc(); finish()

handle=unreal.register_slate_post_tick_callback(tick)
if not editor.is_in_play_in_editor(): editor.editor_request_begin_play()
