import unreal,tempfile,shutil
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
bp=unreal.load_asset('/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter')
cls=unreal.load_class(None,'/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter.BP_ShooterCharacter_C')
cam=unreal.find_object(cls,'Death Camera_GEN_VARIABLE')
assert isinstance(cam,unreal.CameraComponent)
backup=Path(tempfile.mkdtemp(prefix='RE01_CameraFix_'))
shutil.copy2(root/'Content/Variant_Shooter/Blueprints/BP_ShooterCharacter.uasset',backup/'BP_ShooterCharacter.uasset')
bp.modify();cam.modify();cam.set_editor_property('auto_activate',False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
assert unreal.EditorAssetLibrary.save_loaded_asset(bp,False)
unreal.log('CAMERA_FIXED death_auto_activate='+str(cam.get_editor_property('auto_activate'))+' backup='+str(backup))
