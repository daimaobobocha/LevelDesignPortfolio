"""Fix the taped study key in both maps without changing other keys or materials."""
import unreal,json,tempfile,shutil
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_StudyKeyFix_'))
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
report=[]
source=None
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/f'{level}.umap',out/f'{level}.umap')
    world=unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    allactors=actors.get_all_level_actors()
    key=next(a for a in allactors if a.get_name()=='BP_Key_C_2')
    board=next(a for a in allactors if a.get_class().get_name()=='BP_StudyWhiteboard_C')
    if source is None:
        tapeactors=[next(a for a in allactors if a.get_name()==n) for n in ('StaticMeshActor_92','StaticMeshActor_95')]
        source={'key_transform':key.get_actor_transform(),'board_location':board.get_actor_location(),'board_rotation':board.get_actor_rotation(),'tapes':[]}
        for a in tapeactors:
            c=a.get_component_by_class(unreal.StaticMeshComponent)
            assert 'BlackUnlitMaterial' in c.get_material(0).get_path_name()
            source['tapes'].append({'transform':a.get_actor_transform(),'mesh':c.static_mesh.get_path_name(),'materials':[m.get_path_name() for m in c.get_materials()]})
    else:
        assert (board.get_actor_location()-source['board_location']).length()<.1
        assert all(abs(a-b)<.1 for a,b in zip(board.get_actor_rotation().to_tuple(),source['board_rotation'].to_tuple()))
        unreal.log('KEY_FIX move gray key')
        key.modify();key.set_actor_transform(source['key_transform'],False,True)
        unreal.log('KEY_FIX gray key moved')
        tapeactors=[]
        for i,t in enumerate(source['tapes']):
            tag='StudyKeyTape'+str(i)
            existing=next((a for a in allactors if tag in [str(n) for n in a.tags]),None)
            a=existing or actors.spawn_actor_from_object(unreal.load_asset(t['mesh']),t['transform'].translation)
            unreal.log('KEY_FIX tape spawned '+str(i))
            c=a.get_component_by_class(unreal.StaticMeshComponent);c.set_collision_profile_name('NoCollision')
            a.modify();a.set_actor_transform(t['transform'],False,True)
            a.set_actor_label('Study Key - Black Tape '+str(i+1));a.set_editor_property('tags',[tag])
            c=a.get_component_by_class(unreal.StaticMeshComponent);c.modify();c.set_static_mesh(unreal.load_asset(t['mesh']))
            for index,m in enumerate(t['materials']):c.set_material(index,unreal.load_asset(m))
            tapeactors.append(a)
    for i,a in enumerate(tapeactors):
        a.modify();a.set_editor_property('tags',list(set([str(t) for t in a.tags]+['StudyKeyTape'+str(i)])))
        c=a.get_component_by_class(unreal.StaticMeshComponent);c.modify()
        c.set_collision_profile_name('NoCollision')
    key.modify()
    mesh=next(c for c in key.get_components_by_class(unreal.StaticMeshComponent) if c.get_name()=='Cube')
    text=key.get_component_by_class(unreal.TextRenderComponent);text.modify()
    text.set_text_render_color(unreal.Color(12,12,12,255))
    text.set_world_location(mesh.get_world_location()+board.get_actor_forward_vector()*13+unreal.Vector(0,0,29),False,True)
    text.set_world_size(3.6)
    assert unreal.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+level)
    report.append({'map':level,'key_position':mesh.get_world_location().to_tuple(),'prompt_position':text.get_world_location().to_tuple(),'tapes':[a.get_name() for a in tapeactors]})
(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('STUDY_KEY_FIXED '+str(out))
