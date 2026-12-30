"""Blender --background --python car_model.py -- <stage>. Local front is -X."""
import sys
from pathlib import Path
from math import cos,sin,pi,tau
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import model as m
from model import box, prism, rod, solid
from road_layout import HEADLIGHT

paint='506D70'
edge='789090'
shade='354D53'
trim='20272B'
rubber='17191B'
chrome='B5B8B0'
glass='16232F'
rim='7D8380'

def face(pts,c):
    solid(pts,[tuple(range(len(pts)))],c)

def loft(sections,c):
    # Each ring is a chamfered rectangle at one body height.
    rings=[]
    for z,x0,x1,w,b in sections:
        ring=[(x0,-w+b,z),(x0+b,-w,z),(x1-b,-w,z),(x1,-w+b,z),
              (x1,w-b,z),(x1-b,w,z),(x0+b,w,z),(x0,w-b,z)]
        if rings:
            for i in range(8):
                face([rings[-1][i-1],rings[-1][i],ring[i],ring[i-1]],c)
        rings.append(ring)
    face(rings[0][::-1],c)
    face(rings[-1],c)

def disc(x,y,z,r,width,color,n=32):
    points=[(x+r*cos(tau*i/n),z+r*sin(tau*i/n)) for i in range(n)]
    prism(points,y,width,color)

# Chassis and flared fenders, with clearance for all four tyres.
box(0,0,35,416,138,24,trim)
axles=(-144,142)
silhouette=[(-228,38)]
for x in axles:
    silhouette.extend((x-43*cos(i*pi/16),38+44*sin(i*pi/16)) for i in range(17))
silhouette.extend([(223,38),(226,50),(226,95),(-227,95)])
prism(silhouette,0,179,paint)
loft([(94,-227,226,90,5),(100,-224,225,89,6),(105,-217,224,86,7)],paint)
loft([(104,-218,-87,81,5),(108,-205,-90,75,5)],shade)
for s in (-1,1):
    for x in axles:
        for i in range(16):
            t=i*pi/16
            def arch(r,a):return x-r*cos(a),38+r*sin(a)
            prism([arch(41,t),arch(41,t+pi/16),arch(48,t+pi/16),arch(48,t)],s*89,17,trim)
        disc(x,s*82,38,38,26,rubber)
        disc(x,s*95,38,34,2,'252929')
        disc(x,s*96,38,24,2,trim)
        disc(x,s*97,38,22,2,rim)
        disc(x,s*98,38,18,1,'4C5253')
        for j in range(36):
            t=j*tau/36
            a,b=cos(t),sin(t)
            rod((x+37*a-2*b,38+37*b+2*a),(x+37*a+2*b,38+37*b-2*a),s*82,2.4,26.6,'212426')
        for j in range(8):
            a,b=cos(j*tau/8),sin(j*tau/8)
            disc(x+14*a,s*99,38+14*b,3.4,1,rubber,10)
            disc(x+8*a,s*99,38+8*b,1.2,1.6,chrome,6)
        disc(x,s*99,38,6,5,trim,12)
        disc(x,s*102,38,4,2,rim,12)
        box(x+44,s*84,28,2,22,26,rubber)
    box(-1,s*92,35,181,15,5,trim)
    box(-1,s*99,37,176,2,1.6,rim)
    for x,w in [(-208,39),(-1,187),(205,39)]:
        box(x,s*90,53,w,3,24,shade)
        box(x,s*92,65,w,3,4,trim)
    box(0,s*90,96,446,2,1.4,edge)
    for x in (-87,19,122):
        box(x,s*90,80,1,1,32,trim)
        if x<100:box(x,s*92,53,1,1,26,trim)
    for x in (5,106):
        box(x,s*91,86,16,3,5,trim)
        box(x,s*93,87,12,2,1.8,chrome)
    box(-197,s*90,82,8,2,5,'EB7D21')
    box(217,s*90,77,14,2,24,'932B20')

