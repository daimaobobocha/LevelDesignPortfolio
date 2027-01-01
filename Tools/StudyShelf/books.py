"""Create the reading table prop with the same painted mesh format as the shelves."""
from pathlib import Path
import math, tempfile
from painted_mesh import box, verts, export

gold='C59644'
paper='D9BF91'

def book(x,y,z,angle,w,h,t,cover,tilt=0):
    start=len(verts)
    def slab(px,py,bottom,width,length,height,color):
        box(px,py,bottom+height/2,width,length,height,color)
    slab(0,0,0,w,h,.34,cover)
    slab(.05,0,.34,w-.65,h-.85,t-.68,paper)
    slab(0,0,t-.34,w,h,.34,cover)
    slab(-w/2+.28,0,0,.6,h,t,cover)
    for side in (-1,1):
        slab(0,side*(h/2-1.4),t,w-2.7,.11,.035,gold)
        slab(side*(w/2-1.4),0,t,.11,h-2.7,.035,gold)
        for distance in (2.4,3.1):
            slab(-w/2+.23,side*(h/2-distance),.04,.72,.25,t-.08,gold)
    for r in (2.9,2.4):
        for i in range(4):
            a=math.pi/4+i*math.pi/2
            n=len(verts)
            slab(0,r,t,.1+2*r,.13,.04,gold)
            for j in range(n,len(verts),3):
                vx,vy=verts[j:j+2]
                verts[j]=vx*math.cos(a)-vy*math.sin(a)
                verts[j+1]=vx*math.sin(a)+vy*math.cos(a)
    a=math.radians(angle)
    for j in range(start,len(verts),3):
        vx,vy=verts[j:j+2]
        vz=verts[j+2]
        if tilt:
            # Pivot around the lower page edge, keeping that edge on the desk.
            vy,vz=((vy+h/2)*math.cos(tilt)-vz*math.sin(tilt)-h/2,
                   (vy+h/2)*math.sin(tilt)+vz*math.cos(tilt))
        verts[j]=x-510+vx*math.cos(a)-vy*math.sin(a)
        verts[j+1]=1210-y+vx*math.sin(a)+vy*math.cos(a)
        verts[j+2]=vz+z
        assert abs(verts[j]+5)<52 and abs(verts[j+1]+4)<104.5

def lean(base, angle, distance, offset, width, length, thickness, color):
    # Rest the raised end on the nearest corner of a closed volume.
    x,y,bearing,w,h,height=base
    a=math.radians(angle)
    diff=math.radians(bearing-angle)
    edge=distance+length/2-(abs(math.sin(diff))*w+abs(math.cos(diff))*h)/2
    tilt=math.atan2(height+.04,edge)
    assert 0<edge<length*math.cos(tilt)
    book(x-distance*math.sin(a)+offset*math.cos(a),
         y-distance*math.cos(a)-offset*math.sin(a),
         0,angle,width,length,thickness,color,tilt)

# Leave the front edge clear for the magazine and keyboard.
book(525,1139,0,19,25,35,4.7,'244346')
book(528,1136,4.75,5,23,31,3.7,'7B3126')
book(523,1133,8.5,31,21,29,3,'344663')
book(518,1137,11.55,97,16,24,2.4,'8D552B')

near=(474,1250,-24,21,28,3.8)
book(*near[:2],0,*near[2:],'523124')
lean(near,186,23,2,19,29,2.6,'24404B')
far=(533,1292,37,22,33,4.2)
book(*far[:2],0,*far[2:],'412D23')
lean(far,88,24,-4,19,26,3.3,'643342')
book(478,1301,0,74,18,24,2.8,'394A35')
book(532,1295,4.25,-12,19,27,3.6,'475434')
stage=Path(tempfile.gettempdir())/'RE01_DeskBooks'
stage.mkdir(exist_ok=True)
export(stage/'SM_DeskBooks.fbx')
