import unreal as u,time,traceback
from pathlib import Path
# Use -ExecutePythonScript with MapBlueprintAuthoring enabled and -PCGray for the graybox.
# All gameplay frames go to an external, per-run temporary directory.
import tempfile
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert not Path(tempfile.gettempdir()).resolve().is_relative_to(root)
out=Path(tempfile.mkdtemp(prefix="RE01_StudyPower_"))
u.log('STUDYPC frames '+str(out))
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
level='LVL_LevelBuild_Graybox' if 'PCGray' in u.SystemLibrary.get_command_line() else 'LVL_LevelBuild'
assert editor.load_level('/Game/'+level)
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic()
task=None
def verify(world,p):
    assert u.GameplayStatics.get_current_level_name(world)==level
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor)
    pc=u.GameplayStatics.get_player_controller(world,0)
    cam=u.GameplayStatics.get_player_camera_manager(world,0)
    next(x for x in actors if x.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
    a,=[a for a in actors if a.get_class().get_name()=='BP_StudyComputer_C']
    assert {'Monitor','Tower','Keyboard'} <= {c.get_name() for c in a.get_components_by_class(u.StaticMeshComponent)}
    assert len([a for a in actors if a.get_class().get_name() in ['BP_StudyWhiteboard_C','BP_StudyPaperBoard_C']])==2
    for s in ['t.MaxFPS 30','DisableAllScreenMessages']:u.SystemLibrary.execute_console_command(world,s)
    def wait(t):
        end=time.monotonic()+t
        while time.monotonic()<end:yield
    def view(x,y,t,label):
        p.set_actor_location(u.Vector(x,y,598.15),False,True)
        yield from wait(.25)
        pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),t))
        yield from wait(.35)
        pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(cam.get_camera_location(),t))
        yield from wait(.75)
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
        u.log('STUDYPC '+label+' '+str(cam.get_camera_location().to_tuple()))
    yield from wait(.4)
    p.get_component_by_class(u.CharacterMovementComponent).disable_movement()
    prompt=a.get_component_by_class(u.TextRenderComponent)
    target=u.MathLibrary.transform_location(a.get_actor_transform(),u.Vector(0,20.7,24.5))
    close=u.MathLibrary.transform_location(a.get_actor_transform(),u.Vector(0,67,24.5))
    def widgets():
        return [w.get_class().get_name() for w in u.WidgetLibrary.get_all_widgets_of_class(world,u.UserWidget,True)]
    def press():
        u.MenuValidationLibrary.set_player_key(pc,'E',True)
        yield from wait(.12)
        u.MenuValidationLibrary.set_player_key(pc,'E',False)
    def dist(v):return (v-cam.get_camera_location()).length()
    yield from view(700,980,target,'far')
    assert not prompt.is_visible()
    yield from press()
    assert pc.get_view_target()==p and not pc.is_move_input_ignored()
    yield from view(400,1204,u.Vector(509,1270,596),'miss')
    assert not prompt.is_visible()
    yield from view(400,1204,target,'aim')
    u.log('STUDYPC prompt=%s view=%s widgets=%s'%(prompt.is_visible(),pc.get_view_target().get_name(),widgets()))
    assert prompt.is_visible()
    hud=next(w for w in u.WidgetLibrary.get_all_widgets_of_class(world,u.UserWidget,True) if w.get_class().get_name()=='UI_Shooter_C')
    state=hud.get_visibility()
    orig=cam.get_camera_location()
    arrival=None
    leave=None
    now=lambda:u.GameplayStatics.get_time_seconds(world)
    begin=now()
    yield from press()
    for sec,label in [(.27,'in'),(.85,'hold'),(2.42,'still'),(2.85,'out'),(3.42,'notice'),(5.45,'ready')]:
        while now()-begin<sec:
            if arrival is None and dist(close)<.1:arrival=now()-begin
            if arrival is not None and leave is None and dist(close)>.1:
                leave=now()-begin
                u.log('STUDYPC stationary=%.3fs'%(leave-arrival))
                assert 1.90<leave-arrival<2.12
            yield
        assert u.MenuValidationLibrary.capture_gameplay_frame(p,str(out/(level+'_'+label+'.png')))
        locked=pc.is_move_input_ignored() and pc.is_look_input_ignored()
        notice='WBP_NoPower_C' in widgets()
        u.log('STUDYPC %.3f %s %s lock=%s notice=%s prompt=%s view=%s'%(now()-begin,label,cam.get_camera_location().to_tuple(),locked,notice,prompt.is_visible(),pc.get_view_target().get_name()))
        assert hud.get_visibility()==(u.SlateVisibility.COLLAPSED if sec<3 else state)
        assert notice==(label=='notice')
        assert prompt.is_visible()==(label=='ready')
        if sec<3:
            assert locked
            if label in ('hold','still'):assert dist(close)<.5 and pc.get_view_target()==a
            else:assert dist(close)>2 and dist(orig)>2
        else:assert not pc.is_move_input_ignored() and not pc.is_look_input_ignored() and dist(orig)<1 and pc.get_view_target()==p
        if label=='hold':yield from press()
    assert arrival and leave
    yield from view(495,1230,target,'back')
    assert not prompt.is_visible()
    yield from press()
    assert pc.get_view_target()==p and not pc.is_move_input_ignored()
    key=next(x for x in actors if x.get_name()=='BP_Key_C_2')
    mesh=next(c for c in key.get_components_by_class(u.StaticMeshComponent) if c.get_name()=='Cube')
    target=u.MathLibrary.transform_location(mesh.get_world_transform(),u.Vector(-9,4,0))
    yield from view(680,1280,target,'key')
    assert key.get_component_by_class(u.TextRenderComponent).is_visible()
    u.MenuValidationLibrary.set_player_key(pc,'E',True)
    yield from wait(.15)
    u.MenuValidationLibrary.set_player_key(pc,'E',False)
    yield from wait(.4)
    assert not u.SystemLibrary.is_valid(key)
    u.log('STUDYPC PASS '+level+' monitor, timing, return, two boards and E key pickup')
def end():
    u.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    u.SystemLibrary.quit_editor()
def tick(dt):
    global task
    try:
        assert time.monotonic()-start<70
        if task is None:
            world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            p=u.GameplayStatics.get_player_character(world,0) if world else None
            if not p:return
            task=verify(world,p)
        next(task)
    except StopIteration:end()
    except Exception:u.log_error(traceback.format_exc());end()
handle=u.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
