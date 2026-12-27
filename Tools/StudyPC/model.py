"""Blender background script. Pass an external staging directory after --.
Dimensions in cm. The screen faces -Y, the desk is at Z=0.
"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector, Matrix

out = Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.scale_length = .01
parts = []
ivory='B7B39F'
light='D1CDBA'
trim='858475'
rubber='343734'
dark='171C1C'
slot='090E11'
led='121518'  # unpowered status lenses
accent='BE5A36'

def add(obj, color, fillet=0, segments=2):
    if fillet:
        m=obj.modifiers.new('Edge bevel','BEVEL')
        m.width=fillet
        m.segments=segments
        m.harden_normals=True
    parts.append((obj,color))

def box(p,d,c,r=0,n=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    o=bpy.context.object
    for v in o.data.vertices:
        v.co=Vector(tuple(a*b for a,b in zip(v.co,d)))
    add(o,c,r,n)
    return o

def disk(p,r,h,c,axis='y',n=24):
    rot={'x':(0,math.pi/2,0),'y':(math.pi/2,0,0),'z':(0,0,0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=h,location=p,rotation=rot)
    add(bpy.context.object,c,min(.08,h*.15,r*.18))

def wire(points,r=.23,c=rubber):
    curve=bpy.data.curves.new('Cord','CURVE')
    curve.dimensions='3D'
    curve.resolution_u=7
    curve.bevel_depth=r
    curve.bevel_resolution=1
    s=curve.splines.new('BEZIER')
    s.bezier_points.add(len(points)-1)
    for i,(b,p) in enumerate(zip(s.bezier_points,points)):
        b.co=p
        b.handle_left_type=b.handle_right_type='AUTO'
        if p[2]<=1:
            # Flatten the cable tangent at contact with the desk.
            delta=Vector(points[i+1])-Vector(points[i-1])
            delta.z=0
            delta.normalize()
            b.handle_left_type=b.handle_right_type='FREE'
            b.handle_left=b.co-delta*(b.co-Vector(points[i-1])).length*.28
            b.handle_right=b.co+delta*(b.co-Vector(points[i+1])).length*.28
    obj=bpy.data.objects.new('Cable',curve)
    bpy.context.collection.objects.link(obj)
    add(obj,c)

def legend(p,text,size,c,front=False):
    f=bpy.data.curves.new('Print','FONT')
    f.body=text
    f.align_x='CENTER'
    f.align_y='CENTER'
    f.size=size
    f.resolution_u=2
    obj=bpy.data.objects.new('Label',f)
    bpy.context.collection.objects.link(obj)
    obj.location=p
    if front:obj.rotation_euler.x=math.pi/2
    add(obj,c)

def export(name):
    # Merge the bevels, switches, cables and lettering into one mesh per device.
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

# CRT pedestal, shell with tapered rear and recessed dark glass.
disk((0,3,.8),13.5,1.6,trim,'z',48)
disk((0,3,1.85),13,1.1,ivory,'z',48)
box((0,3,3.5),(23,19,3.6),rubber,.8,3)
box((0,-6,22.8),(44.5,20,36.8),ivory,1.4,5)
back=box((0,12,22.6),(43,23,35),ivory,1.25,4)
for v in back.data.vertices:
    if v.co.y>0:v.co.x*=.63;v.co.z*=.64
box((0,-15.7,22.8),(44.2,1.3,36.5),rubber,.45)
box((0,-17.2,22.8),(44.8,2.55,37.1),light,1.12,5)
box((0,-18.47,24.5),(39.7,.55,29.9),trim,.26)
box((0,-18.78,24.5),(38.5,.43,28.85),dark,.2)
box((0,-19.04,24.5),(37.2,.29,27.55),'000000',.14)
# Subtle curved screen shading, no lit UI.
nx,nz=20,14
vs=[];fs=[]
for iz in range(nz+1):
    for ix in range(nx+1):
        x,z=2*ix/nx-1,2*iz/nz-1
        vs.append((x*(18.45-.45*z**6),-19.24-1.5*(1-x*x)*(1-z*z),24.5+z*(13.65-.45*x**6)))
        k=len(vs)-1
        if ix and iz:fs.append((k-nx-2,k-nx-1,k,k-1))
glass=bpy.data.meshes.new('Glass')
glass.from_pydata(vs,[],fs)
g=bpy.data.objects.new('Glass',glass)
bpy.context.collection.objects.link(g)
add(g,'000000')
for x in (-1,1):
    for j in range(13):box((x*22.26,-12+j*1.05,32.8),(.08,.46,8),rubber,.035,1)
for i in range(21):box(((i-10)*1.58,-4,41.22),(.7,9,.06),rubber)
for i in range(5):
    disk((5+i*1.48,-18.55,7.52),.5,.26,trim)
    disk((5+i*1.48,-18.71,7.52),.37,.16,ivory)
disk((17.65,-18.55,7.5),1.38,.32,rubber)
disk((17.65,-18.8,7.5),1.07,.36,trim)
box((14.35,-18.56,7.5),(1,.22,.38),led,.08)
legend((-14,-18.55,7.6),'V E C T O R',1.2,rubber,True)
box((0,23.65,20),(12,.7,5),rubber,.28)
wire([(0,24,19),(0,28,18),(2,31,5),(4,32,1),(20,35,.45),(36,35,2),(44,30,7),(43,26,13)],.35)
export('SM_StudyMonitor')

# Tower. Layered front fascia, optical and floppy drives, fan grille and I/O.
for x in (-8,8):
    for y in (-17,17):disk((x,y,.66),1.35,1.32,rubber,'z')
box((0,1,23.28),(21,42,44),ivory,.72,3)
box((0,-20.1,23.28),(20.7,.64,43.6),rubber,.25)
box((0,-21.25,23.28),(21.4,2.18,44.25),light,.68,3)
box((0,-22.36,37.6),(17.2,.26,11.9),rubber,.11)
for z in (33.85,37.6,41.35):box((0,-22.55,z),(16.8,.39,3.57),ivory,.14)
box((0,-22.77,41.76),(15.18,.2,1.96),rubber,.08)
box((0,-22.9,41.76),(14.87,.16,1.66),light,.05)
box((6.2,-22.84,40.24),(1.9,.27,.51),trim,.08)
box((-6.7,-22.8,40.24),(1.13,.16,.26),led)
box((0,-22.52,28.65),(12.7,.45,3.9),trim,.18)
box((0,-22.81,29.06),(10.5,.26,.68),slot,.12)
box((4.25,-22.96,27.52),(1.55,.48,.7),ivory,.12)
box((0,-22.43,22.3),(20.3,.34,6.1),trim,.15)
disk((6.45,-22.7,22.35),2.02,.4,dark)
disk((6.45,-23,22.35),1.68,.34,light)
disk((2.8,-22.73,22.25),.52,.4,rubber)
for z in (22.95,21.65):box((.1,-22.75,z),(1.62,.34,.47),led,.09)
box((-5.5,-22.77,22.34),(6,.41,2.9),rubber,.12)
legend((-5.5,-23.01,22.35),'VECTOR',1.05,light,True)
for j in range(12):
    for side in (-1,1):
        box((4.7*side,-22.38,4.7+j*1.04),(8.27,.22,.48),dark,.09,1)
for side in (-1,1):
    for j in range(14):
        box((side*10.52,-8+j*1.28,9.5),(.11,.62,8),rubber)
    for y in (-18,20):
        for z in (3,43):disk((side*10.51,y,z),.33,.1,trim,'x',12)
box((0,22.1,23),(18.8,.35,40),trim,.15)
for z in range(5,17,2):box((0,22.36,z),(14,.28,1.2),rubber,.1)
disk((0,22.46,36),6,.6,dark)
for i in range(-4,5):box((0,22.83,36+i),(2*math.sqrt(30-i*i),.22,.4),trim)
export('SM_StudyTower')

# Full keyboard with distinct F row, modifiers, arrow cluster and number pad.
box((0,0,.76),(47.5,17,1.52),ivory,.6,3)
box((0,.25,1.5),(46.2,14.7,.35),rubber,.16)
def key(x,y,w=1,label='',alt=False,color=None,h=1):
    body=box((x,y,2.01),(1.86*w-.17,1.86*h-.17,1.05),color or (trim if alt else light),.115,1)
    for v in body.data.vertices:
        if v.co.z>0:
            v.co.x-=math.copysign(.12,v.co.x)
            v.co.y-=math.copysign(.12,v.co.y)
    if label:legend((x,y,2.57),label,.66 if len(label)<3 else .45,dark)
rows=[
    [(1,c) for c in '`1234567890-=']+[(2,'BACK')],
    [(1.5,'TAB')]+[(1,c) for c in 'QWERTYUIOP[]']+[(1.5,'/')],
    [(1.75,'CAPS')]+[(1,c) for c in "ASDFGHJKL;'"]+[(2.25,'ENTER')],
    [(2.25,'SHIFT')]+[(1,c) for c in 'ZXCVBNM,./']+[(2.75,'SHIFT')],
    [(1.5,'CTRL'),(1.25,''),(1.25,'ALT'),(7,''),(1.25,'ALT'),(1.25,''),(1.5,'CTRL')]]
for j,row in enumerate(rows):
    x=-22.68
    for width,label in row:
        key(x+.93*width,2.64-j*1.86,width,label,width>1 and width<6)
        x+=width*1.86
key(-21.75,5.83,1,'ESC',color=accent)
for i in range(12):key(-18.42+i*1.86+(i//4)*1.23,5.83,1,'F'+str(i+1),i//4!=1)
for j in (0,1,3,4):
    for i in range(3):
        if j!=3 or i==1:key(6.73+i*1.86,2.64-j*1.86,1,'',True)
for j,seq in enumerate(('N/*-','789','456','123','0 .')):
    for i,c in enumerate(seq):
        if c!=' ':key(15.7+i*1.86+(.93 if c=='0' else 0),2.64-j*1.86,2 if c=='0' else 1,c,j==0)
key(21.28,2.64-1.5*1.86,1,'+',True,h=2)
key(21.28,2.64-3.5*1.86,1,'ENTER',True,h=2)
for i in range(3):box((16.3+2.3*i,5.8,1.7),(1,.42,.14),led)
wire([(8,8,1),(8,11,.24),(12,13,.25),(23,18,.25),(28,34,.23),(27,54,.26),(32,64,.26),(46,62,4),(47,58,12)],.18)
export('SM_StudyKeyboard')
