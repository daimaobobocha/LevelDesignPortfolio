"""Blender 4 Python: model.py -- OUTPUT [preview]. Centimetres, facade on -Y."""
import bpy, sys, math, random
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.scale_length=.01
verts,faces,colors=[],[],[]
dark='252C31'
iron='384047'
gold='BC9254'
stone='B3A590'
wood=['946143','976847','A57550','84563B','855E43','AF805B','976548']
rust='85452C'
green='345552'
def solid(points,polys,c):
    n=len(verts)
    verts.extend(points)
    faces.extend(tuple(n+i for i in f) for f in polys)
    colors.extend([c]*len(polys))

def prism(points,y,depth,c):
    n=len(points)
    p=[(x,Y,z) for Y in (y-depth/2,y+depth/2) for x,z in points]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    for i in range(n):
        j=(i+1)%n
        f.append((i,i+n,j+n,j))
    solid(p,f,c)

def box(x,y,z,w,d,h,c):
    prism([(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)],y,d,c)

def rod(a,b,y,w,d,c):
    x,z=a
    X,Z=b
    t=w/2/math.hypot(X-x,Z-z)
    dx,dz=(Z-z)*t,(x-X)*t
    prism([(x+dx,z+dz),(X+dx,Z+dz),(X-dx,Z-dz),(x-dx,z-dz)],y,d,c)

def dot(x,y,z,r,c):
    prism([(x+r*math.cos(i*math.pi/4),z+r*math.sin(i*math.pi/4)) for i in range(8)],y,1.2,c)

def handle(x,z):
    box(x,-6,z,8,5,24,dark)
    for h in (-7,7):box(x,-10,z+h,2.6,7,3,gold)
    box(x,-14,z,2.8,3,17,gold)
    dot(x,-9,z-10,1.1,gold)

def timber(gate):
    edge=W/2-7
    half=edge-6
    for x in (-edge,edge):
        box(x,0,95,12,14,190,'69402D')
        box(x,0,190,14,16,4,dark)
        box(x,0,11,13,15,22,iron)
        prism([(x-7,192),(x+7,192),(x,197)],0,15,iron)
    count=round((W-26)/12.5) if gate else 18
    step=2*half/count
    for i in range(count):
        x=-half+step*(i+.5)
        z=178+(26*(1-(x/half)**2) if gate else rng.uniform(-4,3))
        l,r=x-step/2+.42,x+step/2-.42
        prism([(l,4),(r,4),(r,z-3),(r-2.5,z),(l+2.5,z),(l,z-3)],0,4,rng.choice(wood))
        for _ in range(5):
            X=rng.uniform(l+1.1,r-1.1)
            h=rng.uniform(12,z-52)
            prism([(X,h),(X+.38,h+5),(X+.14,h+rng.uniform(12,49))],-2.06,.15,rng.choice(['67472E','806043','B1845F']))
        for h in (34,147):dot(x,-2.6,h,.68,dark)
    for s in (-1,1):
        for h in (34,147):
            box(s*half/2,4.8,h,half-.3,5.6,11,'704C32')
            if gate:
                box(s*(half-26),-3.2,h,52,2,6,dark)
                for b in (5,23,46):dot(s*(half-b),-4.6,h,1.1,gold)
                box(s*half,-5,h,4,4,12,iron)
        if gate:
            rod((s*(half-3),39),(s*6,142),-4,9,3,'71472D')
            box(s*3,-3,104,4,3,200,'553A2A')
            handle(s*10,102)

