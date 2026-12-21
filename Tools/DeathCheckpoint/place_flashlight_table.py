import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
report={'maps':[]}
def snapshot():return {a.get_name():(a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()) for a in actors.get_all_level_actors()}
for path in ['/Game/LVL_LevelBuild','/Game/LVL_LevelBuild_Graybox']:
    assert editor.load_level(path)
    before=snapshot()
    picks=[a for a in actors.get_all_level_actors() if a.get_class().get_name()=='BP_FlashLight_C'];assert len(picks)==1
    pickup=picks[0]
    table=next(a for a in actors.get_all_level_actors() if a.get_name()=='Brush_286')
    center,extent=table.get_actor_bounds(False)
    top=center.z+extent.z
    pickup.set_actor_location(unreal.Vector(400,1410,top+4.6),False,True)
    pickup.set_actor_rotation(unreal.Rotator(pitch=0,yaw=-145,roll=0),False)
    pickup.set_actor_scale3d(unreal.Vector(1,1,1))
    tags=list(pickup.tags)
    if 'FlashlightInteractPickup' not in [str(t) for t in tags]:tags.append('FlashlightInteractPickup')
    pickup.set_editor_property('tags',tags)
    after=snapshot()
    assert set(before)==set(after)
    assert all(before[n]==after[n] for n in before if n!=pickup.get_name())
    assert editor.save_current_level()
    report['maps'].append({'map':path,'pickup':pickup.get_name(),'position':pickup.get_actor_location().to_tuple(),'yaw':pickup.get_actor_rotation().yaw,'table_top':top,'table':table.get_name()})
report['passed']=True
(root/'Saved/FlashlightPickup/placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
