"""Add identical invisible guide points behind the sofas, preserving point 0-4."""
import unreal,json,tempfile,shutil
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=Path(tempfile.mkdtemp(prefix='RE01_SofaDetour_'));report={'maps':[]}
editor=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);api=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
point_cls=unreal.load_class(None,'/Game/Actors/BP_Action.BP_Action_C')
def snapshot():
    return {a.get_name():{'label':a.get_actor_label(),'transform':[a.get_actor_location().to_tuple(),a.get_actor_rotation().to_tuple(),a.get_actor_scale3d().to_tuple()],
        'meshes':{c.get_name():[m.get_path_name() if m else None for m in c.get_materials()] for c in a.get_components_by_class(unreal.MeshComponent)}} for a in api.get_all_level_actors()}
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/(level+'.umap'),out/(level+'.umap'))
    assert editor.load_level('/Game/'+level)
    actors=api.get_all_level_actors();before=snapshot();by_label={a.get_actor_label():a for a in actors}
    enemy=next(a for a in actors if a.actor_has_tag('LivingRoomPatrol'));guides=[]
    for suffix,pos in [('A',(800,120,200)),('B',(1590,120,200))]:
        label='Patrol 1-2 Sofa Outer '+suffix
        guide=by_label.get(label) or api.spawn_actor_from_class(point_cls,unreal.Vector(*pos))
        guide.modify();guide.set_actor_label(label);guide.set_actor_location(unreal.Vector(*pos),False,True)
        guide.set_folder_path('Gameplay/Enemies/Route Guides');guides.append(guide)
        enemy.modify();enemy.set_editor_property('SofaDetour'+suffix,guide)
    expected=snapshot();allowed={g.get_name() for g in guides}
    assert all(expected[n]==v for n,v in before.items() if n not in allowed),'Existing actor layout/material changed'
    enemy_name=enemy.get_name();names=[g.get_name() for g in guides]
    assert editor.save_current_level() and editor.load_level('/Game/'+level)
    assert snapshot()==expected
    reloaded={a.get_name():a for a in api.get_all_level_actors()};enemy=reloaded[enemy_name]
    assert [enemy.get_editor_property('SofaDetour'+s).get_name() for s in ('A','B')]==names
    assert enemy.get_editor_property('bDisappearAtFourthPoint') and enemy.get_editor_property('4?')
    report['maps'].append({'map':level,'guides':[{'name':n,'position':reloaded[n].get_actor_location().to_tuple()} for n in names],'saved_reloaded':True,'existing_layout_preserved':True})
report['passed']=True;(out/'report.json').write_text(json.dumps(report,indent=2))
unreal.log('SOFA_DETOUR_CONFIG '+str(out/'report.json'))