def wrought(gate):
    edge=W/2-17
    half=edge-14
    for x in (-edge,edge):
        box(x,0,93,27,27,186,'88766A')
        for j in range(20):
            z=16+j*8.5
            for k in ([-7,7] if j%2 else [0]):
                box(x+k,0,z,13.4 if j%2 else 27.5,28,7.85,rng.choice(['994F39','874A37','AA6346','9D583E','83402C']))
        for z,w,h in [(6,32,12),(184,30,6),(189,34,5),(193,28,4)]:box(x,0,z,w,w,h,stone)
        if gate:
            box(x,0,200,17,17,10,dark)
            box(x,0,214,14,14,19,'ECD6A3')
            for dx in (-7,7):
                for dy in (-7,7):box(x+dx,dy,214,1.4,1.4,20,dark)
            box(x,0,225,21,21,4,dark)
            prism([(x-10,227),(x+10,227),(x,236)],0,17,iron)
    def top(x):return 161+(42*math.cos(x/half*math.pi/2) if gate else 0)
    n=26 if gate else 14
    for s in [-1,1]:
        for z in (17,34):box(s*half/2,0,z,half,6,4,dark)
        for k in range(n//2):
            a=half*k*2/n
            b=half*(k+1)*2/n
            x=s*(a+b)/2
            h=top(x)
            box(x,0,(h+14)/2,2.65,3,h-14,iron)
            for dz in (1,24):
                rod((s*a,top(a)-dz),(s*b,top(b)-dz),0,4.4,5,dark)
            box(x,0,h+3,5,5,4,gold)
            prism([(x,h+3),(x+4.8,h+9),(x,h+21),(x-4.8,h+9)],0,3.5,dark)
            if gate and k>0:
                X=s*a
                Z=top(a)-12.5
                for j in range(12):
                    def point(t):return X+5*math.cos(t*math.pi/6),Z+6*math.sin(t*math.pi/6)
                    rod(point(j),point(j+1),0,1.55,2,gold)
        if gate:
            box(3*s,0,108,5,8,199,dark)
            handle(5*s,95)
            for z in (32,139):box(s*(half-2),-3,z,8,6,9,gold)

def steel(gate,crawl=False):
    edge=W/2-7
    half=edge-6
    for x in (-edge,edge):
        box(x,0,102,12,13,204,dark)
        box(x,0,205,14,15,3,iron)
        box(x,0,17,13,14,34,'53585B')
        for z in (28,184):dot(x,-7,z,1.6,stone)
    for s in [-1,1]:
        width=half-1 if gate else half
        cx=s*half/2
        if crawl:
            # Shorn corrugated steel. Torn edges sit just outside the clear UCX opening.
            cuts=[(0,115),(9,116),(12,112),(19,118),(28,114),(36,117),
                  (44,112),(51,111),(53,96),(52,79),(56,71),(52,59),
                  (54,41),(51,24),(55,5),(half,5),(half,167),(0,167)]
            pts=[(s*x,z+(3 if s<0 and 0<x<45 else 0)) for x,z in cuts]
            if s<0:pts.reverse()
            prism(pts,0,3,green)
            for face in (-1,1):
                for a,b in zip(pts,pts[1:]):
                    if max(abs(a[0]),abs(b[0]))<=56:
                        rod(a,b,face*1.6,1.8,.55,'985B36')
            box(s*(half+54)/2,0,7,half-54,10,8,dark)
            box(s*54,0,7,1.2,10.2,8.3,rust)
        else:box(cx,0,86,width,3,162,green)
        n=18 if gate else 11
        for i in range(n):
            x=s*(i+.5)*half/n
            low=(111+(i*7+int(s))%8) if crawl and i<6 else 7
            box(x,0,(165+low)/2,4.6,7,165-low,rng.choice(['426762','3B605D','40645D','345B59']))
            if low>7:box(x,0,low,4.65,7.1,1.6,rust)
            for z in (15,157):
                if z>=low:dot(x,-3.8,z,.8,'90A39B')
            if rng.random()<.55:
                length=rng.uniform(4,27)
                prism([(x-1,161),(x,161-length),(x+.6,161)],-3.63,.2,rust)
            box(x,0,182,2,3,29,iron)
        for z in ((165,198) if crawl else (7,165,198)):box(cx,0,z,width,10,8,dark)
        if gate:
            for x in (s*4,s*(half-4)):box(x,0,101,7,11,194,iron)
            rod((s*8,158),(s*(half-8),13),-5,7,3,'243E3C')
            for x,z in [(s*12,155),(s*(half-12),16)]:dot(x,-7,z,1.3,stone)
            for z in (21,145):box(s*half,-6,z,7,5,14,'676863')
            handle(7*s,93)
            for k in range(3):box(s*(half-15),-5,115+k*7,12,3,3,'E6AC49')

def asset(name, gravel_start=None, tint=None, warning_start=None):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    if gravel_start is not None:
        from gravel import TILE
        x,y={'SM_FrontyardGround':(2300,1390),'SM_BackyardGround':(-1320,1200),
             'SM_RoadApproach':(0,0)}[name]
        mesh.materials.append(material)
        mesh.materials.append(bpy.data.materials.new('Gravel'))
    if warning_start is not None:
        mesh.materials.append(material)
        mesh.materials.append(bpy.data.materials.new('Warning'))
    paint=mesh.color_attributes.new(name='Paint',type='BYTE_COLOR',domain='CORNER')
    uv=mesh.uv_layers.new(name='Planar')
    for f,c in zip(mesh.polygons,colors):
        color=tuple(int(c[i:i+2],16)/255 for i in (0,2,4))+(1.,)
        drop=max(range(3),key=lambda i:abs(f.normal[i]))
        gravel_face=gravel_start is not None and f.index>=gravel_start
        if gravel_face or (warning_start is not None and f.index>=warning_start):f.material_index=1
        for i in f.loop_indices:
            v=mesh.vertices[mesh.loops[i].vertex_index].co
            paint.data[i].color_srgb=tint(v,color) if tint else color
            if gravel_face:
                uv.data[i].uv=((v.x+x)/TILE,(v.y+y)/TILE)
            else:uv.data[i].uv=(v[(drop+1)%3]/100,v[(drop+2)%3]/100)
    verts.clear();faces.clear();colors.clear()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,
        object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
        colors_type='SRGB',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
    if not mesh.materials:mesh.materials.append(material)
    return obj

material=bpy.data.materials.new('Paint')
material.use_nodes=True
nodes=material.node_tree.nodes
color=nodes.new('ShaderNodeVertexColor')
color.layer_name='Paint'
material.node_tree.links.new(color.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
if __name__=='__main__':
    sets=[]
    for style,build in [('Cedar',timber),('Iron',wrought),('Steel',steel)]:
        pair=[]
        for gate in (False,True):
            rng=random.Random(427+gate)
            W=400 if gate else 240
            build(gate)
            obj=asset('SM_'+('Gate' if gate else 'Fence')+'_'+style)
            obj.location.x=157 if gate else -237
            pair.append(obj)
        sets.append((style,pair))

    if 'preview' in sys.argv:
        scene.render.engine='CYCLES'
        scene.cycles.samples=10
        scene.cycles.use_denoising=True
        scene.cycles.max_bounces=3
        scene.render.resolution_x=1600
        scene.render.resolution_y=640
        scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new('Sky')
        scene.world.color=(.68,.73,.8)
        bpy.ops.mesh.primitive_plane_add(size=40000,location=(0,0,-.35))
        floor=bpy.data.materials.new('Stone')
        floor.diffuse_color=(.57,.55,.5,1)
        bpy.context.object.data.materials.append(floor)
        bpy.ops.object.light_add(type='SUN',location=(-300,-480,680))
        sun=bpy.context.object
        sun.data.energy=3.4
        sun.data.color=(1,.9,.77)
        sun.data.angle=.12
        sun.rotation_euler=(-sun.location).to_track_quat('-Z','Y').to_euler()
        bpy.ops.object.camera_add(location=(118,-1500,338))
        cam=bpy.context.object
        cam.rotation_euler=(Vector((0,0,109))-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.type='ORTHO'
        cam.data.ortho_scale=797
        cam.data.clip_end=20000
        scene.camera=cam
        scene.view_settings.view_transform='AgX'
        scene.view_settings.look='AgX - Medium High Contrast'
        for name,pair in sets:
            for style,objs in sets:
                for ob in objs:ob.hide_render=style!=name
            scene.render.filepath=str(out/(name+'.png'))
            bpy.ops.render.render(write_still=True)