# Sloping windscreen and continuous glazing with separate door pillars.
loft([(104,-90,222,86,5),(158,-49,207,75,6)],glass)
for s in (-1,1):
    for lo,hi,w in [(-89,-48,7),(17,20,8),(122,120,7),(219,205,10)]:
        face([(lo-w,s*87,104),(lo+w,s*87,104),(hi+w,s*76,158),(hi-w,s*76,158)],paint)
    for a,b in [(-63,8),(29,111),(131,195)]:
        face([(a,s*78,149),(b,s*78,149),(b,s*77,154),(a+3,s*77,154)],'2A3941')
    box(66,s*87,105,312,3,3,trim)
    box(-66,s*92,112,8,21,5,trim)
    box(-70,s*104,118,11,19,13,trim)
    box(-64,s*104,118,1,16,10,rim)
    for x in (-25,78,178):
        box(x,s*59,169,8,5,9,trim)
    box(75,s*59,174,222,5,5,trim)
    # Windscreen wiper.
    face([(-89,s*63,108),(-89,s*7,108),(-86,s*8,111),(-86,s*64,111)],trim)
loft([(157,-50,210,76,6),(161,-52,211,78,7),(166,-43,204,72,9)],paint)
for x in (-20,173):box(x,0,175,5,143,4,trim)

# Grille, lamps, ribbed lenses and bumper.
box(-228,0,78,5,176,36,trim)
box(-231,0,79,3,89,29,chrome)
box(-233,0,79,2,85,26,rubber)
for z in range(69,91,4):box(-234,0,z,2,84,1.6,rim)
for y in (-30,-15,0,15,30):box(-235,y,79,1,1.2,24,trim)
box(-236,0,79,1,13,7,chrome)
box(-237,0,79,1,9,4,shade)
for s in (-1,1):
    y=s*HEADLIGHT[1]
    box(-231,y,79,6,39,25,rim)
    box(-234,y,79,2,36,22,rubber)
    box(-235,y,79,2,33,18,'FFF3CF')
    for j in range(-14,15,4):box(-236.5,y+j,79,.8,.6,18,'DBCDA9')
    box(-235,s*86,79,3,5,19,'F68621')
    box(-232,y,61,3,32,6,'E38932')
    box(-231,s*71,39,4,15,7,'CAB890')
    box(-242,s*50,51,9,10,22,rubber)
    box(227,s*79,77,4,17,34,trim)
    for z,col in [(66,'C1B7A1'),(77,'F6250C'),(88,'D96619')]:
        box(230,s*79,z,3,15,9,col)
    box(228,s*57,80,4,6,25,shade)
    box(223,s*65,24,21,8,7,trim)
box(227,0,94,3,137,4,chrome)
box(228,0,84,3,26,5,trim)
for s in (-1,1):
    box(231*s,0,51,17,187,16,trim)
    box(240*s,0,54,2,182,3,rim)
    box(241*s,0,49,2,40,14,'C6BF9C')
    for j in range(-15,16,5):
        box(242.2*s,j,49,1,2.5,7,trim)
        box(242.3*s,j+1,52,1,2,1,trim)

name='SM_Parked4x4'
vehicle=m.asset(name)
bpy.ops.object.select_all(action='DESELECT')
for i,(x,z,w,d,h) in enumerate([(0,58,470,186,89),(80,134,264,158,64),
                                 (-144,18,70,188,36),(142,18,70,188,36)]):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,0,z))
    hull=bpy.context.object
    hull.name='UCX_%s_%02d'%(name,i)
    hull.dimensions=(w,d,h)
for o in bpy.context.scene.objects:o.select_set(o==vehicle or o.name.startswith('UCX_'))
bpy.context.view_layer.objects.active=vehicle
bpy.ops.export_scene.fbx(filepath=str(m.out/(name+'.fbx')),use_selection=True,
    object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
    colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
