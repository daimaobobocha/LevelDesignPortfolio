"""Run with the same Blender Python as model.py. Local origin at the SW lawn corner."""
import sys, random, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m
rng=m.rng=random.Random(412)
m.W=208
m.timber(True)
m.asset('SM_Gate_CedarGarden')

# UE imports Blender Y in reverse. Yard maps to X[-1320,-200], Y[-1200,1500].
def tile(x,y,z,w,d,h,col):
    m.box(x+1320,-1200-y,z,w,d,h,col)

def grass(x,y):
    return (abs(y-1120)<106 and x<-352 or abs(x+430)<80 and 156<y<1220
            or x>-516 and 151<y<349)
# A single low-poly ground overlay, no collision over the existing playable floor.
nx,ny=44,108
grid=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=i*1120/nx+(rng.uniform(-8,8) if 0<i<nx else 0)
        y=j*2700/ny+(rng.uniform(-8,8) if 0<j<ny else 0)
        grid.append((x,-y,rng.uniform(.55,1.05)))
for j in range(ny):
    for i in range(nx):
        k=j*(nx+1)+i
        t=math.sin(i*.25+j*.14)*5+math.sin(i*.13-j*.38)*4+rng.uniform(-3,3)
        color='%02x%02x%02x'%(int(87+t),int(101+t),int(57+t))
        m.solid([grid[k+b] for b in (0,nx+1,nx+2,1)],[(0,1,2,3)],color)
for _ in range(2700):
    x=rng.uniform(-1310,-210);y=rng.uniform(-1188,1488)
    if grass(x,y):continue
    border=min(x+1320,-200-x,y+1200,1500-y)<58
    if not border and rng.random()<.77:continue
    for n in range(6):
        a=rng.uniform(0,6.283)
        X=x+1320+rng.uniform(-6,6);Y=-1200-y+rng.uniform(-6,6)
        u,v=math.cos(a),math.sin(a)
        h=rng.uniform(6,24) if border else rng.uniform(3,9)
        m.solid([(X-v,Y+u,.8),(X+v,Y-u,.8),(X+u*h*.42,Y+v*h*.42,h)],[(0,1,2)],rng.choice(['86905B','606F3D','959255','54633A']))
slabs=['A5A195','9C9A90','AAA79E','989A92']
def pave(x,y,w,d):
    tile(x,y,1.6,w-2.5,d-2.5,3.4,rng.choice(slabs))
for i in range(12):pave(-1286+68*i,1120,68,144)
for i in range(14):pave(-430,1192-36.25*(2*i+1),144,72.5)
pave(-320,250,76,144)
m.asset('SM_BackyardGround')
