"""Create the reusable furniture prop from three independently editable parts."""
import unreal as u

folder='/Game/Props/StudyPC'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
factory=u.BlueprintFactory()
factory.set_editor_property('parent_class',u.Actor)
assert not assets.does_asset_exist(folder+'/BP_StudyComputer')
bp=tools.create_asset('BP_StudyComputer',folder,u.Blueprint,factory)
sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib=u.SubobjectDataBlueprintFunctionLibrary
handles=sub.k2_gather_subobject_data_for_blueprint(bp)
def component(h):
    return lib.get_object_for_blueprint(lib.get_data(h),bp)
root=next(h for h in handles if isinstance(component(h),u.SceneComponent))
component(root).set_mobility(u.ComponentMobility.STATIC)
for part,pos in [('Monitor',(0,0,0)),('Tower',(43,-4,0)),('Keyboard',(0,36,0))]:
    params=u.AddNewSubobjectParams(parent_handle=root,new_class=u.StaticMeshComponent,blueprint_context=bp)
    h,error=sub.add_new_subobject(params)
    assert lib.is_handle_valid(h),str(error)
    assert sub.rename_subobject(h,u.Text(part))
    c=component(h)
    mesh=assets.load_asset(folder+'/SM_Study'+part)
    assert mesh
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    c.set_editor_property('relative_location',u.Vector(*pos))
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('generate_overlap_events',False)
    u.log('STUDYPC '+str((part,c.get_name(),c.get_relative_transform())))
u.BlueprintEditorLibrary.compile_blueprint(bp)
assert assets.save_loaded_asset(bp,False)
u.log('STUDYPC blueprint saved')
