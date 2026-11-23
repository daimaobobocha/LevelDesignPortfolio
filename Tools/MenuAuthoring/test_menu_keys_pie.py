"""Exercise actual compiled OnKeyDown events without OS input or user focus changes.
Requires the editor-only authoring plugin. Add -MenuRenderTest without NullRHI
to also export the real UMG start and pause widgets to PNG for visual inspection.
"""
import json,time,traceback
from pathlib import Path
import unreal

root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
render='MenuRenderTest' in unreal.SystemLibrary.get_command_line()
report=root/'Saved/MenuAuthoring/menu_key_results.json'
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
result={'checks':[]}; started=time.monotonic()
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    result['checks'].append({'name':name,'passed':bool(value)})
    if not value: raise AssertionError(name)

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if not world or not unreal.GameplayStatics.get_player_character(world,0):
            if time.monotonic()-started>45: raise RuntimeError('PIE did not start')
            return
        lib=unreal.MenuValidationLibrary
        cls=unreal.load_class(None,'/Game/UI/Menu/BP_MenuInput.BP_MenuInput_C')
        controller=unreal.GameplayStatics.get_all_actors_of_class(world,cls)[0]
        get_menu=lambda:controller.get_editor_property('MenuWidget')
        paused=lambda:unreal.GameplayStatics.is_game_paused(world)
        key=lambda w,k,repeat=False:lib.dispatch_widget_key(w,k,repeat)
        shortcut=lib.get_pie_stop_shortcut(); result['pie_stop_shortcut']=shortcut
        check('Editor stop shortcut is Shift+Esc, not plain Esc','Shift' in shortcut and 'Esc' in shortcut)
        check('Both gameplay pause key bindings execute when paused',lib.has_pause_key_bindings(cls))
        start=get_menu()
        if render: check('Start menu renders to PNG',lib.render_menu(start,str(root/'Saved/MenuAuthoring/StartMenu.png')))
        for k in ['Escape','Tilde','M']:
            check('Start menu handles '+k,key(start,k) and paused() and start.is_in_viewport())
        check('Enter starts game through OnKeyDown',key(start,'Enter') and not paused() and not start.is_in_viewport())
        for k in ['Escape','Tilde','Enter','SpaceBar']:
            controller.call_method('TogglePause'); pause=get_menu()
            check(k+' repeat is ignored',key(pause,k,True) and paused() and pause.is_in_viewport())
            if render and k=='Escape': check('Pause menu renders to PNG',lib.render_menu(pause,str(root/'Saved/MenuAuthoring/PauseMenu.png')))
            check(k+' resumes through OnKeyDown',key(pause,k) and not paused() and not pause.is_in_viewport())
        map_cls=unreal.load_class(None,'/Game/UI/Map/BP_FullMapInput.BP_FullMapInput_C')
        map_input=unreal.GameplayStatics.get_all_actors_of_class(world,map_cls)[0]
        for k in ['Escape','Tilde']:
            map_input.call_method('ToggleMap'); map_widget=map_input.get_editor_property('MapWidget')
            check('Map '+k+' repeat leaves map open',key(map_widget,k,True) and map_widget.is_in_viewport() and paused())
            check('Map '+k+' opens pause menu',key(map_widget,k) and not map_widget.is_in_viewport() and get_menu().is_in_viewport() and paused())
            key(get_menu(),k)
            check('Second '+k+' resumes',not paused())
        map_input.call_method('ToggleMap'); w=map_input.get_editor_property('MapWidget')
        check('M still closes map through OnKeyDown',key(w,'M') and not paused() and not w.is_in_viewport())
        result['passed']=True; finish()
    except Exception:
        result['passed']=False; result['error']=traceback.format_exc(); finish()

handle=unreal.register_slate_post_tick_callback(tick)
if not editor.is_in_play_in_editor(): editor.editor_request_begin_play()
