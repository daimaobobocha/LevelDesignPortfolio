"""Give only the garage entrance and its existing key a reserved matching ID."""
import unreal,json,shutil,time
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/GarageKeyIsolation';out.mkdir(exist_ok=True)
backup=out/('Before_'+time.strftime('%Y%m%d_%H%M%S'));backup.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
GARAGE_ID=2
report={'maps':[],'backup':str(backup)}
def snapshot():
    result={}
    for a in actors.get_all_level_actors():
        d={'class':a.get_class().get_path_name(),'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple()}
        for p in ['DoorIndex','KeyIndex','Unlocked?','DoorOpen']:
            try:d[p]=a.get_editor_property(p)
            except Exception:pass
        result[a.get_name()]=d
    return result
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    shutil.copy2(root/'Content'/(name+'.umap'),backup/(name+'.umap'))
    assert editor.load_level('/Game/'+name)
    before=snapshot();allactors=actors.get_all_level_actors()
    door=next(a for a in allactors if a.get_name()=='BP_Door_WithKey_C_1')
    key=next(a for a in allactors if a.get_name()=='BP_Key_C_1')
    assert (door.get_actor_location()-unreal.Vector(1921,-275,200)).length()<1
    assert key.get_class().get_name()=='BP_Key_C'
    assert door.get_editor_property('DoorIndex') in (0,GARAGE_ID)
    assert key.get_editor_property('KeyIndex') in (0,GARAGE_ID)
    for a in allactors:
        if a.get_class().get_name()=='BP_Door_WithKey_C' and a!=door:assert a.get_editor_property('DoorIndex')!=GARAGE_ID
        if a.get_class().get_name()=='BP_Key_C' and a!=key:assert a.get_editor_property('KeyIndex')!=GARAGE_ID
    door.set_editor_property('DoorIndex',GARAGE_ID)
    key.set_editor_property('KeyIndex',GARAGE_ID)
    after=snapshot();expected={n:dict(d) for n,d in before.items()}
    expected[door.get_name()]['DoorIndex']=GARAGE_ID;expected[key.get_name()]['KeyIndex']=GARAGE_ID
    assert expected==after,'Unexpected actor change'
    assert editor.save_current_level()
    report['maps'].append({'map':name,'garage_door':door.get_name(),'garage_key':key.get_name(),'old_door_index':before[door.get_name()]['DoorIndex'],'old_key_index':before[key.get_name()]['KeyIndex'],'new_index':GARAGE_ID,'other_actors_unchanged':True})
# Reopen saved maps to verify the overrides survive serialization.
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    assert editor.load_level('/Game/'+name)
    allactors=actors.get_all_level_actors()
    matches=[a.get_name() for a in allactors if a.get_class().get_name()=='BP_Door_WithKey_C' and a.get_editor_property('DoorIndex')==GARAGE_ID]
    keys=[a.get_name() for a in allactors if a.get_class().get_name()=='BP_Key_C' and a.get_editor_property('KeyIndex')==GARAGE_ID]
    assert matches==['BP_Door_WithKey_C_1'] and keys==['BP_Key_C_1']
report['passed']=True
(out/'placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
