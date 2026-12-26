"""Wire existing BP_Action points into BP_Enemy_v2's existing patrol slots."""
import unreal,json,tempfile,shutil,copy
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_LivingEnemyPatrol_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
enemy_cls=unreal.load_class(None,'/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2_C')
report={'backup':str(out),'maps':[]}

def snapshot():
    return {a.get_name():{'label':a.get_actor_label(),
        'transform':[a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()],
        'meshes':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}} for a in api.get_all_level_actors()}

source=[]
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/(level+'.umap'),out/(level+'.umap'))
    assert editor.load_level('/Game/'+level)
    actors=api.get_all_level_actors();before=snapshot()
    by_label={a.get_actor_label():a for a in actors}
    points=[]
    for i in range(1,4):
        label='BP_Action'+str(i)
        a=by_label.get(label)
        if not a and i==1 and level.endswith('Graybox'):a=by_label.get('BP_Action')
        assert a and a.get_class().get_name()=='BP_Action_C',label
        if level=='LVL_LevelBuild':source.append(a.get_actor_transform())
        else:
            a.modify();a.set_actor_transform(source[i-1],False,True);a.set_actor_label(label)
        points.append(a)
    existing=[a for a in actors if 'LivingRoomPatrol' in [str(t) for t in a.tags]]
    assert len(existing)<=1
    enemy=existing[0] if existing else api.spawn_actor_from_class(enemy_cls,unreal.Vector(810,519,296))
    assert enemy and enemy.get_class()==enemy_cls
    enemy.modify();enemy.set_actor_label('Enemy - Living Room Patrol 1-2-3')
    enemy.set_actor_location(unreal.Vector(810,519,296),False,True)
    enemy.set_actor_rotation(unreal.Rotator(),False)
    enemy.set_editor_property('tags',list(enemy.tags)+([] if existing else ['LivingRoomPatrol']))
    enemy.set_folder_path('Gameplay/Enemies')
    for i,a in enumerate(points):
        enemy.set_editor_property('Moving Point_'+str(i+1),a)
        enemy.set_editor_property('Wait_'+str(i+1),1.0)
    enemy.set_editor_property('Moving Point_4',None)
    enemy.set_editor_property('3?',True);enemy.set_editor_property('4?',False);enemy.set_editor_property('Station?',False)
    assert enemy.get_editor_property('PatrolIndex')==0
    assert enemy.get_editor_property('State')==unreal.get_default_object(enemy_cls).get_editor_property('State')
    expected=snapshot()
    changed={p.get_name() for p in points}|{enemy.get_name()}
    assert all(expected[n]==v for n,v in before.items() if n not in changed),'Unrelated actor changed'
    assert len(expected)==len(before)+(0 if existing else 1)
    enemy_name=enemy.get_name();point_names=[p.get_name() for p in points]
    assert editor.save_current_level()
    assert editor.load_level('/Game/'+level)
    assert snapshot()==expected
    by_name={a.get_name():a for a in api.get_all_level_actors()}
    enemy=by_name[enemy_name]
    assert [enemy.get_editor_property('Moving Point_'+str(i)).get_name() for i in range(1,4)]==point_names
    assert enemy.get_editor_property('3?') and not enemy.get_editor_property('4?') and not enemy.get_editor_property('Station?')
    report['maps'].append({'map':level,'enemy':enemy_name,'points':[{'name':n,'label':by_name[n].get_actor_label(),'position':by_name[n].get_actor_location().to_tuple()} for n in point_names],'saved_and_reloaded':True})
report['passed']=True
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('LIVING_ENEMY_PATROL '+str(out/'report.json'))
