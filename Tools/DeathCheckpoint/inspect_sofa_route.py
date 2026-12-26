import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_SofaRouteAudit_'));report={}
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/'+level)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        c,e=a.get_actor_bounds(False);label=a.get_actor_label()
        if not ((600<c.x<2000 and -100<c.y<1500 and 180<c.z<500) or 'BP_Action' in label):continue
        rows.append({'name':a.get_name(),'label':label,'class':a.get_class().get_name(),'position':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'center':c.to_tuple(),'extent':e.to_tuple(),
        'meshes':[{'name':m.get_name(),'mesh':m.static_mesh.get_path_name() if m.static_mesh else None,'location':m.get_world_location().to_tuple()} for m in a.get_components_by_class(unreal.StaticMeshComponent)]})
    report[level]=rows
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('SOFA_ROUTE_AUDIT '+str(out/'report.json'))
