import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/FlashlightPickup';out.mkdir(exist_ok=True)
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
report={}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    rows=[]
    for a in sub.get_all_level_actors():
        pos=a.get_actor_location();center,extent=a.get_actor_bounds(False)
        if not (200<center.x<700 and 850<center.y<1550 and 180<center.z<500) and a.get_class().get_name()!='BP_FlashLight_C':continue
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':a.get_class().get_name(),'location':pos.to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple(),'center':center.to_tuple(),'extent':extent.to_tuple(),'components':[]}
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            d={'name':c.get_name(),'class':c.get_class().get_name(),'location':c.get_world_location().to_tuple(),'relative':c.relative_location.to_tuple(),'scale':c.get_world_scale().to_tuple()}
            if isinstance(c,unreal.StaticMeshComponent):d['mesh']=c.static_mesh.get_path_name() if c.static_mesh else None
            row['components'].append(d)
        rows.append(row)
    report[name]=rows
(out/'room.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
