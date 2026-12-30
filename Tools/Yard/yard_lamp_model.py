"""Blender background script. Origin at wall, +X points into the yard."""
import math,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

steel='20272A'
rim='494942'
brass='907048'
def turned(low,high,r0,r1,color,x=18,y=0,n=24):
    vs=[(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z)
        for z,r in [(low,r0),(high,r1)] for i in range(n)]
    fs=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    m.solid(vs,fs+[tuple(reversed(range(n))),tuple(range(n,n*2))],color)

m.box(.4,0,0,6,12,28,steel)
m.box(3.8,0,0,1.4,10,24,rim)
m.box(11,0,10,16,3.6,3,steel)
turned(7,13,3.5,3.5,steel)
turned(6,8,5,4,brass)
turned(1,6,12,5,steel)
turned(0,1,12,12,rim)
turned(-15,0,5.4,6.2,'FFBC69')
turned(-16,-14,6.1,6.3,steel)
turned(-16.2,-16,4.8,4.8,'FFE7A8')
turned(-8,-7.3,6.5,6.5,steel)
for i in range(6):
    a=math.tau*(i+.5)/6
    turned(-15,.2,.39,.39,steel,18+6.2*math.cos(a),6.2*math.sin(a),6)
m.asset('SM_YardSconce')
