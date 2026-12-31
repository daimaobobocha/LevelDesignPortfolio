"""Trim the shared first-floor foundation to the house footprint; run in UE editor."""
import unreal as u
from pathlib import Path
import tempfile,shutil

api=u.get_editor_subsystem(u.EditorActorSubsystem)
maps=('LVL_LevelBuild','LVL_LevelBuild_Graybox')
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
backup=Path(tempfile.mkdtemp(prefix='RE01_PrePorchTrim_'))
u.log('TRIM backup '+str(backup))
for m in maps:shutil.copy2(root/'Content'/(m+'.umap'),backup/(m+'.umap'))
cube=u.load_asset('/Engine/BasicShapes/Cube')
grid=u.load_asset('/Game/LevelPrototyping/Materials/MI_PrototypeGrid_Gray')
steel=u.load_asset('/Game/Props/Yard/SM_Fence_Steel')
crawl=u.load_asset('/Game/Props/Yard/SM_Fence_Steel_Crawl')
wood=u.load_asset('/Game/Props/Yard/SM_Fence_Cedar')
broken=u.load_asset('/Game/Props/Yard/SM_Fence_Cedar_Broken')
assert cube and grid and steel and wood and crawl and broken
# Fill the fence returns left by the former railings. Keep the two door approaches.
parts={
    'Front landing':(cube,2150,150,150,0,(3,2.4,1)),
    'Rear landing':(cube,-100,250,150,0,(2,2.6,1)),
    'Wood north':(broken,-100,1500,100,180,(200/240,1,1)),
    'Wood south':(wood,-100,-1200,100,0,(200/240,1,1)),
    'Wood south turn':(wood,-8,-1046,100,90,(292/240,1,1)),
    'Steel north':(steel,2141,1790,100,180,(318/240,1,1)),
    'Steel north turn':(crawl,1990,1641.25,100,-90,(282.5/240,1,1)),
    'Steel south':(steel,2160,-1390,100,0,(280/240,1,1)),
    'Steel south turn':(steel,2028,-1261.25,100,-90,(242.5/240,1,1)),
}
prefix='Porch trim - '
def trace(w,x,y,z):
    h=u.SystemLibrary.line_trace_single(w,u.Vector(x,y,z),u.Vector(x,y,-310),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
    return round(h.to_tuple()[4].z,1) if h else -1000

def interior(w):
    pts=[(x,y,302) for x in range(55,1960,95) for y in range(-845,1460,95)]
    pts.extend((x,y,301) for x in range(675,1950,95) for y in [-1090,-977])
    pts.extend((x,y,610) for x in range(-140,2020,145) for y in range(-1150,1680,145))
    # These two samples lie exactly on shared wall edges. Probe both faces.
    for x,y in ((150,300),(730,1460)):
        pts.remove((x,y,610))
        pts.extend((x+dx,y+dy,610) for dx in (-10,0,10) for dy in (-3,-.5,.5,3))
    return {p:trace(w,*p) for p in pts}

def trim(w):
    actors=api.get_all_level_actors()
    brushes={a.get_name():a for a in actors if isinstance(a,u.Brush)}
    rails=[]
    for name,a in brushes.items():
        c,e=a.get_actor_bounds(False)
        if not name.startswith('Brush_') or not name[6:].isdigit() or not 144<=int(name[6:])<=254:continue
        if abs(c.x+190)<1 or abs(c.y+1390)<1 or abs(c.y-1790)<1 or (abs(c.x+90)<1 and round(c.y) in (-590,490)):
            if 220<=round(c.z)<=310 and round(c.z+e.z)<=420:rails.append(a)
    u.log('TRIM rails '+str(len(rails)))
    assert len(rails) in (0,106),len(rails)
    if rails:assert api.destroy_actors(rails)
    for name,x,y,wid,dep in [('Brush_2',1000,300,2000,2400),('Brush_107',1310,-1020,1340,240)]:
        a=brushes[name]
        assert a.get_editor_property('brush_type')==u.BrushType.BRUSH_ADD
        a.modify()
        a.set_actor_location(u.Vector(x,y,150),False,True)
        a.set_actor_scale3d(u.Vector(wid/200,dep/200,.5))
    u.SystemLibrary.execute_console_command(w,'MAP REBUILD')
    old={a.get_actor_label():a for a in api.get_all_level_actors()}
    for label,(mesh,x,y,z,yaw,scale) in parts.items():
        p=u.Vector(x,y,z)
        a=old.get(prefix+label) or api.spawn_actor_from_object(mesh,p)
        a.modify()
        a.set_actor_label(prefix+label)
        a.set_folder_path('Exterior/Entry Landings')
        a.set_actor_location_and_rotation(p,u.Rotator(yaw=yaw),False,True)
        a.set_actor_scale3d(u.Vector(*scale))
        c=a.static_mesh_component
        c.modify()
        if c.static_mesh!=mesh:c.set_editor_property('static_mesh',mesh)
        c.set_collision_profile_name('BlockAll')
        if mesh==cube:c.set_material(0,grid)

def check(w,orig):
    now=interior(w)
    diff=[(p,v,now[p]) for p,v in orig.items() if abs(v-now[p])>1 and not (p[2]==610 and v<=300 and now[p]==100 and (p[0]<0 or p[0]>2000 or p[1]>1500 or p[1]<-900))]
    u.log('TRIM interior checks '+str((len(orig),len(diff),diff[:12])))
    assert not diff,diff[:12]
    for x,y in [(1000,1670),(500,-1080),(1350,-1245),(-145,900),(-75,-670),(2160,790),(2240,1290),(2220,-1250)]:
        h=trace(w,x,y,342)
        assert h==100,(x,y,h)
    for x,y in [(-118,245),(2110,150),(2240,155)]:
        assert trace(w,x,y,240)==200,(x,y)
    assert abs(trace(w,330,1570,650)-500)<1
    a=[a for a in api.get_all_level_actors() if a.get_actor_label().startswith(prefix)]
    assert len(a)==len(parts)
    return sorted((v.get_actor_label(),v.get_actor_location().to_tuple()) for v in a)

before={}
for m in maps:
    w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+m)
    before[m]=interior(w)
    trim(w)
    check(w,before[m])
    assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/'+m)
states=[]
for m in maps:
    w=u.EditorLoadingAndSavingUtils.load_map('/Game/'+m)
    states.append(check(w,before[m]))
    u.log('TRIM PASS '+m)
assert states[0]==states[1]



