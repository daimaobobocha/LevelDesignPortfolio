import unreal,json,tempfile
from pathlib import Path
out=Path(tempfile.mkdtemp(prefix='RE01_LightPerfAudit_'))
result=[]
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    rows=[]
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for c in a.get_components_by_class(unreal.LightComponent):
            row={'actor':a.get_name(),'label':a.get_actor_label(),'component':c.get_name(),'class':c.get_class().get_name(),'position':c.get_world_location().to_tuple()}
            for name in ('intensity','attenuation_radius','cast_shadows','cast_dynamic_shadows','mobility','visible','max_draw_distance','max_distance_fade_range','volumetric_scattering_intensity','source_radius'):
                try:
                    v=c.get_editor_property(name);row[name]=v if isinstance(v,(str,int,float,bool)) else str(v)
                except Exception:pass
            rows.append(row)
    result.append({'map':level,'lights':rows})
(out/'lights.json').write_text(json.dumps(result,indent=2))
unreal.log('PERF_AUDIT '+str(out))
