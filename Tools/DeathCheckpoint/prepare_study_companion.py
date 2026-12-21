import unreal,shutil,time
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
backup=root/'Saved/StudyWhiteboard'/('BeforeCompanion_'+time.strftime('%Y%m%d_%H%M%S'))
backup.mkdir(parents=True)
for name in ['LVL_LevelBuild','LVL_LevelBuild_Graybox']:
    shutil.copy2(root/'Content'/(name+'.umap'),backup/(name+'.umap'))
source='/Game/Gameplay/StudyWhiteboard/BP_StudyWhiteboard'
target='/Game/Gameplay/StudyWhiteboard/BP_StudyPaperBoard'
if not unreal.EditorAssetLibrary.does_asset_exist(target):
    assert unreal.EditorAssetLibrary.duplicate_asset(source,target)
    assert unreal.EditorAssetLibrary.save_asset(target)
