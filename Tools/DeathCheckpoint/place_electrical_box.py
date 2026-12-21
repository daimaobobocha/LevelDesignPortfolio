"""Place a decorative electrical cabinet beside the eastern locked exterior door."""
import unreal,json,shutil,time
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/ElectricalBox';out.mkdir(exist_ok=True)
backup=out/('Before_'+time.strftime('%Y%m%d_%H%M%S'));backup.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls=unreal.load_class(None,'/Game/Props/ElectricalBox/BP_ElectricalBox.BP_ElectricalBox_C');assert cls
def snapshot():
    rows={}
    for a in actors.get_all_level_actors():
        d={'class':a.get_class().get_path_name(),'position':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple(),'materials':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}}
        for p in ['DoorIndex','KeyIndex','Unlocked?']:
            try:d[p]=a.get_editor_property(p)
            except Exception:pass
        rows[a.get_name()]=d
    return rows
report={'maps':[],'backup':str(backup)}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    shutil.copy2(root/'Content'/(name+'.umap'),backup/(name+'.umap'))
    assert editor.load_level('/Game/'+name)
    before=snapshot();allactors=actors.get_all_level_actors()
    door=next(a for a in allactors if a.get_name()=='BP_Door_WithKey_C_2')
    assert door.get_editor_property('DoorIndex')==0 and (door.get_actor_location()-unreal.Vector(1977,221,200)).length()<1
    existing=[a for a in allactors if a.get_class()==cls];assert len(existing)<=1
    box=existing[0] if existing else actors.spawn_actor_from_class(cls,unreal.Vector(1959.5,-25,350),unreal.Rotator(pitch=0,yaw=180,roll=0))
    box.set_actor_location(unreal.Vector(1959.5,-25,350),False,True);box.set_actor_rotation(unreal.Rotator(pitch=0,yaw=180,roll=0),False)
    box.set_actor_label('Electrical Box - Main Exit');box.set_folder_path('Props/Electrical');box.set_editor_property('tags',['MainExitElectricalBox'])
    c,e=box.get_actor_bounds(False)
    assert c.x+e.x<1960.1 and c.y+e.y<10 and c.z-e.z>200
    after=snapshot()
    assert all(before[n]==after[n] for n in before if n!=box.get_name())
    assert len(after)==len(before)+(0 if existing else 1)
    assert editor.save_current_level()
    report['maps'].append({'map':name,'door':door.get_name(),'position':box.get_actor_location().to_tuple(),'rotation':box.get_actor_rotation().to_tuple(),'other_actors_unchanged':True})
assert report['maps'][0]['position']==report['maps'][1]['position']
assert report['maps'][0]['rotation']==report['maps'][1]['rotation']
report['passed']=True
(out/'placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
