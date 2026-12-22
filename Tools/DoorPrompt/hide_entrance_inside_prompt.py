import unreal, pathlib, tempfile, shutil, json
root=pathlib.Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
backup=pathlib.Path(tempfile.mkdtemp(prefix='RE01_EntrancePrompt_'))
results=[]
for level in ('LVL_LevelBuild','LVL_LevelBuild_Graybox'):
    shutil.copy2(root/'Content'/f'{level}.umap',backup/f'{level}.umap')
    world=unreal.EditorLoadingAndSavingUtils.load_map('/Game/'+level)
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    door=next(a for a in actors if a.get_name()=='BP_Door2_C_1')
    inside=unreal.Vector(150,200,310)-door.get_actor_location()
    texts=door.get_components_by_class(unreal.TextRenderComponent)
    hidden=[]
    for comp in texts:
        dot=unreal.MathLibrary.dot_vector_vector(comp.get_forward_vector(),inside)
        comp.modify()
        comp.set_hidden_in_game(dot>0,False)
        if dot>0:hidden.append(comp.get_name())
    assert len(hidden)==1, hidden
    door.modify()
    assert unreal.EditorLoadingAndSavingUtils.save_map(world,'/Game/'+level)
    results.append({'map':level,'hidden_inside':hidden})
unreal.log('ENTRANCE_PROMPT '+json.dumps(results))
