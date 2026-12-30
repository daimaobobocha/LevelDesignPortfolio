"""Exterior lighting pass. Apply to one loaded editor world at a time."""
import unreal as u

LEVELS=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
ASSET='/Game/Props/Yard/SM_YardSconce'
# Keep the two gate lights. Spread the cool lawn fill out to the edges.
FILL={
    'Frontyard Light - Drive': (953,2.35),
    'Frontyard Light - Steps': (970,2.45),
    'Frontyard Light - Lawn': (1120,2.40),
    'Yard Light - Lawn South': (1030,2.08),
    'Yard Light - Lawn Middle': (965,2.04),
    'Yard Light - Lawn North': (1020,2.04),
}
# Mount, wall normal, aim, range, intensity, outer half-angle, shadows.
FRONT='Frontyard'
BACK='Backyard'
LAMPS={
    'Entry':(FRONT,(2002,256,387),1,(2070,180,179),600,7.4,76,True),
    'Shutter':(FRONT,(2037,-700,473),1,(2120,-700,105),780,6.2,72,True),
    'Corner':(FRONT,(2119,1440,315),1,(2130,1626,101),530,6.1,68,True),
    'Footpath':(FRONT,(3414,248,252),-1,(3190,140,100),510,4.7,61,False),
    'Garden path':(BACK,(-174,1360,320),-1,(-459,1120,100),670,5.9,61,False),
    'Rear steps':(BACK,(-174,445,320),-1,(-448,319,100),515,4.4,60,False),
}
api=u.get_editor_subsystem(u.EditorActorSubsystem)

def apply():
    mesh=u.load_asset(ASSET)
    assert mesh
    actors={a.get_actor_label():a for a in api.get_all_level_actors()}
    for name,(radius,power) in FILL.items():
        a=actors[name]
        a.modify()
        c=a.get_component_by_class(u.PointLightComponent)
        c.modify()
        c.set_attenuation_radius(radius)
        c.set_intensity(power)
    for name,(yard,mount,sign,aim,radius,power,angle,shadow) in LAMPS.items():
        def place(kind,cls,p,rot):
            label='Yard '+kind+' - '+name
            a=actors.get(label) or api.spawn_actor_from_class(cls,p,rot)
            assert isinstance(a,cls)
            a.modify()
            a.set_actor_label(label)
            a.set_folder_path('Exterior/'+yard+'/Lighting')
            a.set_actor_location_and_rotation(p,rot,False,True)
            return a
        wall=u.Vector(*mount)
        # The graybox has no exterior finish over the roller shutter.
        world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
        if name=='Shutter' and world.get_name().endswith('_Graybox'):
            hit=u.SystemLibrary.line_trace_single(world,wall+u.Vector(80,0,0),wall-u.Vector(85,0,0),
                    u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
            if hit:wall.x=hit.to_tuple()[4].x
            u.log('WIN graybox header '+str(wall))
        body=place('sconce',u.StaticMeshActor,wall,u.Rotator(yaw=0 if sign>0 else 180))
        b=body.static_mesh_component
        b.modify()
        b.set_editor_property('static_mesh',mesh)
        b.set_collision_profile_name('NoCollision')
        b.set_editor_property('cast_shadow',False)
        pos=u.Vector(*mount)+u.Vector(sign*(55 if name in ('Entry','Shutter') else 32),0,-12)
        lamp=place('beam',u.SpotLight,pos,u.MathLibrary.find_look_at_rotation(pos,u.Vector(*aim)))
        c=lamp.get_component_by_class(u.SpotLightComponent)
        c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
        c.set_use_inverse_squared_falloff(False)
        c.set_light_falloff_exponent(2)
        c.set_attenuation_radius(radius)
        c.set_intensity(power)
        c.set_light_color(u.LinearColor(1,.62,.30,1))
        c.set_inner_cone_angle(15)
        c.set_outer_cone_angle(angle)
        c.set_cast_shadows(shadow)
        c.set_specular_scale(.12)
        c.set_editor_property('max_draw_distance',5300.)
        c.set_editor_property('max_distance_fade_range',1100.)
        c.set_editor_property('volumetric_scattering_intensity',0.)
    u.log('WIN yard lighting placed')


def verify():
    actors=api.get_all_level_actors()
    def find(label):
        a,=[o for o in actors if o.get_actor_label()==label]
        return a
    state=[]
    for name,(radius,power) in FILL.items():
        c=find(name).get_component_by_class(u.PointLightComponent)
        assert abs(c.intensity-power)<.01 and c.attenuation_radius==radius
    for name,(_,mount,sign,aim,radius,power,angle,shadow) in LAMPS.items():
        b=find('Yard sconce - '+name).static_mesh_component
        assert b.static_mesh==u.load_asset(ASSET) and str(b.get_collision_profile_name())=='NoCollision'
        a=find('Yard beam - '+name)
        c=a.get_component_by_class(u.SpotLightComponent)
        assert c.is_visible() and abs(c.intensity-power)<.01 and c.attenuation_radius==radius
        assert c.outer_cone_angle==angle and c.cast_shadows==shadow
        state.append((a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple()))
    return state


if __name__=='__main__':
    io=u.EditorLoadingAndSavingUtils
    for level in LEVELS:
        w=io.load_map('/Game/'+level)
        assert w
        apply()
        verify()
        assert io.save_map(w,'/Game/'+level)
    states=[]
    for level in LEVELS:
        assert io.load_map('/Game/'+level)
        states.append(verify())
        u.log('WIN verified '+level)
    assert states[0]==states[1]
