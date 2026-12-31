"""Blender --background --python bin_bags.py -- <FBX directory>. Units cm."""
import bpy,sys
from pathlib import Path
from math import sin,cos,tau,exp
from random import Random
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

name='SM_BlackBinBags'
rng=Random(11307)
segments=64
vertices,faces,shades=[],[],[]

def rings(rows,close_bottom=True,close_top=True):
    first=len(vertices)
    for j,row in enumerate(rows):
        for i,(p,c) in enumerate(row):
            vertices.append(p)
            shades.append(c)
            if j:
                a=first+(j-1)*segments+i
                b=first+(j-1)*segments+(i+1)%segments
                faces.append((a,b,b+segments,a+segments))
    if close_bottom:faces.append(tuple(reversed(range(first,first+segments))))
    if close_top:faces.append(tuple(range(len(vertices)-segments,len(vertices))))

def sack(x,y,z,width,depth,h,lean,tilt):
    phase=rng.uniform(0,tau)
    freq=rng.randint(8,12)
    tint=rng.uniform(.86,1.08)
    # Gather the loose outer film into folds towards the cinch. Beneath that,
    # broader uneven lumps push out against the plastic.
    profile=[(0,.38),(.018,.68),(.065,.86),(.14,.95),(.24,1),(.36,.99),
             (.49,.94),(.61,.88),(.73,.75),(.82,.57),(.91,.33),(.98,.14),(1,.105)]
    rows=[]
    for (lo,r0),(hi,r1) in zip(profile,profile[1:]):
        for k in range(3):
            t=lo+(hi-lo)*k/3
            r=r0+(r1-r0)*k/3
            row=[]
            for i in range(segments):
                a=tau*i/segments
                b=a+phase
                u=freq*b+2*sin(3*b+4*t)+1.7*t+sin(11*t+3*b)*.4
                crease=(.5+.5*cos(u))**4
                bunch=.04+.23*t**3+.13*exp(-((t-.1)/.09)**2)
                bulge=.075*sin(3*b+4*t)+.042*cos(5*b-8*t)+.037*sin(9*b+9*t)
                wrinkle=sin(t*38+2*sin(4*b+9*t)+4*cos(2*b))
                rr=r*(1+bulge-bunch*crease+.026*wrinkle+.016*sin(17*b+20*t))
                dz=min(t,1-t,.18)*(.15*sin(4*b)+.10*sin(7*b-9*t)+.043*wrinkle)
                p=(x+lean*t**1.65+width*rr*cos(a),-y-tilt*t**1.65+depth*rr*sin(a),z+h*(t+dz))
                contact=.15+.85*min(1,t/.48)
                row.append((p,tint*contact*(.64+.42*t-.23*crease+.07*wrinkle)))
            rows.append(row)
    rings(rows)
    neck=Vector((x+lean,-y-tilt,z+h))
    # Twisted knot with a pinched middle and two crumpled loose ends.
    knot=[]
    for dz,r in [(-3,3),(-1,5.8),(1,6.3),(2.4,4.4),(3.5,5.2),(5,3)]:
        knot.append([(neck+Vector((r*cos(a),r*.86*sin(a),dz+1.2*sin(2*a+phase+dz*.35))),.84)
                     for a in (tau*i/segments for i in range(segments))])
    rings(knot)
    for s in (-1,1):
        tail=[]
        length=rng.uniform(7,14)
        for j in range(6):
            t=j/5
            row=[]
            for i in range(segments):
                a=tau*i/segments
                r=(2+5*t)*(1+.28*sin(6*a+phase+t*2)+.21*cos(3*a+phase))
                dx=s*(1+t*7)+r*.52*cos(a)
                dy=r*sin(a)
                dz=3+t*length+t*t*(2.1*sin(3*a)+1.7*cos(a)+s*3*cos(a))
                row.append((neck+Vector((dx*cos(phase)-dy*sin(phase),dx*sin(phase)+dy*cos(phase),dz)),.94))
            tail.append(row)
        rings(tail,False,False)

# Offset from (-287,1640,103). Nest the upper bags in the valleys of the first layer.
sack(-28,-79,0,44,41,72,-10,5)
sack(39,-81,0,38,40,61,9,-6)
sack(-45,-5,0,45,44,83,-14,-3)
sack(42,-5,0,41,45,74,13,4)
sack(-21,69,0,48,41,58,4,14)
sack(44,74,0,34,40,46,9,27)
sack(2,-44,42,43,43,74,-16,-10)
sack(1,31,36,44,43,67,18,15)

mesh=bpy.data.meshes.new(name)
mesh.from_pydata(vertices,[],faces)
mesh.update()
mesh.materials.append(m.material)
color=mesh.color_attributes.new(name='Film',type='BYTE_COLOR',domain='POINT')
for i,shade in enumerate(shades):
    shade*=.85+.30*max(0,mesh.vertices[i].normal.z)
    color.data[i].color_srgb=(.090*shade,.096*shade,.108*shade,1.)
uv=mesh.uv_layers.new(name='UVMap')
for poly in mesh.polygons:
    poly.use_smooth=True
    for i in poly.loop_indices:
        p=mesh.vertices[mesh.loops[i].vertex_index].co
        uv.data[i].uv=((p.x+p.y*.3)/100,p.z/100)
obj=bpy.data.objects.new(name,mesh)
bpy.context.collection.objects.link(obj)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.fbx(filepath=str(m.out/(name+'.fbx')),use_selection=True,
    object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
    colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
