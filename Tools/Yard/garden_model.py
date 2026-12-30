"""Run with the same Blender Python as model.py. Local origin at the SW lawn corner."""
import sys, random, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m
import gravel
rng=m.rng=random.Random(412)
m.W=208
m.timber(True)
m.asset('SM_Gate_CedarGarden')

# UE imports Blender Y in reverse. Yard maps to X[-1320,-200], Y[-1200,1500].
# A single low-poly ground overlay, no collision over the existing playable floor.
nx,ny=80,192
grid=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=i*1120/nx+(rng.uniform(-3,3) if 0<i<nx else 0)
        y=j*2700/ny+(rng.uniform(-3,3) if 0<j<ny else 0)
        rise=gravel.lawn_rise(gravel.rear_distance(x-1320,y-1200))
        grid.append((x,-y,rng.uniform(.55,1.05)+rise))
for j in range(ny):
    for i in range(nx):
        k=j*(nx+1)+i
        t=math.sin(i*.25+j*.14)*5+math.sin(i*.13-j*.38)*4+rng.uniform(-3,3)
        # The exposed turf below the grass line is darker than the lawn.
        z=sum(grid[k+b][2] for b in (0,nx+1,nx+2,1))/4
        t-=16*gravel.ramp((4.0-z)/2.5)
        color='%02x%02x%02x'%(int(87+t),int(101+t),int(57+t))
        m.solid([grid[k+b] for b in (0,nx+1,nx+2,1)],[(0,1,2,3)],color)
for _ in range(2700):
    x=rng.uniform(-1310,-210);y=rng.uniform(-1188,1488)
    if gravel.rear_distance(x,y)<12:continue
    border=min(x+1320,-200-x,y+1200,1500-y)<58
    if not border and rng.random()<.77:continue
    for n in range(6):
        a=rng.uniform(0,6.283)
        X=x+1320+rng.uniform(-6,6);Y=-1200-y+rng.uniform(-6,6)
        u,v=math.cos(a),math.sin(a)
        h=(rng.uniform(6,24) if border else rng.uniform(3,9))+3.5
        # Keep blade tips inside the footprint used for placement on reimport.
        tip=(min(1120,max(0,X+u*h*.42)),min(0,max(-2700,Y+v*h*.42)),h)
        m.solid([(X-v,Y+u,.8),(X+v,Y-u,.8),tip],[(0,1,2)],rng.choice(['86905B','606F3D','959255','54633A']))
m.asset('SM_BackyardGround',gravel.backyard())
