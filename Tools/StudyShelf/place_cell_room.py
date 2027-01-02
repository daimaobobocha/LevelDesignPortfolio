"""Run after cell_surfaces.py, cell_room_mesh.py --hd, typewriter.py --cell --hd, cell_lantern.py and cell_library.py."""
from pathlib import Path
import tempfile,shutil
import unreal as u
api=u.get_editor_subsystem(u.EditorActorSubsystem)
io=u.EditorLoadingAndSavingUtils
stage=Path(tempfile.gettempdir())/'RE01Basement'
folder='/Game/Props/StudyShelf/'
tag='CellWritingRoom'
levels=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
backup=Path(tempfile.mkdtemp(prefix='BeforeCellRoom_'))
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
for level in levels:shutil.copy2(root/'Content'/(level+'.umap'),backup)
u.log('ROOM backup '+str(backup))
def asset(path):
    obj=u.load_asset(path)
    assert obj,path
    return obj
def prop(name):
    if not u.EditorAssetLibrary.does_asset_exist(folder+name):
        task=u.AssetImportTask()
        config=u.FbxImportUI()
        config.automated_import_should_detect_type=False
        config.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        config.import_mesh=True
        config.import_as_skeletal=False
        config.import_materials=False
        config.import_textures=False
        cfg=config.static_mesh_import_data
        cfg.combine_meshes=True
        cfg.auto_generate_collision=True
        cfg.generate_lightmap_u_vs=False
        cfg.vertex_color_import_option=u.VertexColorImportOption.REPLACE
        cfg.normal_import_method=u.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS
        cfg.convert_scene=True
        cfg.force_front_x_axis=False
        for k,v in dict(automated=True,replace_existing=False,save=False,destination_path=folder.rstrip('/'),destination_name=name,filename=str(stage/(name+'.fbx')),factory=u.FbxFactory(),options=config).items():
            task.set_editor_property(k,v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=asset(folder+name)
        mesh.set_material(0,wood if name.endswith('Desk') else glow if name.endswith('Chimney') else library if name in ('SM_CellBooks','SM_CellSurvey','SM_CellPocketBook') else detail_mat)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
    return asset(folder+name)
edit=u.MaterialEditingLibrary
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
P=u.MaterialProperty
def texture(name,normal):
    refresh=name in ('T_CellDetail','T_CellSelected') and '-UpdateOpeningArt' in u.SystemLibrary.get_command_line()
    if assets.does_asset_exist(folder+name) and not refresh:return asset(folder+name)
    task=u.AssetImportTask()
    for k,v in dict(filename=str(stage/(name+'.png')),destination_path=folder.rstrip('/'),destination_name=name,automated=True,replace_existing=refresh,replace_existing_settings=refresh,save=False,factory=u.TextureFactory()).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    tex=asset(folder+name)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP if normal else u.TextureCompressionSettings.TC_DEFAULT)
    tex.set_editor_property('srgb',not normal)
    if name=='T_CellSelected':
        tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
        tex.set_editor_property('never_stream',True)
        tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert assets.save_loaded_asset(tex,False)
    return tex
