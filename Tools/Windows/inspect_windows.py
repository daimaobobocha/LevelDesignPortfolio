import unreal, json
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
out=root/'Saved/WindowBoards'
out.mkdir(parents=True, exist_ok=True)
sub=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/'+name)
    rows=[]
    for a in sub.get_all_level_actors():
        origin, extent=a.get_actor_bounds(False)
        row={'name':a.get_name(),'label':a.get_actor_label(),'class':a.get_class().get_name(),'folder':str(a.get_folder_path()),'location':a.get_actor_location().to_tuple(),'rotation':a.get_actor_rotation().to_tuple(),'scale':a.get_actor_scale3d().to_tuple(),'bounds':[origin.to_tuple(),extent.to_tuple()]}
        row['meshes']=[{'name':c.get_name(),'asset':c.static_mesh.get_path_name() if c.static_mesh else '', 'materials':[m.get_path_name() if m else '' for m in c.get_materials()]} for c in a.get_components_by_class(unreal.StaticMeshComponent)]
        rows.append(row)
    (out/(name+'.json')).write_text(json.dumps(rows,indent=2))
