"""Temporary PIE patrol trial using the enemy's existing Blueprint movement."""
import unreal,time,json,tempfile,math
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_EnemyPatrolProbe_'))
report={'output':str(out),'samples':[],'arrivals':[]}
state={'start':time.monotonic(),'ready':0}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
POINTS=[(955,519,200),(1474,303,200),(1527,944,200)]
actors_api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
action_cls=unreal.load_class(None,'/Game/Actors/BP_Action.BP_Action_C')
enemy_cls=unreal.load_class(None,'/Game/FirstPerson/Blueprints/BP_Enemy_v2.BP_Enemy_v2_C')
points=[]
for pos in POINTS:
    points.append(actors_api.spawn_actor_from_class(action_cls,unreal.Vector(*pos)))
preview_enemy=actors_api.spawn_actor_from_class(enemy_cls,unreal.Vector(810,519,296))
for i,a in enumerate(points):
    preview_enemy.set_editor_property('Moving Point_'+str(i+1),a)
    preview_enemy.set_editor_property('Wait_'+str(i+1),1.0)
preview_enemy.set_editor_property('3?',True);preview_enemy.set_editor_property('4?',False);preview_enemy.set_editor_property('Station?',False)
enemy_name=preview_enemy.get_name()

def scenario(world,player):
    report['map']=unreal.GameplayStatics.get_current_level_name(world)
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    enemy=next(a for a in actors if a.get_name()==enemy_name)
    state['enemy']=enemy
    yield 1
    report['controller']=str(enemy.get_controller())
    begin=time.monotonic();last_index=0
    while time.monotonic()-begin<55:
        p=enemy.get_actor_location();index=enemy.get_editor_property('PatrolIndex')
        row={'time':round(time.monotonic()-begin,2),'position':p.to_tuple(),'index':index,'state':str(enemy.get_editor_property('EnemyState')),'moving':enemy.get_editor_property('IsPatrolMoving')}
        report['samples'].append(row)
        if index!=last_index:
            d=math.hypot(p.x-POINTS[last_index][0],p.y-POINTS[last_index][1])
            report['arrivals'].append({'point':last_index+1,'distance':d,'time':row['time']})
            assert d<75,'Index changed away from target'
            last_index=index
        if [r['point'] for r in report['arrivals']]==[1,2,3,1]:
            report['passed']=True;return
        yield .1
    raise RuntimeError('Enemy did not complete 1 -> 2 -> 3 -> 1')

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (out/'report.json').write_text(json.dumps(report,indent=2))
    unreal.log('ENEMY_PATROL_PROBE '+str(out/'report.json'))
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()

def tick(dt):
    if time.monotonic()<state['ready']:return
    try:
        if time.monotonic()-state['start']>90:raise RuntimeError('PIE timeout')
        if 'run' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            player=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not player:return
            state['run']=scenario(world,player)
        state['ready']=time.monotonic()+next(state['run'])
    except StopIteration:finish()
    except Exception:
        import traceback
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
