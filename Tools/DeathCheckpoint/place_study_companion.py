import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,'/Game/Gameplay/StudyWhiteboard/BP_StudyPaperBoard.BP_StudyPaperBoard_C');assert cls
report={'maps':[]}
def snapshot():
    result={}
    for a in actors.get_all_level_actors():
        result[a.get_name()]={'class':a.get_class().get_path_name(),'transform':(a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()),'materials':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}}
    return result
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    assert editor.load_level('/Game/'+name)
    before=snapshot();allactors=actors.get_all_level_actors()
    door=next(a for a in allactors if a.get_name()=='BP_Door_OneSide_C_7')
    assert (door.get_actor_location()-unreal.Vector(818,1116,500)).length()<1
    panel=next(c for c in door.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
    if name=='LVL_LevelBuild':
        wall=next(a for a in allactors if a.get_actor_label()=='F2 - Weathered Walls')
        material=wall.get_component_by_class(unreal.StaticMeshComponent).get_material(0)
    else:
        material=unreal.load_asset('/Game/LevelPrototyping/Materials/M_PrototypeGrid')
    assert material
    panel.set_material(0,material)
    boards=[a for a in allactors if a.get_class()==cls];assert len(boards)<=1
    board=boards[0] if boards else actors.spawn_actor_from_class(cls,unreal.Vector(550,1400,500),unreal.Rotator(pitch=0,yaw=270,roll=0))
    board.set_actor_location(unreal.Vector(550,1400,500),False,True)
    board.set_actor_rotation(unreal.Rotator(pitch=0,yaw=270,roll=0),False)
    board.set_actor_label('Rolling Study Whiteboard - Paper Collection')
    board.set_folder_path('Gameplay/Code Safe');board.set_editor_property('tags',['StudyPaperBoard'])
    meshes=board.get_components_by_class(unreal.StaticMeshComponent)
    assert sum(c.get_name().startswith('CasterWheel') for c in meshes)==4
    notes=next(c for c in meshes if c.get_name()=='NotesAndMarkerInk')
    assert notes.static_mesh.get_name()=='SM_WhiteboardFullPaper'
    assert not str(board.get_component_by_class(unreal.TextRenderComponent).text)
    center,extent=board.get_actor_bounds(False)
    assert center.z-extent.z>=499.9 and center.y+extent.y<1440.1
    after=snapshot()
    for n in before:
        if n==board.get_name():continue
        if n==door.get_name():
            expected=before[n];expected['materials']['Cube']=[material.get_path_name()]
            assert expected==after[n]
        else:assert before[n]==after[n],n
    assert len(after)==len(before)+(0 if boards else 1)
    assert editor.save_current_level()
    report['maps'].append({'map':name,'board_location':board.get_actor_location().to_tuple(),'board_rotation':board.get_actor_rotation().to_tuple(),'door':door.get_name(),'door_material':material.get_path_name(),'other_actors_unchanged':True})
assert report['maps'][0]['board_location']==report['maps'][1]['board_location']
assert report['maps'][0]['board_rotation']==report['maps'][1]['board_rotation']
report['passed']=True
(root/'Saved/StudyWhiteboard/companion_placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
