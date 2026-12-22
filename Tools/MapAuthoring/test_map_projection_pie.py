"""Validate saved map BPs against a real UE top-down camera basis in disposable PIE.

Use -MapProjectionAutoTest -ExecutePythonScript=".../test_map_projection_pie.py"
for a background run. Never saves assets or test-player teleports.
"""
import json, time, traceback
from pathlib import Path
import unreal

root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
layout=json.loads((root/'Tools/MapAuthoring/Generated/Exploration/exploration_layout.json').read_text())
report=root/'Saved/MapAuthoring/projection_pie_results.json'
result={'checks':[]}
started=time.monotonic()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
auto_run='MapProjectionAutoTest' in unreal.SystemLibrary.get_command_line()
if auto_run: unreal.EditorPythonScripting.set_keep_python_script_alive(True)

def check(name,value):
    result['checks'].append({'name':name,'passed':bool(value)})
    if not value: raise AssertionError(name)

def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    editor.editor_request_end_play()
    report.write_text(json.dumps(result,indent=2),encoding='utf-8')
    unreal.log('MAP_PROJECTION_TEST '+json.dumps(result))
    if auto_run:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        unreal.SystemLibrary.quit_editor()

def child(panel,name):
    return next(w for w in panel.get_all_children() if w.get_name()==name)

def pos(w): return w.get_editor_property('slot').get_position()

def near(a,b,tolerance=.01): return abs(a[0]-b[0])<tolerance and abs(a[1]-b[1])<tolerance

def tick(dt):
    try:
        world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        player=unreal.GameplayStatics.get_player_character(world,0) if world else None
        if not player:
            if time.monotonic()-started>45: raise RuntimeError('PIE did not start')
            return
        inputs=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.load_class(None,'/Game/UI/Map/BP_FullMapInput.BP_FullMapInput_C'))
        menus=unreal.GameplayStatics.get_all_actors_of_class(world,unreal.load_class(None,'/Game/UI/Menu/BP_MenuInput.BP_MenuInput_C'))
        if menus: menus[0].get_editor_property('MenuWidget').call_method('ResumeGame')
        inputs[0].call_method('ToggleMap')
        widget=inputs[0].get_editor_property('MapWidget')
        marker=widget.get_editor_property('PlayerMarker')
        switch=widget.get_editor_property('FloorSwitcher')
        half=player.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()

        # An independent camera basis from UE, not the renderer's project() formula.
        # Pitch down from above; yaw keeps +Y at the top of the existing page.
        camera=unreal.Rotator(pitch=-90,yaw=90,roll=0)
        right=unreal.MathLibrary.get_right_vector(camera)
        up=unreal.MathLibrary.get_up_vector(camera)
        forward=unreal.MathLibrary.get_forward_vector(camera)
        check('Reference camera looks down from above',forward.z<-.999)
        def reference(x,y):
            dx,dy=x-800,y-175
            return (348+(dx*right.x+dy*right.y)*.24,390-(dx*up.x+dy*up.y)*.24)
        def at(x,y,floor):
            player.set_actor_location(unreal.Vector(x,y,(202 if floor==1 else 502)+half),False,True)
            widget.call_method('RefreshMap')
            xy=marker.get_editor_property('render_transform').translation
            return (xy.x,xy.y)

        for floor in (1,2):
            a=at(440,1180,floor); b=at(1470,1180,floor); c=at(440,600,floor)
            check(f'{floor}F has correct handedness relative to UE camera',
                  near(a,reference(440,1180)) and near(b,reference(1470,1180)) and near(c,reference(440,600))
                  and b[0]<a[0] and c[1]>a[1])

        for room in layout['rooms']:
            rid=room['id']; anchor=room['anchor']; expected=reference(*anchor)
            panel=widget.get_editor_property('RoomPanel_'+str(rid))
            label=child(panel,'RoomName_'+str(rid))
            image=child(panel,'RoomImage_'+str(rid))
            pp,lp=pos(panel),pos(label)
            label_size=label.get_editor_property('slot').get_size()
            actual=at(*anchor,room['floor'])
            size=panel.get_editor_property('slot').get_size()
            image_size=image.get_editor_property('slot').get_size()
            scale=label.get_editor_property('render_transform').scale
            check(f'Room {rid}: marker, label and tile agree with top-down camera',
                  near(actual,expected) and near((pp.x+lp.x+label_size.x/2,pp.y+lp.y+label_size.y/2),expected)
                  and 0<=actual[0]-pp.x<=size.x and 0<=actual[1]-pp.y<=size.y
                  and near((size.x,size.y),(image_size.x,image_size.y))
                  and switch.get_active_widget_index()==room['floor']-1 and scale.x>0 and scale.y>0)

        side_index=0
        for door in layout['doors']:
            x,y,_=door['location']
            for side in door['sides']:
                mark=widget.get_editor_property('DoorMarker_%02d'%side_index)
                side_index+=1
                size=mark.get_editor_property('slot').get_size(); p=pos(mark)
                # Narrow vertical marks border an X-facing door; horizontal marks a Y-facing door.
                nx,ny=(1,0) if side['size'][0]<side['size'][1] else (0,1)
                expected=reference(x+nx*side['sign']*22,y+ny*side['sign']*22)
                check(f"{door['name']} room {side['room']}: marker remains on correct door side",
                      near((p.x+size.x/2,p.y+size.y/2),expected))

        # A visible room name remains an ordinary positive-scale UMG text widget.
        for floor in (1,2):
            layer=switch.get_widget_at_index(floor-1)
            scale=layer.get_editor_property('render_transform').scale
            check(f'{floor}F container is not negatively scaled',scale.x>0 and scale.y>0)
        widget.call_method('CloseMap')
        check('Projection checks leave game unpaused',not unreal.GameplayStatics.is_game_paused(world))
        result['passed']=True; finish()
    except Exception:
        result['passed']=False; result['error']=traceback.format_exc(); finish()

handle=unreal.register_slate_post_tick_callback(tick)
if not editor.is_in_play_in_editor(): editor.editor_request_begin_play()
