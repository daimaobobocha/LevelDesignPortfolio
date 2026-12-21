import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
report={}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        c,e=a.get_actor_bounds(False)
        if c.x+e.x<300 or c.x-e.x>900 or c.y+e.y<900 or c.y-e.y>1500 or c.z+e.z<500 or c.z-e.z>850:continue
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':a.get_class().get_name(),'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'center':c.to_tuple(),'extent':e.to_tuple(),'components':[]}
        for comp in a.get_components_by_class(unreal.MeshComponent):
            row['components'].append({'name':comp.get_name(),'class':comp.get_class().get_name(),'materials':[m.get_path_name() if m else None for m in comp.get_materials()]})
        if 'Door' in row['class']:
            for prop in ['IsOpen','Open','OneSide','CanOpen','DoorIndex','KeyIndex']:
                try:row[prop]=str(a.get_editor_property(prop))
                except:pass
        rows.append(row)
    report[name]=rows
(root/'Saved/StudyWhiteboard/details.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
