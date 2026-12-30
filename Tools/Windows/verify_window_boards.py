import unreal, json, time, traceback, tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01-WindowBoards-'))
unreal.log('Window board verification output: '+str(out))
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
views=[('F1_West',(240,570,390),(40,570,360)),('F2_West',(40,1250,690),(-150,1250,660)),('F2_North',(960,1450,690),(960,1650,660))]
views.extend([('F1_East',(1395,235,394),(1980,150,344)),('F2_East',(1545,1260,675),(2120,1280,650))])
state={'map':0,'view':0,'task':None,'loaded':False}
report={'maps':{}}
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    (out/'verification.json').write_text(json.dumps(report,indent=2))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()
def tick(dt):
    # Map changes and high-res captures can pump nested Slate ticks.
    if state.get('busy'): return
    state['busy']=True
    try:
        if time.monotonic() < state.get('ready',0): return
        if state['task'] and not state['task'].is_task_done(): return
        if state.get('camera'):
            sub.destroy_actor(state.pop('camera'))
        if state['map']==2:
            assert report['maps'][maps[0]] == report['maps'][maps[1]], 'Maps have different board transforms or assets'
            report['passed']=True
            finish(); return
        name=maps[state['map']]
        if not state['loaded']:
            assert editor.load_level('/Game/'+name)
            actors=sub.get_all_level_actors()
            boards=[a for a in actors if any(str(t).startswith('WindowBoards_') for t in a.tags)]
            assert len(boards)==42
            labels={a.get_actor_label() for a in boards}
            for window in ('F1_East_M140','F1_East_410','F2_East_1120','F2_East_1480'):
                for number in range(1,4):
                    assert f'Window Boards - {window} - {number}' in labels
            original=[a for a in actors if a.get_actor_label() in ['Box Brush'+str(i) for i in range(344,353)]]
            assert len(original)==9
            rows=[]
            for a in boards:
                c=a.get_component_by_class(unreal.StaticMeshComponent)
                assert c.static_mesh and c.static_mesh.get_num_triangles(0)>0
                assert str(c.get_collision_profile_name())=='BlockAll'
                origin,extent=a.get_actor_bounds(False)
                assert max(extent.to_tuple())>75 and min(extent.to_tuple())>4
                rows.append({'label':a.get_actor_label(),'location':[round(v,3) for v in a.get_actor_location().to_tuple()],'rotation':[round(v,3) for v in a.get_actor_rotation().to_tuple()],'scale':[round(v,3) for v in a.get_actor_scale3d().to_tuple()],'mesh':c.static_mesh.get_path_name()})
            report['maps'][name]=sorted(rows,key=lambda r:r['label'])
            state['loaded']=True
        if state['view']==len(views):
            state.update(map=state['map']+1,view=0,loaded=False,task=None)
            return
        label,xyz,target=views[state['view']]
        pos=unreal.Vector(*xyz)
        camera=sub.spawn_actor_from_class(unreal.CameraActor,pos,unreal.MathLibrary.find_look_at_rotation(pos,unreal.Vector(*target)))
        unreal.AutomationLibrary.set_editor_viewport_view_mode(unreal.ViewModeIndex.VMI_UNLIT)
        state['camera']=camera
        state['task']=unreal.AutomationLibrary.take_high_res_screenshot(1000,750,str(out/(name+'_'+label+'.png')),camera=camera,delay=0.3)
        state['ready']=time.monotonic()+1.5
        state['view']+=1
    except Exception:
        report.update(passed=False,error=traceback.format_exc()); finish()
    finally:
        state['busy']=False
handle=unreal.register_slate_post_tick_callback(tick)
