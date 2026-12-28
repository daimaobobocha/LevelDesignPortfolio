"""Balance the upstairs circuit. Run with UE Python, -SaveUpstairsPower to persist both maps."""
import unreal as u
import shutil,tempfile
from pathlib import Path
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
api=u.get_editor_subsystem(u.EditorActorSubsystem)
tag='UpstairsPowerFill'
# World cm, radius, intensity. Low diffuse pools overlap at the gallery turns.
fills={
 'North gallery A':(515,735,678,335,.90),
 'North gallery B':(935,735,675,370,1.15),
 'North gallery C':(1370,735,675,370,1.15),
 'North gallery D':(1790,735,675,375,1.15),
 'Stair landing':(505,-75,680,360,.95),
 'Landing turn':(505,328,675,350,1.05),
 'South hall':(960,-420,678,380,.88),
 'South end':(1810,-420,675,345,.77),
 'South bath':(915,-740,674,374,1.65),
 'West bath':(208,430,675,311,.73),
 'West hall':(-42,556,674,338,1.05),
 'West end':(-42,1018,668,383,1.05),
 'West turn':(125,-303,680,370,.91),
 'Bedroom two':(495,-740,675,390,.95),
 'Bedroom three':(1580,-753,680,438,1.06),
 'Bedroom three alcove':(990,-1060,678,325,.86),
 'Main bedroom':(1830,1050,670,396,.82),
 'Study table':(375,1040,680,398,.81),
 'West stairs':(-47,1355,675,323,1.1),
 'Bedroom three entrance':(1270,-685,675,307,.83),
 'Bedroom two east':(655,-935,671,289,.7),
 'Balcony corner':(727,1545,652,275,.64),
 'Bedroom three east':(1820,-1035,665,330,.84),
 'Master table':(1175,1160,666,382,1.1),
 'Study keyboard':(640,1080,683,285,.98),
 'Balcony west':(150,1550,660,280,.72),
 'Balcony east':(505,1550,660,280,.72),
}
# Preserve fixture positions, switching, warmth and existing shadow silhouettes.
tuned={'BP_Light19':(1.36,625),'BP_Light21':(1.6,685),'BP_Light22':(1.6,720),
       'BP_Light23':(1.28,586),'BP_Light24':(1.28,600),'BP_Light25':(1.24,448),
       'BP_Light12':(.81,780),'BP_Light13':(1.75,666)}
def setup(c,intensity,radius):
    c.set_use_inverse_squared_falloff(False)
    c.set_light_falloff_exponent(2)
    c.set_intensity(intensity)
    c.set_attenuation_radius(radius)
    c.set_source_radius(15)
    c.set_soft_source_radius(40)
    c.set_specular_scale(.09)
def apply():
    actors=api.get_all_level_actors()
    prior={a.get_actor_label():a for a in actors if a.actor_has_tag(tag)}
    count=0
    for a in actors:
        if a.get_actor_label() not in tuned:continue
        for c in a.get_components_by_class(u.PointLightComponent):
            assert c.get_world_location().z>=500 and not c.is_visible()
            a.modify()
            c.modify()
            brightness,radius=tuned[a.get_actor_label()]
            setup(c,brightness*3.65,radius)
            count+=1
    assert count==10,count
    for name,(x,y,z,r,i) in fills.items():
        label='2F Fill - '+name
        a=prior.get(label) or api.spawn_actor_from_class(u.PointLight,u.Vector(x,y,z))
        a.modify()
        a.set_actor_label(label)
        a.set_folder_path('Lighting/Upstairs Power')
        a.set_editor_property('tags',[u.Name(tag)])
        c=a.get_component_by_class(u.PointLightComponent)
        c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
        c.set_cast_shadows(False)
        c.set_light_color(u.LinearColor(1,.947,.854,1))
        c.set_editor_property('volumetric_scattering_intensity',0.0)
        factor=1.25 if name.startswith(('North','Landing','Stair')) else 1.95
        setup(c,i*factor,r)
        c.set_specular_scale(0)
        c.set_editor_property("max_draw_distance",1850)
        c.set_editor_property("max_distance_fade_range",350)
        a.set_actor_hidden_in_game(True)
    u.log('POWER fill count '+str(len(fills)))

def original(actors):
    # Neither layout nor materials of any existing prop are touched.
    def asset(x):return x.get_path_name() if x else None
    return {a.get_name():(a.get_actor_transform().to_tuple(),
            sorted((c.get_name(),asset(c.static_mesh),[asset(c.get_material(i)) for i in range(c.get_num_materials())])
                   for c in a.get_components_by_class(u.StaticMeshComponent)),
            sorted((c.get_name(),c.intensity,c.attenuation_radius,c.is_visible(),c.get_editor_property('cast_shadows'))
                   for c in a.get_components_by_class(u.PointLightComponent) if c.get_world_location().z<500))
            for a in actors if not a.actor_has_tag(tag)}

def verify(before):
    actors=api.get_all_level_actors()
    assert before==original(actors),'Existing layout, materials or downstairs lamps changed'
    extra=[a for a in actors if a.actor_has_tag(tag)]
    assert len(extra)==len(fills)
    for a in extra:
        name=a.get_actor_label().removeprefix('2F Fill - ')
        x,y,z,r,i=fills[name]
        assert (a.get_actor_location()-u.Vector(x,y,z)).length()<.1,name
        c=a.get_component_by_class(u.PointLightComponent)
        assert c.attenuation_radius==r and not c.cast_shadows and a.get_editor_property('hidden'),name
    for a in actors:
        if a.get_actor_label() in tuned:
            for c in a.get_components_by_class(u.PointLightComponent):
                assert not c.is_visible() and not c.use_inverse_squared_falloff
                assert abs(c.intensity-tuned[a.get_actor_label()][0]*3.65)<.01

if __name__=='__main__':
    save='-SaveUpstairsPower' in u.SystemLibrary.get_command_line()
    maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
    folder=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir()))
    if save:
        out=Path(tempfile.mkdtemp(prefix='RE01_2F_Original_'))
        u.log('POWER backups '+str(out))
        for level in maps:shutil.copy2(folder/(level+'.umap'),out)
    for level in maps:
        assert editor.load_level('/Game/'+level)
        snapshot=original(api.get_all_level_actors())
        apply()
        verify(snapshot)
        if save:
            assert editor.save_current_level()
            assert editor.load_level('/Engine/Maps/Entry')
            assert editor.load_level('/Game/'+level)
            verify(snapshot)
        u.log('POWER verified '+level+' saved='+str(save))
