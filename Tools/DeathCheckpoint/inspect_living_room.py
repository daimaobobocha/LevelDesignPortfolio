import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/CodeSafe';out.mkdir(exist_ok=True)
report={}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        center,extent=a.get_actor_bounds(False)
        if not (950<center.x<2000 and -100<center.y<850 and 180<center.z<450):continue
        rows.append({'name':a.get_name(),'label':a.get_actor_label(),'class':a.get_class().get_name(),'center':center.to_tuple(),'extent':extent.to_tuple(),'location':a.get_actor_location().to_tuple(),'folder':str(a.get_folder_path())})
    report[name]=rows
(out/'living_room.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
