"""UE editor after porch_light_model.py. Supply -YardStage=<FBX directory>."""
from pathlib import Path
import unreal as u

base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'
exec((base/'place_backyard.py').read_text(encoding='utf-8-sig').split('import shutil,tempfile')[0])
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
levels=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
fixture='SM_PorchDownlight'
if '-PlaceOnly' in args:
    mesh=assets.load_asset(folder+'/'+fixture)
else:
    mesh=import_part(fixture,assets.load_asset(folder+'/M_RoadPaint'))
assert mesh

# X position, intensity. Ease off at the end lit by the existing gate sconce.
stations=((-65,5.5),(515,5.1),(1000,5.1),(1520,4.7),(1920,3.6))
group='Exterior/Side lawn/Downlights'
def install(level,save):
    world=io.load_map('/Game/'+level)
    assert world
    # The finished level has a thin concrete skin under the structural slab.
    z=458.8 if level==levels[0] else 460.
    actors=api.get_all_level_actors()
    def part(kind,cls,position,rotation):
        label=f'Side porch - {kind} {i:02d}'
        old=[a for a in actors if a.get_actor_label()==label]
        assert len(old)<=1
        if save:
            a=old[0] if old else api.spawn_actor_from_class(cls,position,rotation)
            a.modify()
            a.set_actor_label(label)
            a.set_folder_path(group)
            a.set_actor_location_and_rotation(position,rotation,False,True)
        else:a,=old
        assert isinstance(a,cls) and (a.get_actor_location()-position).length()<.05
        return a
    for i,(x,power) in enumerate(stations,1):
        pos=u.Vector(x,1630,z)
        body=part('Fixture',u.StaticMeshActor,pos,u.Rotator()).static_mesh_component
        lamp=part('Downlight',u.SpotLight,pos-u.Vector(0,0,12),u.Rotator(pitch=-90))
        c=lamp.get_component_by_class(u.SpotLightComponent)
        if save:
            body.modify()
            body.set_static_mesh(mesh)
            body.set_collision_profile_name('NoCollision')
            body.set_editor_property('cast_shadow',False)
            c.modify()
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
            c.set_use_inverse_squared_falloff(False)
            c.set_light_falloff_exponent(2.)
            c.set_attenuation_radius(565.)
            c.set_inner_cone_angle(15.)
            c.set_outer_cone_angle(53.)
            c.set_intensity(power)
            c.set_light_color(u.LinearColor(1,.69,.405,1))
            c.set_cast_shadows(True)
            c.set_specular_scale(.22)
            c.set_editor_property('source_radius',7.)
            # The project's medium shadow quality halves local light draw distances.
            c.set_editor_property('max_draw_distance',7200.)
            c.set_editor_property('max_distance_fade_range',1200.)
            c.set_editor_property('volumetric_scattering_intensity',0.)
        assert body.static_mesh==mesh and str(body.get_collision_profile_name())=='NoCollision'
        assert c.is_visible() and abs(c.intensity-power)<.01 and c.get_forward_vector().z<-.999
        assert c.cast_shadows and abs(c.attenuation_radius-565)<.1
    if save:assert io.save_map(world,'/Game/'+level)
    else:u.log('WIN reloaded five downlights '+level)

for save in (True,False):
    for level in levels:install(level,save)
