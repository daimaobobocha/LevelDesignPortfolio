import unreal, time, json, traceback
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='FeedbackGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[]}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'stage':0,'ready':0,'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(name,value):
    report['checks'].append({'name':name,'passed':bool(value)})
    assert value,name
def labels(door,text):
    comps=door.get_components_by_class(unreal.TextRenderComponent)
    check(text+' on both faces',len(comps)==2 and all(str(c.text)==text for c in comps))
def press(door):
    check('Compiled E binding dispatched',unreal.MenuValidationLibrary.dispatch_actor_key(door,'E'))
def move(door,x):
    state['player'].set_actor_location(unreal.MathLibrary.transform_location(door.get_actor_transform(),unreal.Vector(x,-70,100)),False,True)
def step(stage,delay=0.25):
    state.update(stage=stage,ready=time.monotonic()+delay)
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (root/('Saved/DoorPrompt/feedback_'+report['map']+'.json')).write_text(json.dumps(report,indent=2))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:
            if time.monotonic()-state['start']>45:raise RuntimeError('PIE timeout')
            return
        s=state['stage']
        if s==0:
            state['player']=player
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            menu.get_editor_property('MenuWidget').call_method('ResumeGame')
            state['one']=next(a for a in actors if a.get_class().get_name()=='BP_Door_OneSide_C')
            state['key']=next(a for a in actors if a.get_name()=='BP_Door_WithKey_C_7')
            move(state['one'],-95);step(1)
        elif s==1:
            check('Blocked side stays locked',not state['one'].get_editor_property('othersideopened?'))
            press(state['one']);labels(state['one'],'Cannot open from this side')
            check('Blocked door remains shut',not state['one'].get_editor_property('oppened?'))
            step(2,0.8)
        elif s==2:
            press(state['one']);step(3,1.0)
        elif s==3:
            labels(state['one'],'Cannot open from this side');step(4,0.7)
        elif s==4:
            labels(state['one'],'press e to open');move(state['one'],95);step(5)
        elif s==5:
            check('Allowed side enables opening',state['one'].get_editor_property('othersideopened?'))
            press(state['one']);check('Allowed side opens door',state['one'].get_editor_property('oppened?'))
            labels(state['one'],'press e to open');move(state['key'],-95);step(6)
        elif s==6:
            press(state['key']);labels(state['key'],'Requires Storage Room Key')
            check('Locked key door stays shut',not state['key'].get_editor_property('DoorOpen'));step(7,1.7)
        elif s==7:
            labels(state['key'],'Requires Storage Room Key')
            press(state['key'])
            index=state['key'].get_editor_property('DoorIndex')
            state['key'].call_method('Unlock',args=(index+10000,))
            check('Wrong key remains locked',not state['key'].get_editor_property('Unlocked?'))
            state['key'].call_method('Unlock',args=(index,))
            press(state['key']);check('Correct key opens door',state['key'].get_editor_property('DoorOpen'))
            labels(state['key'],'press e to open')
            player.set_actor_location(unreal.Vector(100000,100000,1000),False,True);step(8,1.7)
        elif s==8:
            check('Leaving hides both faces',all(not c.is_visible() for c in state['key'].get_components_by_class(unreal.TextRenderComponent)))
            labels(state['key'],'press e to open');report['passed']=True;finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
