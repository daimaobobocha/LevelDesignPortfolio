"""Blender --background --python side_lawn_model.py -- <stage>."""
import sys
from pathlib import Path
from random import Random
from math import sin,cos
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m

# World XY with Y reflected for FBX. Keep the east end flush with SM_Roadway.
rng=Random(377)
def turf(x0,x1,y0,y1):
    nx,ny=round((x1-x0)/72),round((y1-y0)/72)
    rows=[]
    for j in range(ny+1):
        row=[]
        for i in range(nx+1):
            x=x0+i*(x1-x0)/nx
            y=y0+j*(y1-y0)/ny
            if j==0 and x0==-200 and 0<i<nx:
                y+=rng.uniform(-5,6)
            height=1.2 if x==3420 else 3.6+rng.uniform(-.4,.5)
            if j==0:height=1.2
            row.append((x,-y,height))
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        for i in range(nx):
            x,y,z=a[i]
            n=round(3*sin(x*.009+y*.005)+2*cos(y*.018)+rng.uniform(-2,2))
            if x>3230:n=0
            m.solid([a[i],b[i],b[i+1],a[i+1]],[(0,1,2,3)],
                    '%02X%02X%02X'%(82+n,97+n,57+n))
    for edge in (rows[0],rows[-1],[r[0] for r in rows],[r[-1] for r in rows]):
        for a,b in zip(edge,edge[1:]):
            m.solid([a,b,(*b[:2],-10),(*a[:2],-10)],[(0,1,2,3)],'454E30')

turf(-1520,-200,1500,8000)
turf(-200,3420,1790,8000)
m.asset('SM_SideLawn')
