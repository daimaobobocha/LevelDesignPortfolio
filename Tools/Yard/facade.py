"""Author two exterior materials, import the facade and sync the support columns."""
import unreal as u
import shutil,tempfile
from pathlib import Path
stage=Path(u.SystemLibrary.get_command_line().split('-YardStage=')[1].split()[0])
folder='/Game/Props/Yard'
tools=u.AssetToolsHelpers.get_asset_tools()
assets=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
P=u.MaterialProperty
def finish(brick):
    name='M_RedBrick' if brick else 'M_PouredConcrete'
    mat=assets.load_asset(folder+'/'+name) if assets.does_asset_exist(folder+'/'+name) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    def node(cls,x,y):return edit.create_material_expression(mat,cls,x,y)
    def shader(pins,code,output,x):
        n=node(u.MaterialExpressionCustom,x,0)
        inputs=[]
        for key in pins:
            pin=u.CustomInput()
            pin.set_editor_property('input_name',key)
            inputs.append(pin)
        n.set_editor_property('inputs',inputs)
        n.set_editor_property('code',code)
        n.set_editor_property('output_type',output)
        for key,(src,channel) in pins.items():assert edit.connect_material_expressions(src,channel,n,key)
        return n
    wp=node(u.MaterialExpressionWorldPosition,-1900,-200)
    nm=node(u.MaterialExpressionPixelNormalWS,-1900,180)
    uv=shader({'PosWS':(wp,''),'SurfN':(nm,'')},'''
float3 v=abs(SurfN);
return v.z>0.7 ? PosWS.xy : float2(v.x>v.y?PosWS.y:PosWS.x,PosWS.z);
''',u.CustomMaterialOutputType.CMOT_FLOAT2,-1530)
    tiling=node(u.MaterialExpressionMultiply,-1260,160)
    tiling.set_editor_property('const_b',.00625 if brick else .0033)
    assert edit.connect_material_expressions(uv,'',tiling,'A')
    tex=node(u.MaterialExpressionTextureSample,-990,170)
    tex.set_editor_property('texture',assets.load_asset('/Game/HoudiniShowcase/Garage/T_Concrete_Albedo'))
    assert edit.connect_material_expressions(tiling,'',tex,'UVs')
    code='''
float grain=clamp(dot(GrainRGB,float3(.3,.55,.15)),.02,.85);
float2 p=PlaneCM;
'''
    code+=('''
float2 size=float2(24,8.5);
float2 q=p/size;
q.x+=frac(floor(q.y)*.5);
float2 id=floor(q);
float3 hash=frac(id.xyx*float3(.1031,.1030,.0973));
hash+=dot(hash,hash.yzx+33.33);
float2 tone=frac((hash.xx+hash.yz)*hash.zy);
float2 d=(.5-abs(frac(q)-.5))*size;
float edge=min(d.x,d.y);
// Integrate the mortar lines over the pixel footprint to prevent distant striping.
float2 span=max(fwidth(p),.025);
float2 gap=.53-grain*.08;
float2 lo=frac(q)*size-span*.5-gap;
float2 hi=lo+span;
float2 fill=size-2.*gap;
float2 A=floor(lo/size)*fill+min(frac(lo/size)*size,fill);
float2 B=floor(hi/size)*fill+min(frac(hi/size)*size,fill);
float2 coverage=saturate((B-A)/span);
float fade=smoothstep(.22,.85,max(span.x/size.x,span.y/size.y));
coverage=lerp(coverage,fill/size,fade);
float body=coverage.x*coverage.y;
tone=lerp(tone,float2(.5,.5),fade*.85);
float3 fired=lerp(float3(.195,.038,.019),float3(.435,.104,.045),tone.x);
fired*=lerp(.70,1.12,tone.y)*(.72+grain*1.15);
float bevel=(1.-smoothstep(.35,1.18,edge))*(1.-smoothstep(.3,1.8,max(span.x,span.y)));
fired*=1.+bevel*(frac(q.y)>.5?.18:-.26);
float3 mortar=float3(.31,.264,.214)*(.68+grain*.9);
return lerp(mortar,fired,body);
''' if brick else '''
float2 joints=(.5-abs(frac(p/180.+.5)-.5))*180.;
float seam=smoothstep(.12,.65,min(joints.x,joints.y));
return float3(.35,.34,.315)*(.54+grain*1.38)*lerp(.78,1.,seam)*lerp(.69,1.08,saturate(FaceDir.z));
''')
    base=shader({'PlaneCM':(uv,''),'GrainRGB':(tex,'RGB'),'FaceDir':(nm,'')},code,u.CustomMaterialOutputType.CMOT_FLOAT3,-620)
    assert edit.connect_material_property(base,'',P.MP_BASE_COLOR)
    bounce=node(u.MaterialExpressionMultiply,-305,-190)
    bounce.set_editor_property('const_b',.036)
    assert edit.connect_material_expressions(base,'',bounce,'A')
    assert edit.connect_material_property(bounce,'',P.MP_EMISSIVE_COLOR)
    for i,(prop,val) in enumerate([(P.MP_ROUGHNESS,.87),(P.MP_SPECULAR,.13)]):
        s=node(u.MaterialExpressionConstant,-295,200+130*i)
        s.set_editor_property('r',val)
        assert edit.connect_material_property(s,'',prop)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat
