"""UE Editor after picnic_model.py. Pass -YardStage=<FBX directory>."""
from pathlib import Path
from math import cos,sin,radians
import unreal as u

base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'
exec((base/'place_backyard.py').read_text(encoding='utf-8-sig').split('import shutil,tempfile')[0])
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
maps=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
meshes={'Car':assets.load_asset(folder+'/SM_Parked4x4')}
for key,name in [('Table','SM_PicnicTable'),('Chair','SM_PicnicChair'),('Swing','SM_WoodenGardenSwing')]:
    meshes[key]=import_part(name) if '-PlaceOnly' not in args else assets.load_asset(folder+'/'+name)
for key,count in [('Car',4),('Chair',2),('Swing',5),('Table',3)]:
    assert u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_convex_collision_count(meshes[key])==count,key
assert mat

layout={
    'Car':(2700,-770,101.4,177),
    'Swing':(3035,1270,103.8,151),
    'Table':(2720,735,103.8,14),
}
x,y,z,angle=layout['Table']
c,s=cos(radians(angle)),sin(radians(angle))
for i,(a,b,yaw) in enumerate([(-48,-81,5),(46,-104,-14),(-46,93,171),(48,77,187)],1):
    layout['Chair '+str(i)]=(x+c*a-s*b,y+s*a+c*b,z,angle+yaw)

prefix='Frontyard setup - '
def apply(level,save):
    world=io.load_map('/Game/'+level)
    assert world
    actors=[a for a in api.get_all_level_actors() if a.get_actor_label().startswith(prefix)]
    by_name={a.get_actor_label():a for a in actors}
    assert len(by_name)==len(actors)
    for name,(x,y,z,yaw) in layout.items():
        label=prefix+name
        key=name.split()[0]
        asset=meshes[key]
        p=u.Vector(x,y,z)
        a=by_name.get(label)
        if save:
            if not a:a=api.spawn_actor_from_object(asset,p)
            assert isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==asset
            a.modify()
            a.set_actor_label(label)
            a.set_folder_path('Exterior/Frontyard/Furniture')
            a.set_actor_location_and_rotation(p,u.Rotator(yaw=yaw),False,True)
            mesh=a.static_mesh_component
            mesh.modify()
            mesh.set_collision_profile_name('BlockAll')
            # The driveway vehicle is parked with the engine and headlamps off.
            if key=='Car':mesh.set_material(0,mat)
        assert a and (a.get_actor_location()-p).length()<.1
        assert abs((a.get_actor_rotation().yaw-yaw+180)%360-180)<.1
        mesh=a.static_mesh_component
        assert mesh.static_mesh==asset and mesh.get_material(0)==mat
        assert str(mesh.get_collision_profile_name())=='BlockAll'
    if save:assert io.save_map(world,'/Game/'+level)
    else:u.log('WIN reloaded '+level+' furniture '+str(len(actors)))

for save in (True,False):
    for level in maps:apply(level,save)
