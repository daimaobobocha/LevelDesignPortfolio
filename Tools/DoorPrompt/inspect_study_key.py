import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_StudyKeyInspect_'))
result=[]
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    key=next(a for a in actors if a.get_name()=='BP_Key_C_2')
    data={'map':level,'key_location':key.get_actor_location().to_tuple(),'key_rotation':key.get_actor_rotation().to_tuple(),'nearby':[]}
    for a in actors:
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            if (c.get_world_location()-key.get_actor_location()).length()<110:
                data['nearby'].append({'actor':a.get_name(),'label':a.get_actor_label(),'component':c.get_name(),'class':c.get_class().get_name(),'location':c.get_world_location().to_tuple(),'rotation':c.get_world_rotation().to_tuple(),'scale':c.get_world_scale().to_tuple(),'collision':str(c.get_collision_enabled()),'visibility':str(c.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY)),'materials':[m.get_path_name() if m else None for m in c.get_materials()] if isinstance(c,unreal.MeshComponent) else [],'text_color':str(c.get_editor_property('text_render_color')) if isinstance(c,unreal.TextRenderComponent) else ''})
    result.append(data)
(out/'inspection.json').write_text(json.dumps(result,indent=2))
unreal.log('STUDY_KEY_INSPECT '+str(out))
