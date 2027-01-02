"""Blender Python: crown_victoria.py -- <stage>. Panther sedan, cm, front -X."""
import sys
from pathlib import Path
from math import cos,sin,pi,tau
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import model as m
from model import box,prism,rod,solid
black='171C23'
paint='222932'
edge='38414B'
rubber='101316'
white='E4E3D9'
glass='182934'
chrome='A9B0AD'
gold='C09751'

def face(points,c):
    solid(points,[tuple(range(len(points)))],c)

def disc(x,y,z,r,width,color,n=36):
    prism([(x+r*cos(tau*i/n),z+r*sin(tau*i/n)) for i in range(n)],y,width,color)

def shell(rows,c):
    # Rounded corners at each belt line.
    last=None
    for x0,x1,w,z,b in rows:
        ring=[]
        for x,y,a in [(x0+b,-w+b,pi),(x1-b,-w+b,1.5*pi),(x1-b,w-b,0),(x0+b,w-b,.5*pi)]:
            for i in range(6):
                t=a+pi*i/10
                ring.append((x+b*cos(t),y+b*sin(t),z))
        if last:
            for i in range(len(ring)):face([last[i-1],last[i],ring[i],ring[i-1]],c)
        last=ring
    face(last,c)

axles=(-152,139)
box(0,0,35,490,139,30,rubber)
outline=[(-255,31)]
for x in axles:
    outline.extend((x-38*cos(t),34+39*sin(t)) for t in [pi*i/24 for i in range(25)])
outline.extend([(257,31),(259,77),(-257,77)])
prism(outline,0,190,black)
shell([(-258,259,95,75,18),(-257,260,97,82,21),(-250,257,94,90,22),(-209,248,90,94,20)],paint)
shell([(-247,-88,83,89,16),(-224,-88,76,94,14),(-111,-90,73,99,9)],edge)
shell([(131,258,89,89,19),(152,254,86,97,18),(164,246,78,99,14)],paint)
shell([(-113,177,90,92,14),(-38,107,72,141,13)],glass)
shell([(-43,112,74,139,14),(-34,103,73,145,16),(-16,85,62,149,19)],white)
for s in (-1,1):
    # Painted pillars and brightwork follow the taper of the cabin.
    for low,hi,b,t,c in [(-103,-34,5,4,black),(15,14,5,5,black),(109,84,4,4,black),(149,97,19,10,paint)]:
        face([(low-b,s*91,92),(low+b,s*91,92),(hi+t,s*73,141),(hi-t,s*73,141)],c)
    face([(-83,s*85,109),(110,s*85,109),(98,s*75,135),(-34,s*75,135)],'263944')
    for a,b in [(-28,5),(23,81)]:
        face([(a-7,s*76,134),(b,s*76,134),(b,s*74,138),(a,s*74,138)],'52606A')
    box(10,s*92,94,218,2.6,2.4,chrome)
    # Door skins, rub strips and handles.
    for a,b in [(-101,14),(15,99)]:
        prism([(a,30),(b,30),(b,91),(a,91)],s*96.5,2.7,white)
        box(b-13,s*98.7,85,16,2.8,4,black)
        box(b-13,s*100.2,86,13,1,1,chrome)
    for x,w in [(-219,58),(0,220),(211,65)]:
        box(x,s*96.6,44,w,3.6,6,black)
        box(x,s*98.6,45,w,.6,1,edge)
    box(0,s*97,29,210,2,5,black)
    box(-5,s*98.1,51,190,.6,2,gold)
    box(-5,s*98.1,54,190,.6,2,black)
    box(-81,s*96,99,12,14,5,black)
    box(-82,s*106,105,12,21,11,paint)
    box(-75.8,s*106,105,1,18,8,chrome)
    for x in axles:
        for i in range(24):
            a,b=i*pi/24,(i+1)*pi/24
            def arch(t,r):return x-r*cos(t),34+r*sin(t)
            prism([arch(a,38),arch(b,38),arch(b,40),arch(a,40)],s*95,3,edge)
        for r,y,d,c in [(34,83,24,rubber),(31,95,2,'242628'),(23,96,2,edge),(21,97,2,rubber),(18,98,1,'343A40'),(9,99,3,chrome),(7,101,2,'767E84')]:
            disc(x,s*y,34,r,d,c,48)
        for j in range(12):
            a=tau*j/12
            disc(x+14*cos(a),s*99,34+14*sin(a),2.5,1,rubber,12)
        for j in range(5):
            a=tau*j/5
            disc(x+6*cos(a),s*102,34+6*sin(a),.85,1,chrome,8)
    # Door badge and unique block lettering. Reverse the baseline on the far side.
    def px(x):return -s*x
    disc(px(-77),s*98.3,69,13,.8,gold)
    disc(px(-77),s*99,69,10,.8,'203550')
    star=[(px(-77)+(9 if j%2==0 else 4)*cos(j*pi/5+pi/2),69+(9 if j%2==0 else 4)*sin(j*pi/5+pi/2)) for j in range(10)]
    prism(star,s*99.6,.65,gold)
    paths=[[(0,0),(0,1),(.9,1),(1,.87),(1,.56),(.9,.48),(0,.48)],
           [(0,.1),(0,.9),(.12,1),(.88,1),(1,.9),(1,.1),(.88,0),(.12,0),(0,.1)],
           [(0,1),(0,0),(1,0)],[(.5,0),(.5,1)],
           [(1,.8),(.95,1),(.05,1),(0,.87),(0,.1),(.12,0),(.9,0),(1,.15)],
           [(1,1),(0,1),(0,0),(1,0)]]
    for i,path in enumerate(paths):
        def point(v):return px(-53+i*22+v[0]*15+3*v[1]),60+18*v[1]
        for a,b in zip(path,path[1:]):rod(point(a),point(b),s*98.8,3.7,.9,'152237')
        if i==5:rod(point((0,.5)),point((.9,.5)),s*98.8,3.4,.9,'152237')
    box(-237,s*95.5,70,18,1.6,12,'E98422')
    box(237,s*95.5,77,23,2,18,'A3191F')
    box(239,s*96.6,80,20,.8,2,'EA3631')
    # Roof lightbar with individual lens sections.
    box(4,s*49,149,22,6,9,rubber)
    for j in range(5):
        y=s*(12+j*13)
        box(4,y,158,31,12.6,8,'CE1824' if s<0 else '154ED1')
        box(4,y,162.2,29,11.8,.7,'F14D45' if s<0 else '477DDF')
        for k in (-1,1):
            box(4+k*15.6,y,158,.8,10,3,'EF544B' if s<0 else '609EFA')
    box(4,s*70,158,26,3,7,chrome)
    box(4,s*4,158,31,8,8,chrome)
    # Push bumper and headlights.
    box(-273,s*38,56,10,6,63,rubber)
    box(-278,s*38,58,1.5,6,54,edge)
    box(-264,s*38,45,17,5,7,black)
    box(-259,s*65,73,5,40,19,chrome)
    box(-262,s*65,73,1.6,36,15,'FFF2CD')
    for j in range(-16,17,4):box(-263,s*65+j,73,.5,.6,15,'D7C8A2')
    box(-258,s*87,73,4,7,16,'EC8323')
    box(260,s*70,77,4,35,21,'841721')
    for j in range(3):box(262.5,s*70,71+6*j,1,33,4,'DE2832')
    box(250,s*69,22,32,7,6,chrome)