def finish(name,original=None):
    path=folder+'M_'+name
    if assets.does_asset_exist(path):return asset(path)
    mat=assets.duplicate_asset(original,path) if original else tools.create_asset('M_'+name,folder.rstrip('/'),u.Material,u.MaterialFactoryNew())
    def node(cls,x,y,**params):
        n=edit.create_material_expression(mat,cls,x,y)
        for k,v in params.items():n.set_editor_property(k,v)
        return n
    def connect(a,b,pin,channel=''):
        assert edit.connect_material_expressions(a,channel,b,pin)
    def output(a,prop,channel=''):
        assert edit.connect_material_property(a,channel,prop)
    if original:
        base=edit.get_material_property_input_node(mat,P.MP_BASE_COLOR)
        assert base
        uv=node(u.MaterialExpressionTextureCoordinate,-1150,-760,u_tiling=4.0,v_tiling=4.0)
        detail=node(u.MaterialExpressionTextureSample,-925,-760,texture=asset('/Game/HoudiniShowcase/Garage/T_Concrete_Albedo'))
        connect(uv,detail,'UVs')
        scale=node(u.MaterialExpressionMultiply,-685,-770,const_b=1.65)
        connect(detail,scale,'A','RGB')
        grain=node(u.MaterialExpressionAdd,-505,-770,const_b=.52)
        connect(scale,grain,'A')
        shade=node(u.MaterialExpressionMultiply,-270,-730)
        connect(base,shade,'A')
        connect(grain,shade,'B')
        output(shade,P.MP_BASE_COLOR)
    else:
        albedo=node(u.MaterialExpressionTextureSample,-870,-250,texture=texture('T_'+name,False))
        normal=node(u.MaterialExpressionTextureSample,-870,220,texture=texture('T_'+name+'_N',True),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        output(albedo,P.MP_BASE_COLOR,'RGB')
        output(albedo,P.MP_ROUGHNESS,'A')
        output(normal,P.MP_NORMAL,'RGB')
        if name=='CellDetail':output(node(u.MaterialExpressionVertexColor,-500,15),P.MP_METALLIC,'R')
        output(node(u.MaterialExpressionConstant,-290,380,r=.28),P.MP_SPECULAR)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat
wood=finish('CellWalnut')
if '-UpdateOpeningArt' in u.SystemLibrary.get_command_line():texture('T_CellDetail',False)
detail_mat=finish('CellDetail')
if not assets.does_asset_exist(folder+'M_CellLanternGlow') or '-UpdateOpeningArt' in u.SystemLibrary.get_command_line():
    glow=asset(folder+'M_CellLanternGlow') if assets.does_asset_exist(folder+'M_CellLanternGlow') else tools.create_asset('M_CellLanternGlow',folder.rstrip('/'),u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(glow)
    tint=edit.create_material_expression(glow,u.MaterialExpressionVertexColor,-600,0)
    emit=edit.create_material_expression(glow,u.MaterialExpressionMultiply,-310,0)
    power=edit.create_material_expression(glow,u.MaterialExpressionScalarParameter,-600,230)
    power.set_editor_property('parameter_name','Flame')
    power.set_editor_property('default_value',5.5)
    assert edit.connect_material_expressions(power,'',emit,'B')
    assert edit.connect_material_expressions(tint,'',emit,'A')
    assert edit.connect_material_property(emit,'',P.MP_EMISSIVE_COLOR)
    edit.recompile_material(glow)
    assert assets.save_loaded_asset(glow,False)
glow=asset(folder+'M_CellLanternGlow')
library=finish('CellLibrary')
books=prop('SM_CellBooks')
pocket=prop('SM_CellPocketBook')
survey=prop('SM_CellSurvey')
lantern=prop('SM_CellHDLantern')
chimney=prop('SM_CellHDChimney')
plaster=finish('CellPlaster','/Game/HoudiniShowcase/LivingRoom/M_AgedPlaster')
concrete=finish('CellConcrete','/Game/HoudiniShowcase/Garage/M_GarageConcrete')
table=prop('SM_CellHDDesk')
pad=prop('SM_CellHDPad')

machine=prop('SM_CellHDWriter')
if not assets.does_asset_exist(folder+'M_CellMenuPaper'):
    paper=assets.duplicate_asset(folder+'M_CellDetail',folder+'M_CellMenuPaper')
    def paper_node(cls,x,y):return edit.create_material_expression(paper,cls,x,y)
    base=edit.get_material_property_input_node(paper,P.MP_BASE_COLOR)
    coord=paper_node(u.MaterialExpressionTextureCoordinate,-1480,-920)
    transform=paper_node(u.MaterialExpressionMultiply,-1280,-920)
    transform.set_editor_property('const_b',4.)
    assert edit.connect_material_expressions(coord,'',transform,'A')
    active=paper_node(u.MaterialExpressionTextureSample,-980,-920)
    active.set_editor_property('texture',texture('T_CellSelected',False))
    assert edit.connect_material_expressions(transform,'',active,'UVs')
    row=paper_node(u.MaterialExpressionScalarParameter,-860,-490)
    row.set_editor_property('parameter_name','Selection')
    swap=paper_node(u.MaterialExpressionCustom,-330,-500)
    pins=[]
    for label in ('UV4','IdleInk','RedInk','Choice'):
        pin=u.CustomInput()
        pin.set_editor_property('input_name',label)
        pins.append(pin)
    swap.set_editor_property('inputs',pins)
    swap.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    swap.set_editor_property('code','''
float2 p=(UV4-float2(3,2))*512;
float rowY=Choice<1.5?213:260;
return Choice>0.5 && p.x>62 && p.x<258 && abs(p.y-rowY)<21 ? RedInk.rgb : IdleInk.rgb;
''')
    for src,channel,label in [(transform,'','UV4'),(base,'RGB','IdleInk'),(active,'RGB','RedInk'),(row,'','Choice')]:
        assert edit.connect_material_expressions(src,channel,swap,label)
    assert edit.connect_material_property(swap,'',P.MP_BASE_COLOR)
    edit.recompile_material(paper)
    assert assets.save_loaded_asset(paper,False)
    machine.set_material(0,paper)
    assert assets.save_loaded_asset(machine,False)
cube=asset('/Engine/BasicShapes/Cube')

def xyz(x,y,z):return u.Vector(1000+x,y,-2600+z)
def mark(a,label):
    a.set_editor_property('tags',[tag])
    a.set_folder_path('Underground/Writing Room')
    a.set_actor_label('Cell - '+label)
    return a
def mesh(label,obj,p,scale=(1,1,1),yaw=0,mat=None,solid=True):
    a=mark(api.spawn_actor_from_object(obj,xyz(*p),u.Rotator(yaw=yaw)),label)
    a.set_actor_scale3d(u.Vector(*scale))
    c=a.static_mesh_component
    c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
    c.set_editor_property('generate_overlap_events',False)
    if mat:c.set_material(0,mat)
    return a
def panel(label,p,size,mat):
    mesh(label,cube,p,[x/100 for x in size],mat=mat)
def light(label,p,color,r,intensity):
    a=mark(api.spawn_actor_from_class(u.PointLight,xyz(*p),u.Rotator(pitch=-90)),label)
    c=a.get_component_by_class(u.PointLightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_property('intensity_units',u.LightUnits.UNITLESS)
    c.set_use_inverse_squared_falloff(False)
    c.set_light_falloff_exponent(2)
    c.set_attenuation_radius(r)
    c.set_light_color(u.LinearColor(*color,1))
    c.set_intensity(intensity)
    c.set_cast_shadows(False)
    c.set_editor_property('max_draw_distance',2000)
    c.set_editor_property('max_distance_fade_range',150)
def parts():return [a for a in api.get_all_level_actors() if a.actor_has_tag(tag)]
def place_library():
    mesh('Pocket book',pocket,(-134,35,78.01),yaw=122,solid=False)
    mesh('Books',books,(-154,0,78.01),yaw=90,solid=False)
    mesh('Survey',survey,(-240,0,0),yaw=90,solid=False)
def place_lantern():
    mesh('Lantern',lantern,(-155,23,78.55),yaw=64)
    mesh('Lantern glass',chimney,(-155,23,78.55),yaw=64,solid=False)
    light('Lantern glow',(-155,23,90),(1,.53,.23),165,7.5)
for level in levels:
    w=io.load_map('/Game/'+level)
    if '-LibraryOnly' in u.SystemLibrary.get_command_line():
        for a in parts():
            if a.get_actor_label() in ('Cell - Books','Cell - Survey','Cell - Pocket book'):assert api.destroy_actor(a)
        place_library()
        assert len(parts())==19
        assert io.save_map(w,'/Game/'+level)
        continue
    if '-LanternOnly' in u.SystemLibrary.get_command_line():
        for a in parts():
            if a.get_actor_label() in ('Cell - Pendant','Cell - Bulb','Cell - Lantern','Cell - Lantern glass') or a.get_component_by_class(u.LightComponent):
                assert api.destroy_actor(a)
        place_lantern()
        assert len(parts())==19
        assert io.save_map(w,'/Game/'+level)
        continue
    for a in parts():assert api.destroy_actor(a)
    panel('Floor',(0,0,-8),(512,432,16),concrete)
    panel('Ceiling',(0,0,288),(512,432,16),concrete)
    for s in [-1,1]:
        panel('End wall '+str(s),(248*s,0,140),(16,432,280),plaster)
        panel('Side wall '+str(s),(0,208*s,140),(480,16,280),plaster)
        panel('End skirting '+str(s),(238.5*s,0,6),(3,400,12),wood)
        panel('Side skirting '+str(s),(0,198.5*s,6),(474,3,12),wood)
    mesh('Writing table',table,(-154,0,0),yaw=90)
    mesh('Writing pad',pad,(-154,-12,0),yaw=90,solid=False)
    mesh('Typewriter',machine,(-150,-21,78.55),yaw=100)
    place_lantern()
    place_library()
    assert len(parts())==19
    assert io.save_map(w,'/Game/'+level)
for level in levels:
    io.load_map('/Game/'+level)
    assert len(parts())==19
    for label,obj in [('Books',books),('Survey',survey),('Pocket book',pocket)]:
        decor,=[a for a in parts() if a.get_actor_label()=='Cell - '+label]
        component=decor.static_mesh_component
        assert component.static_mesh==obj and component.get_material(0)==library
        assert str(component.get_collision_profile_name())=='NoCollision'
        u.log('ROOM '+level+' '+label+' '+str(decor.get_actor_bounds(False)))
    lamp,=[a for a in parts() if a.get_actor_label()=='Cell - Lantern']
    lights=[a for a in api.get_all_level_actors() if a.get_component_by_class(u.LightComponent)
            and 760<a.get_actor_location().x<1240 and abs(a.get_actor_location().y)<200 and -2600<a.get_actor_location().z<-2320]
    assert [a.get_actor_label() for a in lights]==['Cell - Lantern glow']
    assert not any(a.get_actor_label() in ('Cell - Pendant','Cell - Bulb') for a in parts())
    u.log('ROOM only lantern '+level)
    lp,lb=lamp.get_actor_bounds(False)
    assert abs(lp.z-lb.z+2521.45)<.1
    assert sum(a.actor_has_tag('SaveTypewriter') for a in api.get_all_level_actors())==1
    desk,=[a for a in parts() if a.get_actor_label()=='Cell - Writing pad']
    writer,=[a for a in parts() if a.get_actor_label()=='Cell - Typewriter']
    dp,db=desk.get_actor_bounds(False)
    wp,wb=writer.get_actor_bounds(False)
    assert abs(dp.z+db.z-wp.z+wb.z)<.12
    u.log('ROOM verified '+level+' '+str(wp))



