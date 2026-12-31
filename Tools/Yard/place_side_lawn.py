"""UE Editor with -YardStage=<stage>, after side_lawn_model.py."""
from pathlib import Path
import random,math,sys
import unreal as u

base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'
sys.dont_write_bytecode=True
sys.path.insert(0,str(base))
import place_weeds as weeds
from bag_layout import pressed
exec((base/'place_backyard.py').read_text(encoding='utf-8-sig').split('import shutil,tempfile')[0])
api=weeds.api
io=u.EditorLoadingAndSavingUtils
anchor=u.Vector(0,0,100)

def limits():
    # Long edge along the steel fence, short return at the wooden fence.
    # Meet the existing driveway grass blocker at X=3450.
    for a,b,c,d in [(-1520,3450,1790,8000),(-1520,-200,1500,1790)]:
        yield (a+b)/2,(c+d)/2,(b-a)/2,(d-c)/2,0.

def meadow():
    rng=random.Random(4878)
    patches={k:[] for k in weeds.types}
    def tuft(x,y,width,height):
        kind=rng.choices(weeds.types,[4,2,3])[0]
        width,height=pressed(x,y,width,height)
        t=u.Transform(location=[x,y,0],scale=[width,width,height])
        t.rotation=u.Rotator(yaw=rng.uniform(-180,180)).quaternion()
        patches[kind].append(t)
    # Close-packed edge, then a lower, more widely spaced meadow in the distance.
    for lo,hi,step in [(1510,3150,62),(3150,8000,112)]:
        for i in range(-1490,3420,step):
            for j in range(lo,hi,step):
                x=i+rng.uniform(-.42,.42)*step
                y=j+rng.uniform(.05,.95)*step
                clear=max(-200-x,y-1790)
                if min(clear,y-1500,x+1520,3420-x,8000-y)<58:continue
                wave=.13*math.sin(x*.008+y*.012)+.09*math.cos(x*.02-y*.005)
                # Match the irregular edge of the driveway meadow at the seam.
                blend=max(0,min(1,(x-2150)/1270))
                verge=2900+132*math.cos(x*.005)
                if blend>0 and y>verge+(1-blend)**2*5700:continue
                fade=max(0,min(1,(y-2650)/900))
                tuft(x,y,rng.uniform(.91,1.19)+fade*.47,
                     (rng.uniform(.86,1.12)+wave)*(1-.68*fade))
    for i in range(-200,3420,29):
        tuft(i+rng.uniform(-7,7),1820+rng.uniform(-6,8),.54,rng.uniform(.56,.93))
    for y in range(1540,1790,28):
        tuft(-233+rng.uniform(-6,6),y,.56,rng.uniform(.68,.94))
    return patches

ground=import_part('SM_SideLawn',assets.load_asset(folder+'/M_RoadPaint'))
patches=meadow()
meshes={k:assets.load_asset(folder+'/SM_Weeds_'+k) for k in weeds.types}
cls=weeds.field_class(meshes,'BP_SideLawn',limits,anchor)
assert cls
u.log('WIN side meadow tufts '+str(sum(map(len,patches.values()))))
for save in (True,False):
    for level in weeds.maps:
        world=io.load_map('/Game/'+level)
        assert world
        actors=api.get_all_level_actors()
        lawns=[a for a in actors if a.get_class()==cls]
        bases=[a for a in actors if isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==ground]
        assert len(lawns)<=1 and len(bases)<=1
        if save:
            grass=lawns[0] if lawns else api.spawn_actor_from_class(cls,anchor)
            soil=bases[0] if bases else api.spawn_actor_from_object(ground,anchor)
            for a,label in ((soil,'Side lawn - Turf'),(grass,'Side lawn - Meadow and limits')):
                a.modify()
                a.set_actor_label(label)
                a.set_folder_path('Exterior/Side lawn')
                a.set_actor_location_and_rotation(anchor,u.Rotator(),False,True)
            soil.static_mesh_component.set_collision_profile_name('NoCollision')
            for c in grass.get_components_by_class(weeds.HISM):
                c.modify()
                c.clear_instances()
                c.add_instances(patches[c.static_mesh.get_name().split('_')[-1]],False,False,False)
            weeds.check(grass,patches,limits,anchor)
            assert io.save_map(world,'/Game/'+level)
        else:
            grass,=lawns
            soil,=bases
            assert (soil.get_actor_location()-anchor).length()<.01
            weeds.check(grass,patches,limits,anchor)
            u.log('WIN verified side lawn '+level)
