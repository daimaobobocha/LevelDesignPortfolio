import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_KitchenRouteAudit_'))
report={}
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/'+level)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        label=a.get_actor_label();cls=a.get_class().get_name()
        if not any(s in (label+' '+cls).lower() for s in ('action','enemy','kitchen','room101','room 101','navmesh')):continue
        center,extent=a.get_actor_bounds(False)
        rows.append({'name':a.get_name(),'label':label,'class':cls,'position':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'center':center.to_tuple(),'extent':extent.to_tuple()})
    report[level]=rows
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('KITCHEN_ROUTE_AUDIT '+str(out/'report.json'))
