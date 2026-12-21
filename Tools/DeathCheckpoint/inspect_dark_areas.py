import unreal, json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/FlashlightCoverage'
out.mkdir(parents=True,exist_ok=True)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    rows=[]
    for a in actors.get_all_level_actors():
        cls=a.get_class().get_name()
        if 'DarkArea' not in cls and 'FlashLight' not in cls and 'Stair' not in a.get_actor_label():continue
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':cls,'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple(),'boxes':[]}
        for b in a.get_components_by_class(unreal.BoxComponent):
            row['boxes'].append({'name':b.get_name(),'location':b.get_world_location().to_tuple(),'rotation':b.get_world_rotation().to_tuple(),'extent':b.get_scaled_box_extent().to_tuple(),'unscaled_extent':b.get_unscaled_box_extent().to_tuple(),'collision':str(b.get_collision_enabled())})
        rows.append(row)
    (out/(name+'.json')).write_text(json.dumps(rows,indent=2),encoding='utf-8')
