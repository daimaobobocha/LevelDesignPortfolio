import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='BoardGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','screenshots':[]}
shots=Path(tempfile.mkdtemp(prefix='RE01_StudyWhiteboard_'))
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def step(n,d=.6):state.update(stage=n,ready=time.monotonic()+d)
def aim():state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),state['board'].get_actor_location()+unreal.Vector(0,0,130)))
def capture(name):
    p=shots/(name+'.png');assert unreal.MenuValidationLibrary.capture_gameplay_frame(state['player'],str(p));report['screenshots'].append(str(p))
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (root/('Saved/StudyWhiteboard/check_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        if time.monotonic()-state['start']>60:raise RuntimeError('Visual check timeout')
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            boards=[a for a in actors if a.get_class().get_name()=='BP_StudyWhiteboard_C'];assert len(boards)==1
            board=boards[0];text=board.get_component_by_class(unreal.TextRenderComponent);assert not str(text.text)
            assert not text.is_visible()
            parts=board.get_components_by_class(unreal.StaticMeshComponent)
            assert sum(c.get_name().startswith('CasterWheel') for c in parts)==4
            notes=next(c for c in parts if c.get_name()=='NotesAndMarkerInk')
            assert notes.static_mesh.get_name()=='SM_WhiteboardChessNotes' and notes.get_material(6).get_name()=='M_ChessClue'
            forward=notes.get_forward_vector()
            assert forward.x<-.9 and forward.y<-.13
            assert len([a for a in actors if a.get_class().get_name()=='BP_Key_C'])==2
            state.update(player=player,board=board,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0))
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            player.set_actor_location(unreal.Vector(430,1000,598.15),False,True)
            unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages');step(1)
        elif s==1:aim();step(2,2)
        elif s==2:
            capture('study_context');player.set_actor_location(unreal.Vector(680,1100,598.15),False,True);step(3)
        elif s==3:aim();step(4,1.5)
        elif s==4:
            capture('whiteboard_close')
            player.set_actor_location(unreal.Vector(680,1100,598.15),False,True)
            player.get_component_by_class(unreal.CharacterMovementComponent).set_movement_mode(unreal.MovementMode.MOVE_WALKING)
            state.update(walk_start=time.monotonic(),waypoint=0,route=[(664,1240),(665,1280),(664,1240),(680,1100)]);step(5,0)
        elif s==5:
            if time.monotonic()-state['walk_start']>15:raise RuntimeError('Table-side aisle blocked at '+str(player.get_actor_location().to_tuple()))
            target=state['route'][state['waypoint']];pos=player.get_actor_location()
            delta=unreal.Vector(target[0]-pos.x,target[1]-pos.y,0)
            if delta.length()<10:
                player.get_component_by_class(unreal.CharacterMovementComponent).stop_movement_immediately()
                state['waypoint']+=1
                if state['waypoint']==len(state['route']):
                    report['walked_table_side_aisle_both_directions']=True;report['passed']=True;finish()
            else:player.add_movement_input(delta.normal(),.3,False)
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
