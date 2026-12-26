import unreal,json,tempfile,time
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_EnemySoundProbe_'));report={};state={'start':time.monotonic()}
bs=unreal.load_asset('/Game/Gameplay/EnemyFootsteps/BS_EnemyFootsteps')
report['samples']=[{'asset':s.get_editor_property('animation').get_path_name(),'value':str(s.get_editor_property('sample_value')),'notifies':len(unreal.AnimationLibrary.get_animation_notify_events(s.get_editor_property('animation')))} for s in bs.get_editor_property('sample_data')]
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
# This isolated PIE scenario starts after the bathroom crossing. Never save this override.
next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.actor_has_tag('LivingRoomPatrol')).set_editor_property('bWaitForBathroomExit',False)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def done():
    (out/'report.json').write_text(json.dumps(report,indent=2));unreal.log('ENEMY_SOUND_PROBE '+str(out/'report.json'))
    unreal.unregister_slate_post_tick_callback(handle);editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if not world:return
        actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
        if 'enemy' not in state:
            state['enemy']=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'))
            next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
        e=state['enemy'];mesh=e.get_component_by_class(unreal.SkeletalMeshComponent)
        mesh.set_editor_property('visibility_based_anim_tick_option',unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        now=unreal.GameplayStatics.get_time_seconds(world)
        if now<3:return
        anim=mesh.get_anim_instance()
        report['anim']={p:str(anim.get_editor_property(p)) for p in ('GroundSpeed','ShouldMove','IsFalling','Velocity','Direction')}
        report['health']=e.get_editor_property('Health');report['speed']=e.get_velocity().length()
        report['grounded']=e.get_component_by_class(unreal.CharacterMovementComponent).is_moving_on_ground()
        report['before']=e.get_editor_property('LastEnemyFootstepTime')
        e.call_method('PlayEnemyFootstep',args=('foot_l',))
        report['after']=e.get_editor_property('LastEnemyFootstepTime')
        report['audio']=[{'sound':str(c.get_editor_property('sound')),'playing':c.is_playing()} for c in e.get_components_by_class(unreal.AudioComponent)]
        done()
    except Exception:
        import traceback
        report['error']=traceback.format_exc();done()
handle=unreal.register_slate_post_tick_callback(tick);editor.editor_request_begin_play()
