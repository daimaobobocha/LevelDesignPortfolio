"""Blender --background --python picnic_model.py -- <stage>. Centimetres."""
import sys, random
from math import sin, cos, tau
from pathlib import Path
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

rng=random.Random(514)
iron='414647'
bolt='A9A196'
green='3C6059'
cedar=['AB7852','B7875B','A57550','B08059','B7855E','A8754A']

def beam(a,b,w,h,color=None):
    # Bevel the four long edges. Keep the wide face up on horizontal planks.
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=Vector((0,0,1)).cross(axis)
    if u.length<.01:u=Vector((1,0,0))
    u.normalize()
    v=axis.cross(u)
    w,h=w/2,h/2
    r=min(.42,w*.25,h*.25)
    ring=[(-w+r,-h),(w-r,-h),(w,-h+r),(w,h-r),(w-r,h),(-w+r,h),(-w,h-r),(-w,-h+r)]
    pts=[p+s*u+t*v for p in (a,b) for s,t in ring]
    faces=[(j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8)]
    m.solid(pts,faces+[tuple(reversed(range(8))),tuple(range(8,16))],color or rng.choice(cedar))
    if color:return
    # Tapered streaks following the grain.
    for normal,across in ((v*h,u*(w-r)),(u*w,v*(h-r)),(-u*w,v*(h-r))):
        for _ in range(5):
            p=a+normal*1.013+across*rng.uniform(-.94,.94)
            t=rng.uniform(0,.8)
            d=rng.uniform(.07,.98-t)
            m.solid([p+(b-a)*t,p+(b-a)*(t+.4*d)+across*.056,p+(b-a)*(t+d)],
                    [(0,1,2)],rng.choice(['805739','905F43','D2A67C']))

def tube(a,b,r,c=iron,n=10):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    ring=[r*(u*cos(i*tau/n)+v*sin(i*tau/n)) for i in range(n)]
    m.solid([p+d for p in (a,b) for d in ring],
            [tuple(reversed(range(n))),tuple(range(n,2*n))]+
            [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],c)

def export(name,hulls):
    obj=m.asset(name)
    for i,(x,y,z,w,d,h) in enumerate(hulls):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
        hull=bpy.context.object
        hull.name='UCX_%s_%02d'%(name,i)
        hull.dimensions=(w,d,h)
    for o in bpy.context.scene.objects:
        o.select_set(o==obj or o.name.startswith('UCX_'+name+'_'))
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(m.out/(name+'.fbx')),use_selection=True,
        object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
        colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)

# Trestle table with a recessed stretcher, inset fasteners and plank gaps.
for i in range(-3,4):
    y=i*13
    beam((-92,y,74),(92,y,74),12.3,4.4)
    for x in (-66,66):
        for dy in (-3.7,3.7):tube((x,y+dy,76),(x,y+dy,76.4),.57,iron)
for s in (-1,1):
    x=s*66
    beam((x,-43,68),(x,43,68),10,8)
    for sign in (-1,1):
        X=x+sign*4.1
        beam((X,sign*37,-1),(X,-sign*32,68),8,10)
    tube((x-9,0,35),(x+9,0,35),2,iron)
    tube((x-9.5,0,35),(x+9.5,0,35),1.2,bolt,6)
    beam((x,0,33),(s*24,0,70),6,7,'865B40')
beam((-76,0,30),(76,0,30),7,9)
export('SM_PicnicTable',[(0,0,69,184,90,14)]+[(s*66,0,31,16,70,64) for s in (-1,1)])

# Folding chairs face local -Y (+Y in UE). Painted steel X frames, wood slats.
for s in (-1,1):
    for x,y in [(23*s,-24),(20*s,24)]:
        tube((x,y,1),(x,-y*.83,45),1.55,green)
        tube((x,y,-.5),(x,y*.86,5),1.9,iron)
    tube((23*s,19,43),(23*s,31,91),1.65,green)
    tube((18*s,0,25),(25*s,0,25),2.5,green)
    tube((24*s,0,25),(25.6*s,0,25),1.35,bolt,6)
    beam((s*21,-21,42),(s*21,21,42),3.5,4,green)
    tube((-21,s*16,9),(21,s*16,9),1.1,green)
for i in range(-2,3):
    beam((-24,8.6*i,46),(24,8.6*i,46),8,2.8)
    for x in (-21,21):tube((x,8.6*i,47),(x,8.6*i,47.6),.65,iron)
for z in (66,77,88):
    y=16+(z-43)*.25
    beam((-25,y,z),(25,y,z),3.4,9.5)
    for x in (-23,23):tube((x,y-2.2,z),(x,y,z),.9,bolt)
export('SM_PicnicChair',[(0,0,23,46,43,48),(0,24,69,48,9,46)])

# Free-standing A-frame garden swing. Twin rope slings carry a two-seat bench.
for s in (-1,1):
    x=110*s
    for j in (-1,1):
        beam((x,j*89,0),(x,j*4,234),12,12)
        beam((x,j*89,-1),(x,j*83,16),12.8,12.8,iron)
        beam((x,j*37,144),(x-s*47,0,228),7,7)
        tube((x-9,j*53,100),(x+12,j*53,100),1.6,bolt,6)
    beam((x+8*s,-63,100),(x+8*s,63,100),6,12)
    beam((x-9,-15,215),(x-9,15,215),4,13,iron)
    beam((x+9,-15,215),(x+9,15,215),4,13,iron)
    for y in (-9,9):tube((x-12,y,215),(x+12,y,215),1.8,bolt,6)
beam((-137,0,235),(137,0,235),17,18)
for i in range(6):
    beam((-77,-22+i*9,55),(77,-22+i*9,55),8.4,3.3)
    beam((-77,24+i*1.55,62+i*8.5),(77,24+i*1.55,62+i*8.5),3,7.9)
for x in (-71,0,71):
    beam((x,-29,50),(x,30,50),6,7)
    beam((x,25,50),(x,36,109),5,5)
    if x==0:continue
    beam((x,-20,53),(x,-20,76),5,5)
    beam((x,-28,77),(x,32,77),10,4)
    X=x*1.12
    m.box(X,0,235,6,18,19,iron)
    tube((X,0,225),(X,0,215),2.1,bolt)
    for sign in (-1,1):
        y=sign*23
        tube((x,y,50),(X,y,50),1.75,iron)
        tube((X,y,50),(X,0,217),1.3,'BD955E')
        for j in range(7):
            tube((X,y*(1-j/167),50+j),(X,y*(1-(j+.88)/167),50+j+.88),1.9,'8B643B')
export('SM_WoodenGardenSwing',[(0,0,235,274,17,18),(0,0,51,156,55,13),(0,29,82,155,12,55)]
       +[(s*110,0,70,18,169,142) for s in (-1,1)])
