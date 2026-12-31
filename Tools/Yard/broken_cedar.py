"""Blender --background --python broken_cedar.py -- <FBX directory>."""
import sys
from pathlib import Path
from random import Random
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

name='SM_Fence_Cedar_Broken'
rng=Random(427)
chips=Random(915)
half=107
step=2*half/18

def board(points,y,depth,color):
    # Keep both broad faces and all the split edges visible from either yard.
    if sum(a*d-b*c for (a,b),(c,d) in zip(points,points[1:]+points[:1]))<0:
        points=list(reversed(points))
    m.prism(points,y,depth,color)

def splinters(edge,y,depth):
    for j,(p,q) in enumerate(zip(edge,edge[1:])):
        a,b=p
        c,d=q
        m.solid([(a,y-depth/2,b),(c,y-depth/2,d),(c,y+depth/2,d),(a,y+depth/2,b)],
                [(0,1,2,3)],'D9AA72' if j%2 else 'BF8550')

for x in (-113,113):
    m.box(x,0,95,12,14,190,'69402D')
    m.box(x,0,190,14,16,4,m.dark)
    m.box(x,0,11,13,15,22,m.iron)
    m.prism([(x-7,192),(x+7,192),(x,197)],0,15,m.iron)

# Preserve the neighbouring boards' spacing, grain and nail positions. Leave
# snapped ends above and below the rails and pull the centre pickets out.
for i in range(18):
    x=-half+step*(i+.5)
    l,r=x-step/2+.42,x+step/2-.42
    top=rng.uniform(174,181)
    color=rng.choice(m.wood)
    grain=[]
    for _ in range(5):
        X=rng.uniform(l+1.1,r-1.1)
        h=rng.uniform(12,top-52)
        grain.append((X,h,h+rng.uniform(12,49),rng.choice(['67472E','806043','B1845F'])))
    if 3<=i<=11:continue
    sections={1:[(4,66),(122,top)],2:[(136,top)],12:[(4,53)],
              13:[(4,80),(125,top)],14:[(4,118),(138,top)]}.get(i,[(4,top)])
    for low,high in sections:
        def fracture(z,sign):
            return [(l+(r-l)*j/8,z+sign*chips.uniform(-5,3)+sign*(chips.uniform(6,16) if j%2 else 0))
                    for j in range(9)]
        bottom=[(l,4),(r,4)] if low==4 else fracture(low,-1)
        crown=[(l,top-3),(l+2.5,top),(r-2.5,top),(r,top-3)] if high==top else fracture(high,1)
        board(bottom+crown[::-1],0,4,color)
        for edge,sign in [(bottom,1),(crown,-1)]:
            if len(edge)!=9:continue
            splinters(edge,0,4.03)
            for j in (1,3,5,7):
                a,b=edge[j]
                for face in (-1,1):
                    board([(a,b+sign*1.6),(a-.55,b+sign*8),(a+.2,b+sign*chips.uniform(13,21))],
                          face*2.04,.07,'C9945D')
        for X,h,H,c in grain:
            a,b=max(low+5,h),min(high-5,H)
            if b>a+5:
                for face in (-1,1):
                    board([(X,a),(X+.38,a+5),(X+.14,b)],face*2.06,.1,c)
        for z in (34,147):
            if low<z<high:m.dot(x,-2.6,z,.68,m.dark)

# Shattered rails. The old longitudinal collider is replaced with two ends.
for h,left,right in [(34,-93,40),(147,-80,54)]:
    for s,tip in ((-1,left),(1,right)):
        cut=[(tip+s*chips.uniform(-2,3)-s*(chips.uniform(5,12) if j%2 else 0),h-5.5+j*1.1)
             for j in range(11)]
        board([(s*half,h-5.5)]+cut+[(s*half,h+5.5)],4.8,5.6,'704C32')
        splinters(cut,4.8,5.66)
        for j in (1,5,9):
            x,z=cut[j]
            board([(x+s*1,z),(x+s*11,z-.42),(x+s*15,z+.4)],7.66,.08,'B77E4D')
        for x in range(18):
            X=-half+(x+.5)*step
            if s*(X-tip)>3:m.dot(X,7.8,h,.83,m.dark)

# One loose half-board dangling on its top nail, and chips clear of the route.
board([(51,152),(62,155),(78,56),(74,65),(74,52),(71,61),(69,54),(67,69)],9.7,3.6,'966543')
m.dot(58,11.8,147,1.15,m.iron)
for s in (-1,1):
    for j in range(7):
        x=chips.uniform(50,92) if s>0 else chips.uniform(-99,-81)
        y=chips.uniform(14,48)
        w=chips.uniform(1,3)
        m.solid([(x,y,.55),(x+w,y+.8,1.6),(x+w*1.4,y+chips.uniform(5,18),.55),
                 (x-w,y+3,.48)],[(0,1,2),(0,2,3)],chips.choice(['AF805B','BE925B','875736']))

mesh=m.asset(name)
for i,(a,b) in enumerate([(-120,-72),(38,120)]):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((a+b)/2,0,96))
    hull=bpy.context.object
    hull.name='UCX_%s_%02d'%(name,i)
    hull.dimensions=(b-a,16,192)
for o in bpy.context.scene.objects:o.select_set(o==mesh or o.name.startswith('UCX_'))
bpy.context.view_layer.objects.active=mesh
bpy.ops.export_scene.fbx(filepath=str(m.out/(name+'.fbx')),use_selection=True,
    object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
    colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
