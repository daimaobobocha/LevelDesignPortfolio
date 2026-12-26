import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_ChaseLoopAudit_',dir='C:/Users/Administrator/AppData/Local/Temp'))
report={}
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/'+level)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        cls=a.get_class().get_name()
        if not any(x in cls for x in ('Door','Enemy_v2','ShooterCharacter','ChaseAudio')):continue
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':cls,'pos':a.get_actor_location().to_tuple(),'properties':{},'components':[]}
        for prop in ('ChaseVolume','AttackRange','AttackDamage','bDisappearWhenChaseLost','EnemyState','DoorIndex'):
            try:row['properties'][prop]=str(a.get_editor_property(prop))
            except Exception:pass
        movement=a.get_component_by_class(unreal.CharacterMovementComponent)
        if movement:
            row['speed']=movement.get_editor_property('max_walk_speed')
            row['nav_agent']=str(movement.get_editor_property('nav_agent_props'))
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            d={'name':c.get_name(),'pos':c.get_world_location().to_tuple(),'collision':str(c.get_collision_enabled())}
            if isinstance(c,unreal.BoxComponent):d['extent']=c.get_scaled_box_extent().to_tuple()
            if isinstance(c,unreal.CapsuleComponent):d['radius']=c.get_scaled_capsule_radius();d['half_height']=c.get_scaled_capsule_half_height()
            row['components'].append(d)
        rows.append(row)
    report[level]=rows
(out/'report.json').write_text(json.dumps(report,indent=2));unreal.log('CHASE_LOOP_AUDIT '+str(out/'report.json'))
