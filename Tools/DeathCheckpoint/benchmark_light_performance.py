"""Compare previous medium shadows (LOD 0 / 4 samples) with shipped 0.5 / 2.

Disposable PIE only; no level/assets saved. CSV and screenshots outside repo.
Run with -csvGpuStats -EnablePlugins=MapBlueprintAuthoring.
"""
import unreal,time,json,os
from pathlib import Path
out=Path('D:/UE_PerfReports')/time.strftime('%Y%m%d_%H%M%S');out.mkdir(parents=True,exist_ok=True)
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
state={'ready':time.monotonic(),'start':time.monotonic()};report={'output':str(out),'captures':[]}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
views=[('living',(1320,600,300),(1100,100,360)),('study',(510,1100,600),(730,1280,650)),('stairs',(1480,-280,300),(850,-600,450))]
def scenario(world,p):
    actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
    next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    pc=unreal.GameplayStatics.get_player_controller(world,0);camera=unreal.GameplayStatics.get_player_camera_manager(world,0)
    p.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
    def cmd(c):unreal.SystemLibrary.execute_console_command(world,c)
    for c in ('r.VSync 0','t.MaxFPS 0','r.ScreenPercentage 100','DisableAllScreenMessages'):cmd(c)
    ray='r.Shadow.Virtual.SMRT.SamplesPerRayLocal';original=unreal.SystemLibrary.get_console_variable_int_value(ray)
    lod='r.Shadow.Virtual.ResolutionLodBiasLocal';original_lod=unreal.SystemLibrary.get_console_variable_float_value(lod)
    report['startup_lod']=original_lod
    assert original==2 and original_lod==.5, 'Saved medium shadow settings did not load'
    report['vsm_enabled']=unreal.SystemLibrary.get_console_variable_int_value('r.Shadow.Virtual.Enable')
    report.update(map=unreal.GameplayStatics.get_current_level_name(world),startup_samples=original,shadow_quality=unreal.SystemLibrary.get_console_variable_int_value('sg.ShadowQuality'),screen_percentage=100,
                  baseline={'lod_bias_local':0,'samples_per_ray_local':4},candidate={'lod_bias_local':.5,'samples_per_ray_local':2})
    for name,pos,target in views:
        p.set_actor_location(unreal.Vector(*pos),False,True);yield .4
        pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(camera.get_camera_location(),unreal.Vector(*target)));yield 3
        for i,mode in enumerate(('before','candidate','candidate','before')):
            cmd(ray+' '+str(2 if mode=='candidate' else 4))
            cmd(lod+' '+str(.5 if mode=='candidate' else 0))
            yield 1.5
            filename=out/f'{name}_{i}_{mode}.csv'
            rel=os.path.relpath(filename,root/'Saved/Profiling/CSV').replace('\\','/')
            cmd('csvprofile STARTFILE='+rel);cmd('csvprofile FRAMES=180')
            while not filename.exists() or filename.stat().st_size==0:yield .5
            yield .3
            report['captures'].append({'view':name,'mode':mode,'csv':str(filename)})
            if i<2:
                unreal.MenuValidationLibrary.capture_gameplay_frame(p,str(out/f'{name}_{mode}.png'))
    cmd(ray+' '+str(original));cmd(lod+' '+str(original_lod))
    report['passed']=True

def finish():
    unreal.unregister_slate_post_tick_callback(handle);editor.editor_request_end_play()
    (out/'report.json').write_text(json.dumps(report,indent=2));unreal.log('LIGHT_PERF_RESULT '+json.dumps(report))
    unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    if time.monotonic()<state['ready']:return
    try:
        if time.monotonic()-state['start']>220:raise RuntimeError('Benchmark timeout')
        if 'run' not in state:
            world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world();p=unreal.GameplayStatics.get_player_character(world,0) if world else None
            if not p:return
            state['run']=scenario(world,p)
        state['ready']=time.monotonic()+next(state['run'])
    except StopIteration:finish()
    except Exception:
        import traceback
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
