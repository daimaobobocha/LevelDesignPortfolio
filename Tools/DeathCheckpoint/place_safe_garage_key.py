"""Move the existing ID 2 key into the safe and replace its old countertop spot with a toolbox."""
import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/CodeSafe';out.mkdir(exist_ok=True)
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
toolcls=unreal.load_class(None,'/Game/Props/Toolbox/BP_Toolbox.BP_Toolbox_C');assert toolcls
def snapshot():
    result={}
    for a in actors.get_all_level_actors():
        d={'class':a.get_class().get_path_name(),'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple(),'materials':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}}
        for p in ['DoorIndex','KeyIndex','Unlocked?','bUnlocked','CorrectCode']:
            try:d[p]=a.get_editor_property(p)
            except Exception:pass
        result[a.get_name()]=d
    return result
report={'maps':[]}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    assert editor.load_level('/Game/'+name)
    before=snapshot();allactors=actors.get_all_level_actors()
    key=next(a for a in allactors if a.get_name()=='BP_Key_C_1')
    safe=next(a for a in allactors if a.get_class().get_name()=='BP_CodeSafe_C')
    garage=next(a for a in allactors if a.get_name()=='BP_Door_WithKey_C_1')
    assert key.get_editor_property('KeyIndex')==garage.get_editor_property('DoorIndex')==2
    assert safe.get_editor_property('CorrectCode')=='0000' and not safe.get_editor_property('bUnlocked')
    mesh=next(c for c in key.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
    desired=unreal.MathLibrary.transform_location(safe.get_actor_transform(),unreal.Vector(0,0,4.8))
    offset=unreal.MathLibrary.transform_direction(safe.get_actor_transform(),mesh.relative_location)
    key.set_actor_rotation(safe.get_actor_rotation(),False)
    key.set_actor_location(desired-offset,False,True)
    key.attach_to_actor(safe,'None',unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
    key.set_editor_property('RequiredSafe',safe);key.set_editor_property('bRequiresSafeUnlock',True)
    key.set_folder_path('Gameplay/Code Safe')
    mesh=next(c for c in key.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
    key.set_actor_location(key.get_actor_location()+desired-mesh.get_world_location(),False,True)
    assert (mesh.get_world_location()-desired).length()<.1, str((key.get_actor_location(),mesh.get_world_location(),desired))
    existing=[a for a in allactors if a.get_class()==toolcls];assert len(existing)<=1
    toolbox=existing[0] if existing else actors.spawn_actor_from_class(toolcls,unreal.Vector(1720,1350,300.1),unreal.Rotator())
    toolbox.set_actor_location(unreal.Vector(1720,1350,300.1),False,True);toolbox.set_actor_rotation(unreal.Rotator(),False)
    toolbox.set_actor_label('Toolbox - Former Garage Key Spot');toolbox.set_folder_path('Props/Tools')
    toolbox.set_editor_property('tags',['FormerGarageKeyLocation'])
    after=snapshot()
    assert all(before[n]==after[n] for n in before if n not in [key.get_name(),toolbox.get_name()])
    assert len(after)==len(before)+(0 if existing else 1)
    assert editor.save_current_level()
    report['maps'].append({'map':name,'key':key.get_name(),'key_index':2,'key_mesh_position':mesh.get_world_location().to_tuple(),'safe':safe.get_name(),'requires_unlock':key.get_editor_property('bRequiresSafeUnlock'),'toolbox_position':toolbox.get_actor_location().to_tuple(),'other_actors_unchanged':True})
assert report['maps'][0]['key_mesh_position']==report['maps'][1]['key_mesh_position']
assert report['maps'][0]['toolbox_position']==report['maps'][1]['toolbox_position']
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    assert editor.load_level('/Game/'+name)
    allactors=actors.get_all_level_actors();key=next(a for a in allactors if a.get_name()=='BP_Key_C_1')
    safe=next(a for a in allactors if a.get_class().get_name()=='BP_CodeSafe_C')
    assert key.get_editor_property('RequiredSafe')==safe and key.get_editor_property('bRequiresSafeUnlock')
    assert key.get_attach_parent_actor()==safe
report['passed']=True
(out/'garage_key_placement.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
