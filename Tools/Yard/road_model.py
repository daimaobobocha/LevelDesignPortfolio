"""Blender --background --python road_model.py -- <FBX directory>. Units cm."""
from pathlib import Path
import math, sys, random
sys.dont_write_bytecode=True
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as m
import timber_barrier
import gravel
from road_layout import SETBACK, drive_width

rng=random.Random(7051)
# Plan in UE coordinates. Mirror Y for the project's FBX import convention.
def box(x,y,z,w,d,h,c):
    m.box(x,-y,z,w,d,h,c)

def export(name,hulls,warning_start=None):
    mesh=m.asset(name,warning_start=warning_start)
    # Export separate simple collision for the deck, posts and verge rail.
    bpy.ops.object.select_all(action='DESELECT')
    for i,(x,y,z,w,d,h) in enumerate(hulls):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,-y,z))
        o=bpy.context.object
        o.name='UCX_%s_%02d'%(name,i)
        o.dimensions=(w,d,h)
    for o in bpy.context.scene.objects:
        o.select_set(o==mesh or o.name.startswith('UCX_'+name+'_'))
    bpy.context.view_layer.objects.active=mesh
    bpy.ops.export_scene.fbx(filepath=str(m.out/(name+'.fbx')),use_selection=True,
        object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
        colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)

# Preserve the random sequence used by the highway.
for _ in range(22):rng.randrange(4)
for _ in range(24):rng.randrange(3)
m.asset('SM_RoadApproach',gravel.outside_walk(),gravel.shoulder_tint)
gravel.bake()

# Centreline at local X=4700. The near verge reaches back to the fixed fence.
for x,w in [(3760-SETBACK/2,680+SETBACK),(5950,1300)]:
    box(x,0,-4.5,w,16000,11.4,'526139')
# Grade both banks into the existing flat verge, flattening out at the asphalt.
for side in (-1,1):
    prev = None
    rows = round((gravel.END-3420)/19)
    for i in range(rows+1):
        x = 3420+(gravel.END-3420)*i/rows
        fade = gravel.ramp((gravel.END-30-x)/75)
        row = []
        for d,z in [(-7,.85),(6,2.78),(17,4.65),(170,4.65),(340,.85)]:
            y = -700+side*(drive_width(x,side)+d)
            row.append((x-SETBACK,-y,.85+(z-.85)*fade))
        if prev:
            for j in range(len(row)-1):
                quad = [prev[j],prev[j+1],row[j+1],row[j]]
                tint=('40482D','495732','526139','526139')[j]
                m.solid(quad if side>0 else quad[::-1],[(0,1,2,3)],tint)
        prev = row
cuts=[(0,7,'414142'),(7,19,'F7B731'),(19,87,'484849'),(87,136,'414143'),
      (136,236,'474749'),(236,285,'414143'),(285,343,'48484A'),
      (343,357,'F2F1E6'),(357,600,'393A3C')]
for side in (-1,1):
    for a,b,c in cuts:
        box(4700+side*(a+b)/2,0,-4,b-a,16000,13.6,c)
    for y in range(-8000,8000,100):
        for i in (0,33,66):
            box(4700+side*377,y+i+10,2.97,26,14,.32,'252728')
        if y%500==0:
            box(4700+side*13,y,3.45,10,10,1.26,'F6D584')
    for i in range(32):
        y=-7750+i*500
        box(4700+side*614,y,2.05,28,500,1.6,rng.choice(['696355','665E51','726857']))
# Grass along the edges, leaving the two approaches open.
for side in (-1,1):
    for i in range(1700):
        y=rng.uniform(-7990,7990)
        x=4700+side*rng.uniform(635,885)
        if side<0 and (abs(y+700)<260 or abs(y-150)<98):continue
        for j in range(4):
            X=x+rng.uniform(-4,4);Y=y+rng.uniform(-5,5);h=rng.uniform(6,26)
            t=rng.random()*math.tau
            m.solid([(X-1,-Y,1),(X+1,-Y,1),(X+6*math.sin(t),-Y+5*math.cos(t),h)],[(0,1,2)],rng.choice(['74814C','42572E','8C8C50']))
# Corrugated galvanized barrier along the opposite verge.
for i in range(80):
    y=-7900+i*200
    box(5406,y,35,12,13,70,'5C6061')
    if i%4==0:
        box(5385,y,81,7,13,29,'3C4044')
        box(5380,y,87,4,10,10,'EFBA56')
for (x,z),(X,Z) in zip([(5398,45),(5387,51),(5394,59),(5387,67)],[(5387,51),(5394,59),(5387,67),(5398,74)]):
    m.solid([(x,-8000,z),(X,-8000,Z),(X,8000,Z),(x,8000,z)],[(0,1,2,3)],'9C9F9E')
# Keep the existing side barriers along the exposed edges of the level, not
# across the new flat area. The verge and asphalt share a single collision deck.
cx,width=5010-SETBACK/2,3180+SETBACK
export('SM_Roadway',[(cx,0,-8,width,16000,20),(5395,0,38,20,16000,74),
    (6590,0,200,20,16000,400),(cx,-7980,200,width,30,400),(cx,7980,200,width,30,400),
    (3430-SETBACK,-6355,200,20,3290,400),(3430-SETBACK,6355,200,20,3290,400)])

# Curved street-light arm with an amber diffuser and reflective collar.
def pipe(a,b,r,R,c):
    x,z=a;X,Z=b
    dx,dz=X-x,Z-z
    mag=math.hypot(dx,dz)
    pts=[]
    for px,pz,rad in [(x,z,r),(X,Z,R)]:
        for i in range(12):
            t=i*math.tau/12
            pts.append((px+rad*dz/mag*math.cos(t),rad*math.sin(t),pz-rad*dx/mag*math.cos(t)))
    m.solid(pts,[(i,(i+1)%12,(i+1)%12+12,i+12) for i in range(12)],c)
pipe((0,0),(0,70),17,13,'42474A')
pipe((0,70),(0,636),10,6,'666D70')
for z in (12,64,92,112,613):pipe((0,z),(0,z+7),14 if z<70 else 10.3,14 if z<70 else 10.3,'D4943A' if z in (92,112) else '252D30')
arc=[(0,636),(5,659),(15,681),(34,699),(65,712),(102,717),(222,717)]
for a,b in zip(arc,arc[1:]):pipe(a,b,5.5,5.5,'717677')
box(250,0,717,99,42,10,'343A40')
box(250,0,724,77,35,6,'606164')
box(260,0,710,72,34,5,'C3B9A1')
box(260,0,706,65,29,4,'FFE7B4')
export('SM_RoadLantern',[(0,0,328,24,24,656)])

timber_barrier.build(export)

# Only the short return beside the brick house has a torn lower sheet.
m.W=240
m.rng=random.Random(427)
m.steel(False,crawl=True)
export('SM_Fence_Steel_Crawl',[
    (-85,0,103,70,14,206),(85,0,103,70,14,206),(0,0,158,100,14,96)])
