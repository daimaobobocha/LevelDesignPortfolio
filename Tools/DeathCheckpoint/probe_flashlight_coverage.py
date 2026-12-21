"""Probe actual saved dark areas and the player's light in disposable PIE."""
import unreal, time, json, traceback
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='CoverageGraybox' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','samples':[]}
state={'stage':0,'ready':0,'start':time.monotonic(),'sample':0}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
samples=[('west_landing',0,0,600),('west_landing_turn_only',0,0,600),
         ('west_corner',0,-280,600),('west_right_branch',200,-430,600),('west_right_branch_end',340,-430,600),
         ('stairs_top',650,-150,600),('stairs_right_corner',510,0,600),('stairs_right_corridor',510,200,600),
         ('west_north_hall',-80,500,600),('outside_ground',-430,1030,196)]

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (root/('Saved/FlashlightCoverage/probe_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()

def later(stage,seconds=.35):state.update(stage=stage,ready=time.monotonic()+seconds)
def tick(dt):
    try:
        if time.monotonic()-state['start']>60:raise RuntimeError('Probe timeout')
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C').get_editor_property('MenuWidget').call_method('ResumeGame')
            state['control']=player.get_component_by_class(unreal.DarkAreaFlashlightComponent)
            state['light']=player.get_component_by_class(unreal.SpotLightComponent)
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            state['pickup']=next(a for a in actors if a.get_class().get_name()=='BP_FlashLight_C')
            later(9)
        elif s==9:
            player.set_actor_location(state['pickup'].get_component_by_class(unreal.StaticMeshComponent).get_world_location(),False,True)
            later(1,.6)
        elif s==1:
            report['pickup_debug']={'player':player.get_actor_location().to_tuple(),'collected':state['control'].get_editor_property('has_collected_flashlight'),'game_time':unreal.GameplayStatics.get_time_seconds(world),'tick':state['control'].is_component_tick_enabled()}
            assert state['control'].get_editor_property('has_collected_flashlight'),'Pickup did not unlock flashlight'
            later(2,0)
        elif s==2:
            if state['sample']==len(samples):report['completed']=True;finish();return
            name,x,y,z=samples[state['sample']]
            player.set_actor_location(unreal.Vector(x,y,z),False,True)
            unreal.GameplayStatics.get_player_controller(world,0).set_control_rotation(unreal.Rotator(0,90 if 'turn_only' in name else 0,0))
            later(3)
        elif s==3:
            c=state['control'];name,x,y,z=samples[state['sample']]
            report['samples'].append({'name':name,'position':[x,y,z],'boxes':c.get_editor_property('active_box_count'),'on':c.get_editor_property('is_flashlight_on'),'visible':state['light'].is_visible(),'collected':c.get_editor_property('has_collected_flashlight')})
            state['sample']+=1;later(2,0)
    except Exception:
        report['error']=traceback.format_exc();finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
