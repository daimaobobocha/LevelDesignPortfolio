"""Blender --background --python weed_model.py -- <stage>. Tufts in cm."""
import sys
from pathlib import Path
from math import sin, cos, tau
from random import Random
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

rng=Random(7272)
rand=rng.uniform

def tint(v,color):
    # Dark bases and sun-bleached tips, interpolated along each blade.
    t=min(1,max(0,v.z/162))
    return tuple(min(1,c*(.42+.66*t)) for c in color[:3])+(1.,)

def blade(x,y,z,angle,reach,h,width,color):
    dx,dy=cos(angle),sin(angle)
    twist=angle+rand(-1.25,1.25)
    a,b=cos(twist)*width/2,sin(twist)*width/2
    mx,my,mz=x+dx*reach*.32,y+dy*reach*.32,z+h*rand(.58,.83)
    m.solid([(x-b,y+a,z),(x+b,y-a,z),(mx-b*.61,my+a*.61,mz),
             (mx+b*.61,my-a*.61,mz),(x+dx*reach,y+dy*reach,z+h)],
            [(0,1,3,2),(2,3,4)],color)

def seedhead(x,y,angle,h):
    dx,dy=cos(angle),sin(angle)
    vx,vy=dx*rand(8,24),dy*rand(8,24)
    X,Y=x+vx,y+vy
    m.solid([(x-dy,y+dx,-4),(x+dy,y-dx,-4),(X+dy*.5,Y-dx*.5,h),(X-dy*.5,Y+dx*.5,h)],
            [(0,1,2,3)],'B6AD67')
    for i in range(2):
        blade(x+vx*.5,y+vy*.5,h*.5,angle+i*3,rand(15,34),rand(18,37),3.2,'ABAC60')
    # Loose asymmetric sprays around a slender stalk.
    for i in range(5):
        t=angle+i*2.4
        z=h+i*3-1
        u,v=cos(t),sin(t)
        l=rand(5,11)*(1-i*.14)
        m.solid([(X,Y,z),(X+u*l-v*1.4,Y+v*l+u*1.4,z+6),
                 (X+u*l+v*1.4,Y+v*l-u*1.4,z+6),(X+u*l*1.6,Y+v*l*1.6,z+12)],
                [(0,1,3,2)],rng.choice(['C1AC75','DBC68B','C9B579']))
        X+=dx*1.3; Y+=dy*1.3
        m.solid([(X-dx*1.3-dy*.65,Y-dy*1.3+dx*.65,z),
                 (X-dx*1.3+dy*.65,Y-dy*1.3-dx*.65,z),(X+dx,Y+dy,z+7)],
                [(0,1,2)],'C7B378')

for kind,palette in [
    ('Sedge',['62743C','899849','808C3E','B5AE62','78864C','9EA34F']),
    ('Rush',['757A3F','A59B51','D0B877','A7A459','8C904B','988847']),
    ('Reed',['586B3C','6A843B','8C9944','819652','A6A968','667936'])]:
    for n in range(4):
        angle=n*2.4
        x,y=cos(angle)*n*10,sin(angle)*n*10
        for j in range(10):
            spread=rand(.06,1.)
            h=rand(120,177)*(1-.52*spread**2)
            blade(x+rand(-10,10),y+rand(-10,10),-5,rand(0,tau),
                  9+47*spread,h,rand(3.5,7),rng.choice(palette))
        if n<{'Sedge':1,'Rush':3,'Reed':0}[kind]:
            seedhead(x,y,angle,rand(162,186))
    m.asset('SM_Weeds_'+kind,tint=tint)
