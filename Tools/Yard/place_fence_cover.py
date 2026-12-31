"""Place the generated BP_FenceCover at the existing torn steel return."""
import unreal as u

api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
cls=u.EditorAssetLibrary.load_blueprint_class('/Game/Props/Yard/BP_FenceCover')
assert cls
maps=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
def locate(level):
    w=io.load_map('/Game/'+level)
    assert w
    actors=api.get_all_level_actors()
    fence,=[a for a in actors if isinstance(a,u.StaticMeshActor)
            and a.static_mesh_component.static_mesh
            and a.static_mesh_component.static_mesh.get_name()=='SM_Fence_Steel_Crawl']
    assert (fence.get_actor_location()-u.Vector(1990,1641.25,100)).length()<.1
    assert abs(fence.get_actor_rotation().yaw+90)<.1
    return w,fence.get_actor_location()+u.Vector(14,0,88),[a for a in actors if a.get_class()==cls]

for level in maps:
    w,pos,existing=locate(level)
    assert len(existing)<=1
    actor=existing[0] if existing else api.spawn_actor_from_class(cls,pos)
    actor.modify()
    actor.set_actor_label('Crawl opening - Silver sheet')
    actor.set_folder_path('Exterior/Frontyard')
    actor.set_actor_location_and_rotation(pos,u.Rotator(),False,True)
    assert io.save_map(w,'/Game/'+level)
for level in maps:
    w,pos,existing=locate(level)
    actor,=existing
    assert (actor.get_actor_location()-pos).length()<.1
    assert not actor.get_editor_property('bOpened')
    assert actor.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_SilverSheet'
    u.log('WIN reloaded '+level)
