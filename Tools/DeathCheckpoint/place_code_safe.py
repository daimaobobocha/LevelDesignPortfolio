import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,'/Game/Gameplay/CodeSafe/BP_CodeSafe.BP_CodeSafe_C')
assert cls
report={'maps':[]}
def snapshot():return {a.get_name():(a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()) for a in actors.get_all_level_actors()}
for path in ['/Game/LVL_LevelBuild','/Game/LVL_LevelBuild_Graybox']:
    assert editor.load_level(path)
    before=snapshot()
    counter=next(a for a in actors.get_all_level_actors() if a.get_name()=='Brush_279')
    center,extent=counter.get_actor_bounds(False);top=center.z+extent.z
    safes=[a for a in actors.get_all_level_actors() if a.get_class()==cls]
    assert len(safes)<=1
    safe=safes[0] if safes else actors.spawn_actor_from_class(cls,unreal.Vector(1890,410,top),unreal.Rotator(pitch=0,yaw=180,roll=0))
    assert safe
    safe.set_actor_location(unreal.Vector(1890,410,top),False,True)
    safe.set_actor_rotation(unreal.Rotator(pitch=0,yaw=180,roll=0),False)
    safe.set_actor_label('Code Safe - Living Room')
    safe.set_folder_path('Gameplay/Code Safe')
    assert safe.get_editor_property('CorrectCode')=='0000'
    safe.set_editor_property('tags',['LivingRoomCodeSafe'])
    after=snapshot()
    assert all(before[n]==after[n] for n in before if n!=safe.get_name())
    assert len(after)==len(before)+(0 if safes else 1)
    assert editor.save_current_level()
    report['maps'].append({'map':path,'safe':safe.get_name(),'position':safe.get_actor_location().to_tuple(),'rotation':safe.get_actor_rotation().to_tuple(),'code':safe.get_editor_property('CorrectCode'),'initially_locked':not safe.get_editor_property('bUnlocked'),'other_actor_transforms_unchanged':True})
report['passed']=True
(root/'Saved/CodeSafe/placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
