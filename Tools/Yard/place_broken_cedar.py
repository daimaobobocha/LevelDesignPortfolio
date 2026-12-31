"""Run through UE after broken_cedar.py with -YardStage=<FBX directory>."""
from pathlib import Path
import unreal as u

base=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Tools'/'Yard'
exec((base/'place_backyard.py').read_text(encoding='utf-8-sig').split('import shutil,tempfile')[0])
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
normal=assets.load_asset(folder+'/SM_Fence_Cedar')
broken=import_part('SM_Fence_Cedar_Broken')
assert normal and broken and mat
assert u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_convex_collision_count(broken)==2
for save in (True,False):
    for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
        world=io.load_map('/Game/'+level)
        assert world
        actors=api.get_all_level_actors()
        panel,=[a for a in actors if a.get_actor_label()=='Porch trim - Wood north']
        assert (panel.get_actor_location()-u.Vector(-100,1500,100)).length()<.1
        assert (panel.get_actor_scale3d()-u.Vector(200/240,1,1)).length()<.001
        assert abs(abs(panel.get_actor_rotation().yaw)-180)<.01
        c=panel.static_mesh_component
        assert c.static_mesh in (normal,broken)
        if save:
            panel.modify()
            c.modify()
            c.set_static_mesh(broken)
            c.set_collision_profile_name('BlockAll')
        assert c.static_mesh==broken
        assert str(c.get_collision_profile_name())=='BlockAll'
        assert sum(isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==broken
                   for a in actors)==1
        if save:assert io.save_map(world,'/Game/'+level)
        else:u.log('WIN broken cedar reloaded '+level)
