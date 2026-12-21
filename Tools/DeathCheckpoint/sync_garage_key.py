"""Copy only the garage key transform from the art map to its graybox partner."""
import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def key():
    matches=[a for a in actors.get_all_level_actors() if a.get_class().get_name()=='BP_Key_C' and a.get_editor_property('KeyIndex')==0]
    assert len(matches)==1,'Expected one garage key'
    return matches[0]
def snapshot():
    return {a.get_name():[a.get_class().get_path_name(),a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()] for a in actors.get_all_level_actors()}
report={}
assert editor.load_level('/Game/LVL_LevelBuild')
reference=key().get_actor_transform()
report['reference_location']=key().get_actor_location().to_tuple()
assert editor.load_level('/Game/LVL_LevelBuild_Graybox')
before=snapshot();target=key();name=target.get_name()
report['previous_graybox_location']=target.get_actor_location().to_tuple()
target.set_actor_transform(reference,False,True)
after=snapshot()
assert set(before)==set(after),'Actor inventory changed'
unexpected={n:{'before':before[n],'after':after[n]} for n in before if n!=name and before[n]!=after[n]}
assert not unexpected,'Unexpected actor change: '+json.dumps(unexpected)
assert editor.save_current_level()
report['maps']=[]
for path in ['/Game/LVL_LevelBuild','/Game/LVL_LevelBuild_Graybox']:
    assert editor.load_level(path)
    current=key()
    assert (current.get_actor_location()-reference.translation).length()<.01
    report['maps'].append({'map':path,'key_location':current.get_actor_location().to_tuple(),'key_index':current.get_editor_property('KeyIndex'),'actor_count':len(actors.get_all_level_actors())})
report['passed']=True
(root/'Saved/ProgressionTest/key_sync.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
unreal.log('GARAGE_KEY_SYNC '+json.dumps(report))
