import unreal
for name in ['M_NotesPaper','M_NotesAgedPaper','M_NotesTape','M_NotesSticky','M_NotesPrint','M_NotesRedPen','M_MarkerInk']:
    path='/Game/Gameplay/StudyWhiteboard/'+name
    material=unreal.load_asset(path);assert material
    material.set_editor_property('two_sided',True)
    unreal.MaterialEditingLibrary.recompile_material(material)
    assert unreal.EditorAssetLibrary.save_asset(path)
