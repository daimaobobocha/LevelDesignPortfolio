"""Inventory placed navigation points and enemies without saving levels."""
import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_EnemyRouteAudit_'))
report={}
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
for level in sorted(p.stem for p in (root/'Content').glob('*.umap')):
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/'+level)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        cls=a.get_class().get_name();label=a.get_actor_label()
        center,extent=a.get_actor_bounds(False)
        living=level.startswith('LVL_LevelBuild') and 600<=center.x<=2000 and -100<=center.y<=1500 and 180<=center.z<=850
        if not (living or isinstance(a,(unreal.Pawn,unreal.TargetPoint)) or any(s in (cls+' '+label).lower() for s in ('point','patrol','enemy','route','经停','navmesh'))):continue
        row={'name':a.get_name(),'label':label,'class':a.get_class().get_path_name(),'position':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'tags':[str(x) for x in a.tags]}
        if isinstance(a,unreal.Pawn):
            row['ai_controller']=str(a.get_editor_property('ai_controller_class'))
            row['auto_possess_ai']=str(a.get_editor_property('auto_possess_ai'))
            movement=a.get_component_by_class(unreal.CharacterMovementComponent)
            if movement:row['walk_speed']=movement.max_walk_speed
        rows.append(row)
    report[level]=rows
(out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
unreal.log('ENEMY_ROUTE_AUDIT '+str(out/'report.json'))
