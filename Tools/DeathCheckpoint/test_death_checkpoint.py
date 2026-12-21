"""Exercise saved Blueprints in disposable PIE, without saving map changes."""
import unreal, time, json, traceback
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
gray='CheckpointGraybox' in unreal.SystemLibrary.get_command_line()
render='CheckpointRender' in unreal.SystemLibrary.get_command_line()
report={'map':'LVL_LevelBuild_Graybox' if gray else 'LVL_LevelBuild','checks':[]}
state={'stage':0,'ready':0,'start':time.monotonic()}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    report['checks'].append({'name':name,'passed':bool(value)})
    assert value,name

def step(stage,delay=.4):state.update(stage=stage,ready=time.monotonic()+delay)
def dead():return state['checkpoint'].get_editor_property('bIsDead')
def widget():return state['checkpoint'].get_editor_property('DeathWidget')
def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    (root/('Saved/DeathCheckpoint/test_'+report['map']+('.render' if render else '')+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        if time.monotonic()-state['start']>90:raise RuntimeError('Test timeout')
        if time.monotonic()<state['ready']:return
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:return
        s=state['stage']
        if s==0:
            actors=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.Actor)
            cp=[a for a in actors if a.get_class().get_name()=='BP_CheckpointStart_C']
            hz=[a for a in actors if a.get_class().get_name()=='BP_DeathCylinder_C']
            check('One start checkpoint and one lethal cylinder',len(cp)==1 and len(hz)==1)
            menu=next(a for a in actors if a.get_class().get_name()=='BP_MenuInput_C')
            state.update(checkpoint=cp[0],hazard=hz[0],menu=menu,player=player,pc=unreal.GameplayStatics.get_player_controller(world,0))
            report['initial_player']=str(player.get_actor_location()); report['checkpoint']=str(cp[0].get_actor_location()); report['hazard']=str(hz[0].get_actor_location())
            check('Checkpoint at original game start',(cp[0].get_actor_location()-player.get_actor_location()).length()<5)
            check('Cylinder 3m forward of spawn',abs((hz[0].get_actor_location()-cp[0].get_actor_location()).length()-300)<1)
            check('Start menu still works',menu.get_editor_property('MenuWidget').is_in_viewport() and unreal.GameplayStatics.is_game_paused(world))
            menu.get_editor_property('MenuWidget').call_method('ResumeGame')
            state['movement']=player.get_component_by_class(unreal.CharacterMovementComponent)
            state['weapons']=list(player.get_editor_property('Owned Weapons'))
            state['parent']=player.get_class().get_name()
            report['spawn']=str(cp[0].get_actor_location());report['hazard']=str(hz[0].get_actor_location())
            step(10 if render else 1,2 if render else .4)
        elif s==10:
            state['capture']=unreal.AutomationLibrary.take_high_res_screenshot(1280,720,str(root/'Saved/DeathCheckpoint/cylinder_at_start.png'),delay=.2)
            step(11,2)
        elif s==11:
            if state['capture'] and not state['capture'].is_task_done():return
            step(1)
        elif s==1:
            check('Player safe at checkpoint',not dead() and player.get_editor_property('Current HP')>0)
            # Start outside the cylinder. Moving into it must generate a real overlap.
            player.set_actor_location(state['hazard'].get_actor_location(),False,True)
            step(2)
        elif s==2:
            check('Contact cylinder invokes death',dead())
            check('Health zero',player.get_editor_property('Current HP')==0)
            check('Death screen visible and game paused',widget().is_in_viewport() and unreal.GameplayStatics.is_game_paused(world))
            check('Movement disabled',state['movement'].movement_mode==unreal.MovementMode.MOVE_NONE)
            check('Cursor shown',state['pc'].get_editor_property('show_mouse_cursor'))
            state['death_widget']=widget()
            if render:check('Render actual death widget',unreal.MenuValidationLibrary.render_menu(widget(),str(root/'Saved/DeathCheckpoint/death_screen.png')))
            for key in ['Escape','Tilde','M']:
                check(key+' consumed on death screen',unreal.MenuValidationLibrary.dispatch_widget_key(widget(),key))
            check('Pause/map shortcuts do not dismiss death',dead() and widget().is_in_viewport() and unreal.GameplayStatics.is_game_paused(world))
            state['checkpoint'].call_method('HandleDeath')
            check('Repeated death does not duplicate widget',widget()==state['death_widget'])
            check('Enter handled',unreal.MenuValidationLibrary.dispatch_widget_key(widget(),'Enter'))
            step(3)
        elif s==3:
            check('Respawn clears death and unpauses',not dead() and not unreal.GameplayStatics.is_game_paused(world))
            check('Death widget removed',not state['death_widget'].is_in_viewport())
            check('Full health restored',player.get_editor_property('Current HP')==player.get_editor_property('Max HP'))
            check('Same character and inventory preserved',player==state['player'] and list(player.get_editor_property('Owned Weapons'))==state['weapons'])
            check('Returned to checkpoint',(player.get_actor_location()-state['checkpoint'].get_actor_location()).length()<5)
            check('Walking restored',state['movement'].movement_mode==unreal.MovementMode.MOVE_WALKING)
            check('Mouse recaptured',not state['pc'].get_editor_property('show_mouse_cursor'))
            state['respawn_time']=unreal.GameplayStatics.get_time_seconds(world)
            step(4,6)
        elif s==4:
            check('No old delayed destruction',unreal.SystemLibrary.is_valid(state['player']) and not dead())
            check('Game time advances after respawn',unreal.GameplayStatics.get_time_seconds(world)-state['respawn_time']>5)
            player.set_actor_location(state['hazard'].get_actor_location(),False,True)
            step(5)
        elif s==5:
            check('Second contact kills again',dead() and widget().is_in_viewport())
            check('R handled',unreal.MenuValidationLibrary.dispatch_widget_key(widget(),'R'))
            step(6)
        elif s==6:
            check('Second respawn works',not dead() and player.get_editor_property('Current HP')==player.get_editor_property('Max HP'))
            state['menu'].call_method('TogglePause')
            check('Pause menu still works after respawn',unreal.GameplayStatics.is_game_paused(world) and state['menu'].get_editor_property('MenuWidget').is_in_viewport())
            state['menu'].get_editor_property('MenuWidget').call_method('ResumeGame')
            report['passed']=True;finish()
    except Exception:
        report.update(passed=False,error=traceback.format_exc());finish()
handle=unreal.register_slate_post_tick_callback(tick)
editor.editor_request_begin_play()
