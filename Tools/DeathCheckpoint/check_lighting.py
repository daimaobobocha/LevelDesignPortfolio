"""Disposable PIE visual audit at fixed viewpoints in either map. Does not save assets."""
import unreal,time,json,traceback,tempfile
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
cmd=unreal.SystemLibrary.get_command_line()
gray='LightingGraybox' in cmd
phase='after' if 'LightingAfter' in cmd else 'before'
shots=Path(tempfile.mkdtemp(prefix='RE01_Lighting_'+phase+'_'))
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','phase':phase,'views':[],'settings':{},'lights':[]}
views=[
 ('study',(430,1000,598.15),(796,1280,670)),
 ('living_safe',(1740,410,298.15),(1890,410,330)),
 ('stairs',(1250,-100,298.15),(650,-150,540)),
 ('garage',(1850,-700,298.15),(1400,-900,350)),
 ('upstairs_bedroom',(1050,1350,598.15),(1500,1260,650)),
 ('balcony',(350,1580,598.15),(800,1580,650)),
 ('candle_room',(430,1250,298.15),(300,950,270)),
 ('side_room',(400,450,298.15),(440,230,350)),
 ('dark_corridor',(-80,850,598.15),(-80,300,650)),
]
state={'stage':0,'ready':0,'start':time.monotonic(),'view':0}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
def step(n,d=.5):state.update(stage=n,ready=time.monotonic()+d)
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    out=root/'Saved/LightingAudit';out.mkdir(exist_ok=True)
    (out/(phase+'_'+report['map']+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    editor.editor_request_end_play();unreal.EditorPythonScripting.set_keep_python_script_alive(False);unreal.SystemLibrary.quit_editor()
def tick(dt):
    try:
        if time.monotonic()-state['start']>120:raise RuntimeError('Lighting check timeout')
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            unreal.MenuValidationLibrary.dispatch_widget_key(menu.get_editor_property('MenuWidget'),'Enter')
            state.update(player=player,pc=unreal.GameplayStatics.get_player_controller(world,0),camera=unreal.GameplayStatics.get_player_camera_manager(world,0))
            for a in actors:
                for c in a.get_components_by_class(unreal.LightComponent):
                    row={'actor':a.get_name(),'component':c.get_name(),'class':c.get_class().get_name(),'position':c.get_world_location().to_tuple()}
                    for prop in ['intensity','attenuation_radius','source_radius','cast_shadows','visible']:
                        try:row[prop]=c.get_editor_property(prop)
                        except Exception:pass
                    report['lights'].append(row)
            for cv in ['sg.ShadowQuality','sg.AntiAliasingQuality','r.AntiAliasingMethod','r.Shadow.Virtual.MaxPhysicalPages','r.Shadow.Virtual.OnePassProjection.MaxLightsPerPixel','r.Shadow.Virtual.SMRT.RayCountLocal','r.Shadow.Virtual.SMRT.SamplesPerRayLocal','r.TSR.ShadingRejection.Flickering']:
                report['settings'][cv]=unreal.SystemLibrary.get_console_variable_int_value(cv)
            for cv in ['r.ScreenPercentage','r.Shadow.Virtual.ResolutionLodBiasLocal']:
                report['settings'][cv]=unreal.SystemLibrary.get_console_variable_float_value(cv)
            player.get_component_by_class(unreal.CharacterMovementComponent).disable_movement()
            # This is a lighting audit, not an interaction/progression test.
            control=player.get_component_by_class(unreal.DarkAreaFlashlightComponent)
            state['pickup']=next(a for a in actors if a.get_class().get_name()=='BP_FlashLight_C')
            state['pickup_body']=next(c for c in state['pickup'].get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Sphere')
            state['control']=control
            approach=unreal.Vector(400,1310,298.15) if gray else state['pickup_body'].get_world_location()+unreal.Vector(0,100,-20)
            player.set_actor_location(approach,False,True)
            unreal.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages');step(10)
        elif s==10:
            state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),state['pickup_body'].get_world_location()));step(11)
        elif s==11:
            assert state['control'].request_flashlight_pickup(state['pickup']),'Diagnostic camera could not aim at pickup'
            step(12)
        elif s==12:
            assert state['control'].get_editor_property('has_collected_flashlight');step(1)
        elif s==1:
            name,pos,target=views[state['view']]
            player.set_actor_location(unreal.Vector(*pos),False,True);step(2)
        elif s==2:
            state['pc'].set_control_rotation(unreal.MathLibrary.find_look_at_rotation(state['camera'].get_camera_location(),unreal.Vector(*views[state['view']][2])));step(3,1.3)
        elif s==3:
            name,pos,target=views[state['view']];p=shots/(name+'.png')
            assert unreal.MenuValidationLibrary.capture_gameplay_frame(player,str(p))
            report['views'].append({'name':name,'screenshot':str(p),'flashlight_on':state['control'].get_editor_property('is_flashlight_on')})
            state['view']+=1
            if state['view']==len(views):report['passed']=True;finish()
            else:step(1,.1)
    except Exception:report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