brick,concrete=finish(True),finish(False)
def import_part(name,mat):

    file=stage/(name+'.fbx')
    assert file.exists()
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
    cfg.auto_generate_collision=False
    cfg.generate_lightmap_u_vs=False
    cfg.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    cfg.normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    cfg.convert_scene=True
    cfg.force_front_x_axis=False
    for k,v in dict(automated=True,replace_existing=True,replace_existing_settings=True,
                    save=False,destination_path=folder,destination_name=name,
                    filename=str(file),factory=u.FbxFactory(),options=config).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    mesh=assets.load_asset(folder+'/'+name)
    assert mesh and len(mesh.get_editor_property('static_materials'))==1
    mesh.set_material(0,mat)

    if name=='SM_PorchColumn':
        collision=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
        collision.remove_collisions(mesh)
        assert collision.add_simple_collisions(mesh,u.ScriptCollisionShapeType.BOX)>=0
    assert assets.save_loaded_asset(mesh,False)
    return mesh
skin=import_part('SM_RedBrickSkin',brick)
trim=import_part('SM_ExteriorConcrete',concrete)
col=import_part('SM_PorchColumn',concrete)
grid=assets.load_asset('/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray')
api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=['LVL_LevelBuild','LVL_LevelBuild_Graybox']
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_PreFacade_'))
u.log('FACADE backup '+str(backup))
for m in maps:shutil.copy2(root/'Content'/(m+'.umap'),backup/(m+'.umap'))
columns=[(-155,-238),(-155,55),(-155,445),(-155,1360),(2100,940),(2100,1440),(390,1650),(1410,1650)]
targets=['Porch trim - Front landing','Porch trim - Rear landing']+['Frontyard - Step '+str(i) for i in range(1,6)]
def actors():return {a.get_actor_label():a for a in api.get_all_level_actors()}
def expected(gray):
    parts={'Column %02d'%(i+1):(col,u.Vector(x,y,100),grid if gray else concrete) for i,(x,y) in enumerate(columns)}
    if not gray:
        parts['Red brick']=(skin,u.Vector(),brick)
        parts['Concrete']=(trim,u.Vector(),concrete)
    return {'Facade - '+label:v for label,v in parts.items()}
for i,m in enumerate(maps):
    w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+m)
    old=actors()
    if not i:
        for label in targets:
            a=old[label]
            a.modify()
            c=a.static_mesh_component
            c.modify()
            c.set_material(0,concrete)
    for label,(mesh,pos,mat) in expected(i).items():
        a=old.get(label) or api.spawn_actor_from_object(mesh,pos)
        a.modify()
        a.set_actor_label(label)
        a.set_folder_path('Exterior/Facade')
        a.set_actor_location_and_rotation(pos,u.Rotator(),False,True)
        c=a.static_mesh_component
        c.modify()
        c.set_material(0,mat)
        c.set_collision_profile_name('BlockAll' if mesh==col else 'NoCollision')
        c.set_editor_property('cast_shadow',mesh==col)
    assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/'+m)
for i,m in enumerate(maps):
    w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+m)
    saved=actors()
    for label,(mesh,pos,mat) in expected(i).items():
        a=saved[label]
        c=a.static_mesh_component
        assert c.static_mesh==mesh and c.get_material(0)==mat and (a.get_actor_location()-pos).length()<.1
        if mesh==col:
            hit=u.SystemLibrary.line_trace_single(w,pos+u.Vector(-60,0,115),pos+u.Vector(60,0,115),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
            assert hit and a in hit.to_tuple(),label
    for label in targets:assert (saved[label].static_mesh_component.get_material(0)==concrete)==(not i)
    u.log('FACADE PASS '+m)