box(4,0,153,33,142,3,black)
box(4,0,163,29,140,1,edge)
rod((195,98),(208,188),51,.9,.9,black)
box(195,51,99,6,6,3,black)
shell([(-261,-199,92,25,18),(-268,-199,97,40,22),(-266,-199,96,55,18),(-257,-199,94,62,18)],black)
shell([(183,260,92,25,18),(183,266,97,40,22),(183,265,96,55,18),(183,260,94,62,18)],black)
box(-267,0,49,3,159,2,edge)
box(-269,0,44,2,33,15,'CABFA3')
for j in range(-12,14,4):box(-270.3,j,44,.7,2,8,black)

box(267,0,49,3,157,2,edge)
box(262,0,77,3,98,19,black)
box(264,0,84,2,96,2,chrome)
box(265,0,72,2,32,14,'CCC8B7')
for j in range(-12,14,4):box(266.5,j,72,1,2,8,black)
box(-259,0,73,6,90,24,edge)
box(-263,0,73,3,86,21,rubber)
for z in range(65,84,3):box(-265,0,z,1,84,1,edge)
box(-266,0,73,1,14,6,chrome)
box(-267,0,73,1,12,4,'233F63')
for z in (38,61,84):box(-274,0,z,4,75,4,black)

name='SM_CrownVictoriaPolice'
vehicle=m.asset(name)
bpy.ops.object.select_all(action='DESELECT')
for i,(x,z,w,d,h) in enumerate([(0,56,532,188,77),(27,118,210,155,50),
                                 (-152,17,68,188,34),(139,17,68,188,34)]):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,0,z))
    hull=bpy.context.object
    hull.name='UCX_%s_%02d'%(name,i)
    hull.dimensions=(w,d,h)
for o in bpy.context.scene.objects:o.select_set(o==vehicle or o.name.startswith('UCX_'))
bpy.context.view_layer.objects.active=vehicle
bpy.ops.export_scene.fbx(filepath=str(m.out/(name+'.fbx')),use_selection=True,
    object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
    colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
