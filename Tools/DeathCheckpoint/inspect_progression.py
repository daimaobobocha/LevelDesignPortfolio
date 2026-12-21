import unreal,json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/ProgressionTest';out.mkdir(exist_ok=True)
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+name)
    rows=[]
    for a in sub.get_all_level_actors():
        cls=a.get_class().get_name()
        if not any(k in cls for k in ['BP_Door','BP_Key','BP_FlashLight','BP_Enemy','BP_ShooterCharacter']):continue
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':cls,'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple(),'properties':{},'components':[]}
        for prop in ['DoorIndex','KeyIndex','Index','Unlocked?','DoorOpen','oppened?','othersideopened?']:
            try:row['properties'][prop]=a.get_editor_property(prop)
            except Exception:pass
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            d={'name':c.get_name(),'class':c.get_class().get_name(),'location':c.get_world_location().to_tuple(),'relative_location':c.get_editor_property('relative_location').to_tuple(),'collision':str(c.get_collision_enabled())}
            if isinstance(c,unreal.BoxComponent):d['extent']=c.get_scaled_box_extent().to_tuple()
            row['components'].append(d)
        rows.append(row)
    (out/(name+'.json')).write_text(json.dumps(rows,indent=2),encoding='utf-8')
