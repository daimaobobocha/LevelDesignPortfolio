import unreal,json,shutil,time
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/StudyWhiteboard';out.mkdir(exist_ok=True)
backup=out/('BeforePlacement_'+time.strftime('%Y%m%d_%H%M%S'));backup.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,'/Game/Gameplay/StudyWhiteboard/BP_StudyWhiteboard.BP_StudyWhiteboard_C');assert cls
report={'maps':[]}
def snapshot():return {a.get_name():(a.get_class().get_path_name(),a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()) for a in actors.get_all_level_actors()}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    shutil.copy2(root/'Content'/(name+'.umap'),backup/(name+'.umap'))
    assert editor.load_level('/Game/'+name)
    before=snapshot()
    boards=[a for a in actors.get_all_level_actors() if a.get_class()==cls];assert len(boards)<=1
    board=boards[0] if boards else actors.spawn_actor_from_class(cls,unreal.Vector(722,1250,500),unreal.Rotator(pitch=0,yaw=188,roll=0))
    assert board
    board.set_actor_location(unreal.Vector(722,1250,500),False,True)
    board.set_actor_rotation(unreal.Rotator(pitch=0,yaw=188,roll=0),False)
    board.set_actor_label('Rolling Study Whiteboard - Chess Clue')
    board.set_folder_path('Gameplay/Code Safe')
    board.set_editor_property('tags',['StudyPasswordClue'])
    text=board.get_component_by_class(unreal.TextRenderComponent)
    assert not str(text.text)
    assert not text.is_visible()
    components=board.get_components_by_class(unreal.StaticMeshComponent)
    assert sum(c.get_name().startswith('CasterWheel') for c in components)==4
    assert any(c.static_mesh and c.static_mesh.get_name()=='SM_WhiteboardChessNotes' for c in components)
    bounds,extent=board.get_actor_bounds(False)
    assert bounds.z-extent.z>=499.9
    assert bounds.x+extent.x<800 and bounds.y-extent.y>1130
    after=snapshot();assert all(before[n]==after[n] for n in before if n!=board.get_name())
    assert len(after)==len(before)+(0 if boards else 1)
    assert editor.save_current_level()
    report['maps'].append({'map':name,'position':board.get_actor_location().to_tuple(),'rotation':board.get_actor_rotation().to_tuple(),'text':str(text.text),'other_actors_unchanged':True})
assert report['maps'][0]['position']==report['maps'][1]['position']
assert report['maps'][0]['rotation']==report['maps'][1]['rotation']
report['passed']=True
(out/'placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
