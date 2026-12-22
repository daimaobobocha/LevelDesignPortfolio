"""Validate the placed study key in disposable PIE; all captures are external."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_StudyKeyTest_'))
result={'checks':[],'output':str(out)}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
state={'next':time.monotonic(),'start':time.monotonic()}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def check(n,v):
    result['checks'].append({'name':n,'passed':bool(v)});assert v,n
def scenario(world,p):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    p.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    key=next(a for a in actors if a.get_name()=='BP_Key_C_2')
    board=next(a for a in actors if a.get_class().get_name()=='BP_StudyWhiteboard_C')
    tapes=[a for a in actors if any(str(t).startswith('StudyKeyTape') for t in a.tags)]
    check('Exactly two decorative tapes',len(tapes)==2)
    check('Tapes ignore interaction rays',all(a.get_component_by_class(unreal.StaticMeshComponent).get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY)==unreal.CollisionResponseType.ECR_IGNORE for a in tapes))
    mesh=next(c for c in key.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
    text=key.get_component_by_class(unreal.TextRenderComponent)
    color=text.get_editor_property('text_render_color')
    check('Prompt is dark against white board',max(color.r,color.g,color.b)<=20)
    check('Prompt above actual key',text.get_world_location().z>mesh.get_world_location().z+10)
    pc=unreal.GameplayStatics.get_player_controller(world,0);cam=unreal.GameplayStatics.get_player_camera_manager(world,0)
    target=mesh.get_world_location();normal=board.get_actor_forward_vector()
    def aim(t):pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam.get_camera_location(),t))
    def position(distance):
        desired=target+normal*distance+unreal.Vector(0,0,25)
        p.set_actor_location(desired-(cam.get_camera_location()-p.get_actor_location()),False,True)
    position(100);yield .3
    aim(target);yield .3
    position(100);yield .3
    for a in tapes:
        aim(a.get_component_by_class(unreal.StaticMeshComponent).get_world_location());yield .3
        check('Aim through '+a.get_name()+' focuses key',key.get_editor_property('KeyPromptFocused') and text.is_visible())
    check('Readable prompt screenshot captured',unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(out/'prompt.png')))
    position(200);yield .3;aim(target);yield .3
    check('Beyond 1.5m remains out of range',not key.get_editor_property('KeyPromptFocused'))
    position(-90);yield .3;aim(target);yield .3
    check('Whiteboard still blocks picking through its back',not key.get_editor_property('KeyPromptFocused'))
    position(100);yield .3;aim(target);yield .3
    check('Front focus restored',key.get_editor_property('KeyPromptFocused'))
    doors=[a for a in actors if a.get_class().get_name()=='BP_Door_WithKey_C']
    before={a.get_name():bool(a.get_editor_property('Unlocked?')) for a in doors};index=key.get_editor_property('KeyIndex')
    unreal.MenuValidationLibrary.set_player_key(pc,'E',True);yield .15
    unreal.MenuValidationLibrary.set_player_key(pc,'E',False);yield .4
    check('Actual E picks up taped key',not any(a.get_name()=='BP_Key_C_2' for a in unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)))
    check('Correct doors unlock; unrelated doors unchanged',all(bool(a.get_editor_property('Unlocked?'))==(True if a.get_editor_property('DoorIndex')==index else before[a.get_name()]) for a in doors))
    result['passed']=True

def finish():
    unreal.unregister_slate_post_tick_callback(handle);editor.editor_request_end_play()
    (out/'report.json').write_text(json.dumps(result,indent=2));unreal.log('STUDY_KEY_TEST '+json.dumps(result))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    if time.monotonic()<state['next']:return
    try:
        if time.monotonic()-state['start']>90:raise RuntimeError('PIE timeout')
        if 'gen' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            p=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not p:return
            state['gen']=scenario(world,p)
        state['next']=time.monotonic()+next(state['gen'])
    except StopIteration:finish()
    except Exception:result.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
