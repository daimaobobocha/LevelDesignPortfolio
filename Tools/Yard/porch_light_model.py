"""Blender --background --python porch_light_model.py -- <FBX directory>."""
import sys
from math import cos,sin,tau
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

# Surface-mounted weatherproof light. Origin at the underside of the slab.
# M_RoadPaint treats only the full-red glass vertices as luminous.
def ring(z1,r1,z2,r2,color,x=0,y=0,n=40):
    points=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z)
            for z,r in ((z1,r1),(z2,r2)) for i in range(n)]
    faces=[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    m.solid(points,faces,color)

steel='282E31'
edge='555754'
ring(1,12,-2,12,steel)
ring(-2,12,-3,14,edge)
ring(-3,14,-6.5,14,steel)
ring(-6.5,14,-7,13.5,edge)
ring(-7,13.5,-7,10.8,steel)
ring(-7,10.8,-7.2,10.1,'A08860')
ring(-7.2,10.1,-8,10.1,'FFDA9D')
ring(-8,10.1,-9,9.1,'FFE4B5')
ring(-9,9.1,-9.6,6,'FFE8BD')
m.solid([(6*cos(i*tau/40),6*sin(i*tau/40),-9.6) for i in range(40)],
        [tuple(reversed(range(40)))],'FFE8BD')
for i in range(4):
    x,y=12.2*cos(i*tau/4),12.2*sin(i*tau/4)
    ring(-7,.46,-7.28,.36,edge,x,y,8)
m.asset('SM_PorchDownlight')
