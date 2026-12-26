"""Synchronize the user's 0/1/2/3/4 route without replacing either map."""
import unreal,json,tempfile,shutil
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_KitchenPatrol_'))
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
point_cls=unreal.load_class(None,'/Game/Actors/BP_Action.BP_Action_C')
report={'output':str(out),'maps':[]};source=[]

def snapshot():
    return {a.get_name():{'label':a.get_actor_label(),'transform':[a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()],
        'meshes':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}} for a in api.get_all_level_actors()}

for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/(level+'.umap'),out/(level+'.umap'))
    assert editor.load_level('/Game/'+level)
    actors=api.get_all_level_actors();before=snapshot();by_label={a.get_actor_label():a for a in actors}
    points=[]
    for i in range(5):
        label='BP_Action'+str(i);a=by_label.get(label)
        if level=='LVL_LevelBuild':
            assert a and a.get_class()==point_cls,label
            source.append(a.get_actor_transform())
        else:
            if not a:a=api.spawn_actor_from_class(point_cls,source[i].translation)
            assert a.get_class()==point_cls,label
            a.modify();a.set_actor_transform(source[i],False,True);a.set_actor_label(label)
        points.append(a)
    enemies=[a for a in actors if a.actor_has_tag('LivingRoomPatrol')];assert len(enemies)==1
    enemy=enemies[0];enemy.modify()
    enemy.set_actor_label('Enemy - Kitchen Route 0-1-2-3-4')
    start=points[0].get_actor_location()+unreal.Vector(0,0,96)
    enemy.set_actor_location(start,False,True)
    enemy.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(start,points[1].get_actor_location()+unreal.Vector(0,0,96)),False)
    for i in range(1,5):
        enemy.set_editor_property('Moving Point_'+str(i),points[i])
        enemy.set_editor_property('Wait_'+str(i),1.)
    for key,value in [('3?',True),('4?',True),('Station?',False),('bDisappearAtFourthPoint',True)]:enemy.set_editor_property(key,value)
    assert enemy.get_editor_property('PatrolIndex')==0 and not enemy.get_editor_property('bPatrolRouteFinished')
    expected=snapshot();allowed={a.get_name() for a in points}|{enemy.get_name()}
    assert all(expected[n]==v for n,v in before.items() if n not in allowed),'Unrelated actor changed'
    enemy_name=enemy.get_name();names=[a.get_name() for a in points]
    assert editor.save_current_level() and editor.load_level('/Game/'+level)
    assert snapshot()==expected
    reloaded={a.get_name():a for a in api.get_all_level_actors()};enemy=reloaded[enemy_name]
    assert [enemy.get_editor_property('Moving Point_'+str(i)).get_name() for i in range(1,5)]==names[1:]
    assert enemy.get_editor_property('bDisappearAtFourthPoint')
    report['maps'].append({'map':level,'enemy':enemy_name,'spawn':enemy.get_actor_location().to_tuple(),
        'points':[{'name':n,'label':reloaded[n].get_actor_label(),'position':reloaded[n].get_actor_location().to_tuple()} for n in names],'saved_reloaded':True,'unrelated_actors_unchanged':True})
report['passed']=True
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('KITCHEN_PATROL_CONFIG '+str(out/'report.json'))
