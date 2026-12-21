"""Synchronize targeted lighting quality changes without altering gameplay or map materials."""
import unreal,json,shutil,time
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/LightingAudit';out.mkdir(exist_ok=True)
backup=out/('BeforeLighting_'+time.strftime('%Y%m%d_%H%M%S'));backup.mkdir()
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
report={'maps':[]}
def transform(a):return [a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()]
def light_state(c):return {'radius':c.source_radius,'range':c.attenuation_radius,'intensity':c.intensity,'visible':c.is_visible(),'cast_shadows':c.cast_shadows}
def desired(actor):
    cls=actor.get_class().get_name()
    if cls=='BP_Candle_C':return 1.5
    if cls=='BP_Lamp_C':return 5.0
    if cls=='BP_Light_C':return 8.0
    if cls=='BP_Light1_C':return 12.0
    if cls=='BP_Light2_C':return 20.0 if actor.get_name()=='BP_Light2_C_9' else 16.0
    return None
expected={}
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    shutil.copy2(root/'Content'/(name+'.umap'),backup/(name+'.umap'))
    assert editor.load_level('/Game/'+name)
    actors=sub.get_all_level_actors();before={a.get_name():transform(a) for a in actors};changes=[]
    for a in actors:
        radius=desired(a)
        if radius is None:continue
        a.modify()
        if a.get_name()=='BP_Light2_C_9':
            a.set_actor_location(unreal.Vector(510,1210,800),False,True)
            a.set_actor_scale3d(unreal.Vector(1,1,1/3))
        for c in a.get_components_by_class(unreal.PointLightComponent):
            old=light_state(c);c.modify()
            c.set_source_radius(radius)
            if a.get_name()=='BP_Light_C_10':c.set_attenuation_radius(1200.0)
            if a.get_name()=='BP_Light2_C_4':c.set_attenuation_radius(1350.0)
            if a.get_name()=='BP_Light2_C_9':c.set_intensity(32000.0)
            new=light_state(c)
            assert old['visible']==new['visible'] and old['cast_shadows']==new['cast_shadows'],str((a.get_name(),old,new))
            changes.append({'actor':a.get_name(),'component':c.get_name(),'before':old,'after':new})
    after={a.get_name():transform(a) for a in sub.get_all_level_actors()}
    assert before.keys()==after.keys()
    assert all(v==after[n] for n,v in before.items() if n!='BP_Light2_C_9')
    assert editor.save_current_level()
    expected[name]={(c['actor'],c['component']):c['after'] for c in changes}
    report['maps'].append({'map':name,'changes':changes,'only_study_fixture_transform_changed':True})
# Reload from disk to ensure component instance overrides survive Blueprint construction.
for name in expected:
    assert editor.load_level('/Game/'+name)
    actual={(a.get_name(),c.get_name()):light_state(c) for a in sub.get_all_level_actors() for c in a.get_components_by_class(unreal.PointLightComponent) if desired(a) is not None}
    assert actual==expected[name], 'Light overrides did not persist: '+name
    fixture=next(a for a in sub.get_all_level_actors() if a.get_name()=='BP_Light2_C_9')
    lamp=fixture.get_component_by_class(unreal.PointLightComponent)
    assert (lamp.get_world_location()-unreal.Vector(510,1210,750)).length()<.1
assert expected['LVL_LevelBuild']==expected['LVL_LevelBuild_Graybox'],'Maps have different final lighting settings'
report['passed']=True
(out/'changes.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
