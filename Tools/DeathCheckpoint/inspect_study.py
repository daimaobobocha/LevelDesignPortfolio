import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/StudyWhiteboard';out.mkdir(exist_ok=True)
report={}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    rows=[]
    for a in actors:
        c,e=a.get_actor_bounds(False);cls=a.get_class().get_name()
        if not (c.x<1050 and 850<c.y<1800 and 380<c.z<900) and cls!='BP_Key_C':continue
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':cls,'center':c.to_tuple(),'extent':e.to_tuple(),'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'folder':str(a.get_folder_path())}
        if cls=='BP_Key_C':row['key_index']=a.get_editor_property('KeyIndex')
        rows.append(row)
    report[name]=rows
(out/'study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
