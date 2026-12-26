"""Enable chase-lost despawn on the kitchen-route enemy in both saved maps."""
import unreal,json,tempfile,shutil
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_ChaseDespawnConfig_'));report={'maps':[]}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def snapshot():
    return {a.get_name():{'transform':[a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()],
            'materials':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}} for a in api.get_all_level_actors()}
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/(level+'.umap'),out/(level+'.umap'))
    assert editor.load_level('/Game/'+level)
    before=snapshot()
    enemies=[a for a in api.get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')]
    assert len(enemies)==1
    enemy=enemies[0];name=enemy.get_name()
    assert enemy.get_editor_property('bDisappearAtFourthPoint')
    enemy.modify();enemy.set_editor_property('bDisappearWhenChaseLost',True)
    assert editor.save_current_level() and editor.load_level('/Game/'+level)
    reloaded=next(a for a in api.get_all_level_actors() if a.get_name()==name)
    assert reloaded.get_editor_property('bDisappearWhenChaseLost')
    assert snapshot()==before,'Map layout/material presentation changed'
    report['maps'].append({'map':level,'enemy':name,'enabled':True,'saved_reloaded':True,'layout_materials_preserved':True})
report['passed']=True
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('CHASE_DESPAWN_CONFIG '+str(out/'report.json'))
