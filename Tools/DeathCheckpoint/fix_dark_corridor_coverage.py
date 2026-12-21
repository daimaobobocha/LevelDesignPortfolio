"""Fill the uncovered 2F west entrance corridor using the existing DarkArea Box."""
import unreal, json, shutil
from pathlib import Path
from datetime import datetime

root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/FlashlightCoverage'/('Fix_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
out.mkdir(parents=True,exist_ok=False)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,'/Game/Actors/BP_DarkArea.BP_DarkArea_C')
tag='FlashlightCoverage_2F_EntranceRightTurn'
assert cls

def snapshot():
    return {a.get_name():(a.get_class().get_path_name(),a.get_actor_label(),a.get_actor_transform().to_tuple()) for a in sub.get_all_level_actors()}

for name in maps:
    shutil.copy2(root/'Content'/(name+'.umap'),out/(name+'.umap'))
    baseline=root/'Saved/FlashlightCoverage'/('probe_'+name+'.json')
    if baseline.exists():shutil.copy2(baseline,out/('before_'+name+'.json'))

report=[]
for name in maps:
    world=unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    assert world
    before=snapshot()
    assert not any(tag in [str(t) for t in a.tags] for a in sub.get_all_level_actors()),'Fix already present'
    # Existing BP Box is 64cm wide, centered at local (32,32,32).
    # Cover the actual west-hall branch, with overlap at both adjoining areas.
    # Bounds: X [-20,380], Y [-580,-238], Z [500,800].
    area=sub.spawn_actor_from_class(cls,unreal.Vector(-20,-580,500),unreal.Rotator(0,0,0))
    assert area
    area.set_actor_scale3d(unreal.Vector(400/64,342/64,300/64))
    area.set_actor_label('BP_DarkArea - 2F Entrance Right Turn')
    area.set_folder_path('Gameplay/Dark Areas')
    area.set_editor_property('tags',[unreal.Name(tag)])
    box=area.get_component_by_class(unreal.BoxComponent)
    assert box and box.get_collision_enabled()==unreal.CollisionEnabled.QUERY_ONLY
    center=box.get_world_location();extent=box.get_scaled_box_extent()
    assert (center-unreal.Vector(180,-409,650)).length()<.01
    assert (extent-unreal.Vector(200,171,150)).length()<.01
    name_added=area.get_name()
    after=snapshot()
    assert {k:v for k,v in after.items() if k!=name_added}==before,'Unrelated actor changed'
    assert unreal.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+name)
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    assert snapshot()==after,'Saved state differs'
    assert not any(a.get_class().get_name()=='BP_DeathCylinder_C' for a in sub.get_all_level_actors()),'Removed demo hazard reappeared'
    report.append({'map':name,'added_actor':name_added,'box_center':center.to_tuple(),'box_extent':extent.to_tuple(),'other_actors_unchanged':True,'reloaded_verified':True})
(out/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
unreal.log('DARK_CORRIDOR_FIXED '+json.dumps(report))
