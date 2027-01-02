"""Build front_model.py & road_model.py first. Run place_backyard.py -FrontRoad -YardStage=<folder>."""
import unreal as u
from road_layout import SETBACK, BARRIER

folder='/Game/Props/Yard'
api=u.get_editor_subsystem(u.EditorActorSubsystem)
assets=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
meshes={}
# Downward pools clear of the house and the original yard light actors.
poles=[-5750,-3750,-1750,450,2450,4450,6450]
prefix='Road - '

def paving():
    name='M_RoadPaint'
    path=folder+'/'+name
    mat=assets.load_asset(path) if assets.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('two_sided',True)
    def node(kind,x,y,**params):
        n=edit.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for key,val in params.items():n.set_editor_property(key,val)
        return n
    def wire(a,b,pin,channel=''):assert edit.connect_material_expressions(a,channel,b,pin)
    def prop(a,p):assert edit.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+p))
    paint=node('VertexColor',-1000,50)
    tex=node('TextureSample',-1050,-325,texture=assets.load_asset('/Game/HoudiniShowcase/Garage/T_Concrete_Albedo'))
    grain=node('Add',-715,-240,const_b=.34)
    wire(tex,grain,'A','R')
    finish=node('Multiply',-350,-210)
    wire(paint,finish,'A');wire(grain,finish,'B')
    prop(finish,'BASE_COLOR')
    prop(node('Constant',-330,-30,r=.83),'ROUGHNESS')
    prop(node('Constant',-330,100,r=.13),'SPECULAR')
    # Only the lamp diffusers use full red.
    led=node('Power',-700,215,const_exponent=128.)
    wire(paint,led,'Base','R')
    lit=node('Multiply',-500,220,const_b=4.)
    wire(led,lit,'A')
    bounce=node('Add',-280,220,const_b=.009)
    wire(lit,bounce,'A')
    glow=node('Multiply',-90,250)
    wire(bounce,glow,'A');wire(paint,glow,'B')
    prop(glow,'EMISSIVE_COLOR')
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat

def prepare(import_part):
    finish=paving()
    collisions=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for key,asset,count in [('Surface','SM_Roadway',7),('Walk','SM_RoadApproach',0),
                            ('Lamp','SM_RoadLantern',1),('Barrier','SM_TimberWireBarrier',3)]:
        mesh=import_part(asset,finish)
        actual=collisions.get_convex_collision_count(mesh)
        u.log('ROAD '+asset+' hulls '+str(actual))
        assert actual==count,(asset,actual)
        meshes[key]=mesh

def layout():
    yield 'Surface','Surface',(SETBACK,0,100)
    yield 'Path and driveway','Walk',(0,0,100)
    yield 'Timber wire barrier','Barrier',BARRIER
    for i,y in enumerate(poles):
        yield 'Street lamp %02d'%i,'Lamp',(4010+SETBACK,y,100)
        yield 'Street light %02d'%i,'Light',(4270+SETBACK,y,775)

def actors():
    return {a.get_actor_label()[len(prefix):]:a for a in api.get_all_level_actors() if a.get_actor_label().startswith(prefix)}

def place(only=None):
    old=actors()
    for label,kind,pos in layout():
        if only and kind!=only:continue
        p=u.Vector(*pos)
        a=old.get(label)
        if not a:
            a=api.spawn_actor_from_class(u.PointLight,p) if kind=='Light' else api.spawn_actor_from_object(meshes[kind],p)
        a.modify()
        a.set_actor_label(prefix+label)
        a.set_folder_path('Exterior/Road')
        a.set_actor_location(p,False,True)
        if kind=='Light':
            c=a.get_component_by_class(u.PointLightComponent)
            c.modify()
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
            c.set_use_inverse_squared_falloff(False)
            c.set_light_falloff_exponent(2)
            c.set_attenuation_radius(1590)
            c.set_intensity(3.8)
            c.set_light_color(u.LinearColor(1,.72,.43,1))
            c.set_cast_shadows(False)
            c.set_specular_scale(.1)
            c.set_editor_property('max_draw_distance',5600.)
            c.set_editor_property('max_distance_fade_range',1200.)
        else:
            c=a.static_mesh_component
            c.modify()
            c.set_static_mesh(meshes[kind])
            c.set_collision_profile_name('NoCollision' if kind=='Walk' else 'BlockAll')
            c.set_editor_property('cast_shadow',kind=='Barrier')

def check(w):
    saved=actors()
    assert set(saved)=={label for label,_,_ in layout()}
    for label,kind,pos in layout():
        a=saved[label]
        assert (a.get_actor_location()-u.Vector(*pos)).length()<.1
        if kind!='Light':assert a.static_mesh_component.static_mesh==meshes[kind]
        if kind=='Barrier':assert str(a.static_mesh_component.get_collision_profile_name())=='BlockAll'
    drive=meshes['Walk'].get_bounding_box()
    assert abs(drive.max.x-(4100+SETBACK))<.1, 'Driveway must reach the shoulder'
    samples=[(x+SETBACK,y) for x,y in [(4100,150),(4700,150),(5270,150),(4700,5600),(4700,-5700)]]
    # The outer side barriers occupy X=3420..3440 beyond the yard.
    samples.extend((x,y) for x in range(3470,4100+SETBACK,200) for y in (-5700,-700,150,5600)
                   if y!=BARRIER[1] or abs(x-BARRIER[0])>115)
    parked=[a for a in api.get_all_level_actors() if a.get_class().get_name()=='BP_CrownVictoriaPolice_C']
    for x,y in samples:
        hit=u.SystemLibrary.line_trace_single(w,u.Vector(x,y,350),u.Vector(x,y,75),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,parked,u.DrawDebugTrace.NONE,True)
        assert hit and abs(hit.to_tuple()[4].z-102)<.2,(x,y,hit)
    u.log('ROAD reloaded '+w.get_name())
    return [(key,a.get_actor_location().to_tuple()) for key,a in sorted(saved.items())]
