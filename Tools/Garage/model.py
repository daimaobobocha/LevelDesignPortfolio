"""Run with Blender 4.x Python, passing -- and an external FBX staging folder. Units cm, nose +X."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.scale_length=.01
parts=[]
paint='366681'
edge='54839A'
trim='19242C'
black='0D141C'
glass='192F40'
steel='B4C2C5'
tire='24272C'
cream='F6EBD1'
amber='F59536'
red='B72520'

def add(o,c,r=0):
    if r:
        m=o.modifiers.new('Round','BEVEL')
        m.width=r
        m.segments=2
    parts.append((o,c))
    return o

def box(p,d,c,r=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    o=bpy.context.object
    for v in o.data.vertices:v.co=Vector(tuple(a*b for a,b in zip(v.co,d)))
    return add(o,c,r)

def disc(p,r,w,c,n=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=w,location=p,rotation=(math.pi/2,0,0))
    return add(bpy.context.object,c,min(.9,w*.18))

def panel(points,c):
    m=bpy.data.meshes.new('Panel')
    m.from_pydata(points,[],[tuple(range(len(points)))])
    o=bpy.data.objects.new('Piece',m)
    bpy.context.collection.objects.link(o)
    add(o,c)

def bar(a,b,w,c):
    a,b=Vector(a),Vector(b)
    o=box((a+b)/2,(w,w,(b-a).length),c,w*.18)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()

# Belt rail, gently crowned bonnet and raked cabin.
def section(a,b,c):
    x,y,z=a
    X,Y,Z=b
    panel([(x,-y,z),(x,y,z),(X,Y,Z),(X,-Y,Z)],c)

profile=[(-190,80,20),(-190,80,81),(-181,79,94),(-154,67,139),(-146,66,143),
         (41,66,143),(49,67,140),(101,79,93),(180,79,85),(190,80,77),(190,80,20)]
for i,(a,b) in enumerate(zip(profile,profile[1:])):
    section(a,b,paint if i not in (2,6) else trim)
section((52,63,138.3),(99,75,96),glass)
section((-179.7,74,98),(-156.6,62,136.5),glass)
box((-53,0,142.6),(194,132,2.4),paint,1)
box((0,0,41),(370,134,45),black,3)
box((0,0,75),(373,156,20),paint,3)
for s in [-1,1]:
    # Lower body silhouette includes true semicircular wheel cutouts.
    sill=[(-190,20),(-158,20)]
    for x in [-120,120]:
        sill.extend((x+36*math.cos(i*math.pi/12),30+36*math.sin(i*math.pi/12)) for i in range(12,-1,-1))
        sill.extend([(x+36,20),(84 if x<0 else 190,20)])
    for (x,z),(X,Z) in zip(sill,sill[1:]):
        if X>x:
            panel([(x,s*82,z),(X,s*82,Z),(X,s*82,77),(x,s*82,77)],paint)
            panel([(x,s*82,z),(X,s*82,Z),(X,s*60,Z),(x,s*60,z)],trim)
    panel([(-190,s*82,77),(190,s*82,77),(180,s*79,85),(101,s*79,93),(-181,s*79,94)],paint)
    panel([(-181,s*79,94),(-154,s*67,139),(-146,s*66,143),(41,s*66,143),(49,s*67,140),(101,s*79,93)],paint)
    def side(coords,color,offset):
        panel([(x,s*(79.5-(z-94)*.264+offset),z) for x,z in coords],color)
    side([(-177,94),(-151,139),(45,139),(96,94)],trim,0)
    side([(-169,98),(-148,135),(-57,135),(-57,98)],glass,.4)
    side([(-47,98),(-47,135),(42,135),(87,98)],glass,.4)
    side([(-131,99),(-110,135),(-101,135),(-122,99)],'233B4B',.7)
    side([(-118,99),(-97,135),(-94,135),(-115,99)],'233B4B',.7)
    bar((-181,80*s,93),(100,80*s,92),1.6,steel)
    box((0,82*s,44),(167,3,6),trim,.7)
    box((0,82*s,21),(165,4,5),trim,.9)
    box((-31,82*s,82),(17,3,4),trim,.8)
    box((-31,83.5*s,83),(13,1,1),steel)
    for x in [-52,77]:
        bar((x,s*80,92),(x,s*82.3,76),.95,trim)
        bar((x,s*82.3,76),(x,s*82.3,24),.95,trim)
    bar((74,79*s,95),(71,90*s,99),4,trim)
    box((72,92*s,101),(9,16,9),trim,2)
    box((67.4,92*s,101),(1,13,6),steel,.4)
    for x in [-120,120]:
        for i in range(12):
            def arch(t):return (x+36*math.cos(t*math.pi/12),82*s,30+36*math.sin(t*math.pi/12))
            bar(arch(i),arch(i+1),3,trim)
        disc((x,74*s,30),30,21,tire)
        disc((x,84*s,30),23,2,black)
        disc((x,85*s,30),18.8,2,steel)
        disc((x,86*s,30),15,1.4,trim)
        for i in range(8):
            t=i*math.pi/4
            o=box((x+10*math.cos(t),87*s,30+10*math.sin(t)),(11,2,4),steel,.45)
            o.rotation_euler.y=-t
        disc((x,87*s,30),7,3,steel,12)
        disc((x,89*s,30),4,1,trim,12)
    box((190*s,0,36),(13,166,17),trim,3)
    box((196*s,0,39),(2,158,2),steel,.6)
    box((190*s,0,61),(3,159,26),black,1)
    box((192,52*s,61),(4,32,19),cream,1.8)
    box((192,73*s,61),(4,9,19),amber,1)
    box((-192,55*s,62),(4,39,18),red,1)
    box((-192,74*s,62),(4,9,18),amber,.6)
    box((-194,41*s,62),(1,9,8),cream)
    box((197*s,0,33),(2,43,13),cream,.6)
    for i in range(-3,4):
        box((198.3*s,5*i,33),(1,2.7,7 if i!=0 else 2),trim)
for i in range(5):box((192.3,0,52+4.2*i),(1.5,69,1.3), '545F65')
box((194,0,61),(2,10,9),steel,1)
box((195,0,61),(2,6,5),paint)
for y in [-38,22]:bar((99,y-20,96),(97,y+27,99),1.7,black)
box((-155,0,140),(12,136,3),paint,1)


def export(name):
    # Bake all pieces and vertex colours into a single static mesh.
    graph=bpy.context.evaluated_depsgraph_get()
    verts,faces,colors=[],[],[]
    for obj,c in parts:
        ev=obj.evaluated_get(graph)
        mesh=ev.to_mesh()
        mat=obj.matrix_world
        off=len(verts)
        verts.extend(mat@v.co for v in mesh.vertices)
        faces.extend(tuple(off+i for i in f.vertices) for f in mesh.polygons)
        rgb=tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
        colors.extend([rgb+(1.,)]*len(mesh.vertices))
        ev.to_mesh_clear()
    for obj,_ in parts:bpy.data.objects.remove(obj,do_unlink=True)
    parts.clear()
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    color=mesh.color_attributes.new(name='Paint',type='BYTE_COLOR',domain='CORNER')
    for l in mesh.loops:color.data[l.index].color_srgb=colors[l.vertex_index]
    uv=mesh.uv_layers.new(name='Planar')
    for f in mesh.polygons:
        drop=max(range(3),key=lambda i:abs(f.normal[i]))
        for i in f.loop_indices:
            v=mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv=(v[(drop+1)%3]/100,v[(drop+2)%3]/100)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    print(name,len(verts),len(faces),obj.dimensions[:])
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,
        object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
        colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)

export('SM_GarageHatch')
