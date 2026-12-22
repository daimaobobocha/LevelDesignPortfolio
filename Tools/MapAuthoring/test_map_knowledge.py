"""Disposable PIE checks for per-side map discovery; outputs outside repository."""
import unreal, time, json, traceback, tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_MapKnowledge_Test_'))
result={'checks':[],'output':str(out)}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'next':time.monotonic(),'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):
    result['checks'].append({'name':n,'passed':bool(v)})
    assert v,n
def scenario(world,p):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    by={a.get_name():a for a in actors}
    rooms={a.get_editor_property('RoomId'):a for a in actors if a.get_class().get_name()=='BP_MapRoom_C'}
    sides=[a for a in actors if a.get_class().get_name()=='BP_MapDoorSide_C']
    menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
    menu.get_editor_property('MenuWidget').call_method('ResumeGame')
    p.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    p.set_actor_location(unreal.Vector(-430,250,300),False,True)
    inp=next(a for a in actors if a.get_class().get_name()=='BP_FullMapInput_C')
    inp.call_method('ToggleMap');w=inp.get_editor_property('MapWidget')
    check('Opening map pauses',unreal.GameplayStatics.is_game_paused(world))
    check('Second floor initially collapsed',w.get_editor_property('Floor2Button').get_visibility()==unreal.SlateVisibility.COLLAPSED)
    d=by['BP_Door_C_2'];ds=sorted([s for s in sides if s.get_editor_property('DoorActor')==d],key=lambda s:s.get_editor_property('Room').get_editor_property('RoomId'))
    def marker(s):return w.get_editor_property('DoorMarker_%02d'%s.get_editor_property('DisplayIndex'))
    def refresh():w.call_method('RefreshExploration')
    refresh()
    check('Unseen door remains hidden',all(marker(s).get_visibility()==unreal.SlateVisibility.HIDDEN for s in ds))
    p.set_actor_location(unreal.Vector(150,200,300),False,True);rooms[104].call_method('CheckDiscovery');refresh()
    check('Entering hallway does not reveal either door side',all(not s.get_editor_property('bKnown') for s in ds))
    c=marker(ds[1]).get_editor_property('brush_color')
    check('Opposite side is gray',abs(c.r-.35)<.01 and abs(c.g-.35)<.01)
    w.call_method('CloseMap');yield .3
    pc=unreal.GameplayStatics.get_player_controller(world,0)
    p.set_actor_location(d.get_component_by_class(unreal.BoxComponent).get_world_location(),False,True);yield .5
    unreal.MenuValidationLibrary.set_player_key(pc,'E',True);yield .15
    unreal.MenuValidationLibrary.set_player_key(pc,'E',False);yield .3
    check('Actual E opening records success',d.actor_has_tag('MapDoorOpened'))
    inp.call_method('ToggleMap');w=inp.get_editor_property('MapWidget');refresh()
    check('Successful opening updates both sides',all(s.get_editor_property('bOpenedForMap') and s.get_editor_property('bKnown') for s in ds))
    check('Both opened sides green',all(marker(s).get_editor_property('brush_color').g>.8 for s in ds))
    p.set_actor_location(unreal.Vector(450,350,300),False,True);rooms[105].call_method('CheckDiscovery');refresh()
    untouched=[s for s in sides if s.get_editor_property('DoorActor')!=d and s.get_editor_property('Room').get_editor_property('RoomId') in (104,105)]
    check('Bathroom and hallway untried doors all stay unknown',all(not s.get_editor_property('bKnown') for s in untouched))
    check('Bathroom exit and bottom hallway door remain gray',all(abs(marker(s).get_editor_property('brush_color').r-.35)<.01 and abs(marker(s).get_editor_property('brush_color').g-.35)<.01 for s in untouched))
    unreal.MenuValidationLibrary.render_menu(w,str(out/'bathroom_untried_doors.png'))
    w.call_method('CloseMap')
    one=by['BP_Door_OneSide_C_1']
    p.set_actor_location(unreal.MathLibrary.transform_location(one.get_actor_transform(),unreal.Vector(-95,-70,100)),False,True);yield .5
    unreal.MenuValidationLibrary.set_player_key(pc,'E',True);yield .15
    unreal.MenuValidationLibrary.set_player_key(pc,'E',False);yield .3
    check('Denied E does not record successful opening',not one.actor_has_tag('MapDoorOpened'))
    inp.call_method('ToggleMap');w=inp.get_editor_property('MapWidget');refresh()
    one_sides=[s for s in sides if s.get_editor_property('DoorActor')==one]
    blocked=next(s for s in one_sides if s.get_editor_property('Room').get_editor_property('RoomId')==104)
    opposite=next(s for s in one_sides if s!=blocked)
    check('Denied attempt reveals only attempted side',blocked.get_editor_property('bKnown') and not opposite.get_editor_property('bKnown'))
    check('Denied side red; opposite remains gray',marker(blocked).get_editor_property('brush_color').r>.9 and abs(marker(opposite).get_editor_property('brush_color').r-.35)<.01)
    w.call_method('CloseMap');p.set_actor_location(unreal.Vector(-430,250,300),False,True);yield .4
    unreal.MenuValidationLibrary.set_player_key(pc,'E',True);yield .15
    unreal.MenuValidationLibrary.set_player_key(pc,'E',False);yield .2
    bottom=by['BP_Door_OneSide_C_2']
    check('Remote E does not reveal untouched bottom door',not any(str(tag).startswith('MapTried') for tag in bottom.tags))
    entrance=by['BP_Door2_C_1'];texts=entrance.get_components_by_class(unreal.TextRenderComponent)
    inside=unreal.Vector(150,200,310)-entrance.get_actor_location()
    for t in texts:
        dot=unreal.MathLibrary.dot_vector_vector(t.get_forward_vector(),inside)
        check('Entrance prompt face '+t.get_name(),t.get_editor_property('hidden_in_game')==(dot>0))
    p.set_actor_location(entrance.get_component_by_class(unreal.BoxComponent).get_world_location(),False,True);yield .5
    unreal.MenuValidationLibrary.set_player_key(pc,'E',True);yield .15
    unreal.MenuValidationLibrary.set_player_key(pc,'E',False);yield .3
    panel=next(c for c in entrance.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
    check('Entrance opens on initial E',entrance.actor_has_tag('MapDoorOpened') and panel.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION)
    p.set_actor_location(unreal.Vector(450,350,300),False,True);yield .5
    check('Entrance closes after passing through',panel.get_collision_enabled()!=unreal.CollisionEnabled.NO_COLLISION)
    inp.call_method('ToggleMap');w=inp.get_editor_property('MapWidget');refresh()
    entrance_sides=[s for s in sides if s.get_editor_property('DoorActor')==entrance]
    check('Only entrance has one-use map exception',all(s.get_editor_property('bOneUseEntrance')==(s.get_editor_property('DoorActor')==entrance) for s in sides))
    check('Used entrance stays known and red',all(s.get_editor_property('bKnown') and marker(s).get_editor_property('brush_color').r>.9 and marker(s).get_editor_property('brush_color').g<.1 for s in entrance_sides))
    check('Ordinary opened door remains green',all(marker(s).get_editor_property('brush_color').g>.8 for s in ds))
    unreal.MenuValidationLibrary.render_menu(w,str(out/'used_entrance_red.png'))
    w.call_method('CloseMap')
    p.set_actor_location(unreal.Vector(440,1180,600),False,True);yield .4
    inp.call_method('ToggleMap');w=inp.get_editor_property('MapWidget');refresh()
    check('Visiting upstairs reveals button',w.get_editor_property('Floor2Button').get_visibility()==unreal.SlateVisibility.VISIBLE)
    w.call_method('CloseMap');p.set_actor_location(unreal.Vector(-430,250,300),False,True);yield .3
    inp.call_method('ToggleMap');w=inp.get_editor_property('MapWidget');refresh()
    check('Upstairs button remains after returning',w.get_editor_property('Floor2Button').get_visibility()==unreal.SlateVisibility.VISIBLE)
    unreal.MenuValidationLibrary.render_menu(w,str(out/'map.png'))
    w.call_method('CloseMap');check('Closing map unpauses',not unreal.GameplayStatics.is_game_paused(world))
    result['passed']=True

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (out/'report.json').write_text(json.dumps(result,indent=2))
    unreal.log('KNOWLEDGE_TEST '+json.dumps(result))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()
def tick(dt):
    if time.monotonic()<state['next']:return
    try:
        if 'gen' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            p=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not p:
                if time.monotonic()-state['start']>60:raise RuntimeError('PIE timeout')
                return
            state['gen']=scenario(world,p)
        state['next']=time.monotonic()+next(state['gen'])
    except StopIteration:finish()
    except Exception:
        result['passed']=False;result['error']=traceback.format_exc();finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
