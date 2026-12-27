"""Place and reload the shared PC, preserving each map's existing contents."""
import unreal as u
import shutil, math, datetime
from pathlib import Path

api=u.get_editor_subsystem(u.EditorActorSubsystem)
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
stage=Path(u.SystemLibrary.get_command_line().split('-PCStage=')[1].split()[0]).resolve()
assert not stage.is_relative_to(root)
backup=stage/('BeforePC_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir()
for level in maps:
    shutil.copy2(root/'Content'/(level+'.umap'),backup/(level+'.umap'))

pc=u.load_class(None,'/Game/Props/StudyPC/BP_StudyComputer.BP_StudyComputer_C')
assert pc
def snapshot():
    return {a.get_name():(a.get_class().get_path_name(),a.get_actor_location().to_tuple(),
            a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple(),
            [[m.get_path_name() if m else '' for m in c.get_editor_property('override_materials')]
             for c in a.get_components_by_class(u.StaticMeshComponent) if c.static_mesh])
            for a in api.get_all_level_actors() if a.get_class()!=pc}

def check(level):
    a,=[a for a in api.get_all_level_actors() if a.get_class()==pc]
    # The inspection camera also spawns editor-only preview meshes.
    comps=[c for c in a.get_components_by_class(u.StaticMeshComponent)
           if c.get_name() in ('Monitor','Tower','Keyboard')]
    assert len(comps)==3
    poses={}
    for c in comps:
        assert c.static_mesh
        loc=c.get_world_location()
        bounds=c.static_mesh.get_bounding_box()
        assert abs(loc.z+bounds.min.z-590)<.05
        # Conservative radial check of all four footprint corners.
        for x in [bounds.min.x,bounds.max.x]:
            for y in [bounds.min.y,bounds.max.y]:
                w=u.MathLibrary.transform_location(c.get_world_transform(),u.Vector(x,y,0))
                assert math.hypot(w.x-510,w.y-1210)<112
        poses[c.static_mesh.get_name()]=loc.to_tuple()
    assert len(poses)==3
    u.log('STUDYPC '+level+' '+str(poses))
    return poses

def tabletop():
    tables=[]
    for a in api.get_all_level_actors():
        if not isinstance(a,u.StaticMeshActor):continue
        c,e=a.get_actor_bounds(False)
        if (c-u.Vector(510,1210,585)).length()<.1 and (e-u.Vector(115,115,5)).length()<.1:tables.append(a)
    return tables

states={}
for level in maps:
    assert editor.load_level('/Game/'+level)
    u.log('STUDYPC loaded '+level)
    before=snapshot()
    u.log('STUDYPC checked existing actors '+str(len(before)))
    if not tabletop():
        assert level==maps[1]
        mesh=u.load_asset('/Game/LevelPrototyping/Meshes/SM_Cylinder')
        mat=u.load_asset('/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray')
        assert mesh and mat
        for label,z,scale in [('Top',580,(2.3,2.3,.1)),('Post',490,(.2,.2,.9))]:
            a=api.spawn_actor_from_object(mesh,u.Vector(510,1210,z))
            a.set_actor_label('Study Table - '+label)
            a.set_folder_path('Study/Desk')
            a.set_actor_scale3d(u.Vector(*scale))
            comp=a.get_component_by_class(u.StaticMeshComponent)
            comp.set_material(0,mat)
            comp.set_collision_profile_name('BlockAll')
    assert len(tabletop())==1
    old=[a for a in api.get_all_level_actors() if a.get_class()==pc]
    assert len(old)<=1
    pos=u.Vector(538,1162,590)
    rot=u.Rotator(yaw=-150)
    a=old[0] if old else api.spawn_actor_from_class(pc,pos,rot)
    u.log('STUDYPC placed '+a.get_name())
    a.set_actor_location(pos,False,True)
    a.set_actor_rotation(rot,False)
    a.set_actor_label('Study - Desktop Computer')
    a.set_folder_path('Study/Desk')
    check(level)
    states[level]=snapshot()
    assert all(states[level][n]==v for n,v in before.items())
    assert editor.save_current_level()

poses=[]
for level in maps:
    assert editor.load_level('/Game/'+level)
    assert len(tabletop())==1
    reloaded=snapshot()
    assert all(reloaded.get(n)==v for n,v in states[level].items())
    poses.append(check(level))
assert poses[0]==poses[1]
u.log('STUDYPC PASS matching placements, table height and footprint')
