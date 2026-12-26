"""Add one shared warning manager per map, preserving all existing actor presentation."""
import unreal,json,tempfile,shutil
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_ThreatWarningPlacement_',dir='C:/Users/Administrator/AppData/Local/Temp'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,'/Game/Gameplay/Threat/BP_ThreatWarningManager.BP_ThreatWarningManager_C');assert cls
report={'maps':[]}
def snapshot():
    return {a.get_name():{'transform':[a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()],
        'materials':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}}
        for a in api.get_all_level_actors() if a.get_class()!=cls}
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/(level+'.umap'),out/(level+'.umap'))
    assert editor.load_level('/Game/'+level);before=snapshot()
    actors=api.get_all_level_actors();managers=[a for a in actors if a.get_class()==cls];assert len(managers)<=1
    m=managers[0] if managers else api.spawn_actor_from_class(cls,unreal.Vector())
    m.set_actor_label('Enemy Warning - HIDE and RUN');m.set_folder_path('Gameplay/UI')
    e=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'));assert e.get_editor_property('bSpawnWarningEnabled')
    assert editor.save_current_level() and editor.load_level('/Game/'+level)
    assert snapshot()==before
    assert len([a for a in api.get_all_level_actors() if a.get_class()==cls])==1
    report['maps'].append({'map':level,'saved_reloaded':True,'existing_transforms_materials_preserved':True})
report['passed']=True;(out/'report.json').write_text(json.dumps(report,indent=2));unreal.log('THREAT_WARNING_PLACEMENT '+str(out/'report.json'))
