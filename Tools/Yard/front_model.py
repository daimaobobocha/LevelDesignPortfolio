"""Run with Blender Python as for model.py. Local origin at (2300,-1390,100)."""
from pathlib import Path
import random,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m
import gravel
rng=random.Random(106)
m.box(0,0,8,32,180,16,'797E80')
m.box(0,0,15,32,180,3.333333,'B7B6AB')
m.asset('SM_FrontStep')

def point(x,y,z):
    return x-2300,-1390-y,z

# Keep the same grass layout after removing the driveway and walkway slabs.
for _ in range(44):rng.randrange(4)
for _ in range(10):rng.randrange(3)
# Lawn and grass clumps stay clear of the walking surfaces.
nx,ny=80,226
grid=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=i*1120/nx+(rng.uniform(-3,3) if 0<i<nx else 0)
        y=j*3180/ny+(rng.uniform(-3,3) if 0<j<ny else 0)
        grid.append((x,-y,rng.uniform(.6,1.1)+gravel.front_rise(x+2300,y-1390)))
for j in range(ny):
    for i in range(nx):
        k=j*(nx+1)+i
        t=round(math.sin(i*.25+j*.14)*6+math.sin(i*.13-j*.38)*4+rng.uniform(-3,3))
        z=sum(grid[k+b][2] for b in (0,nx+1,nx+2,1))/4
        t-=round(16*gravel.ramp((4.0-z)/2.5))
        m.solid([grid[k+b] for b in (0,nx+1,nx+2,1)],[(0,1,2,3)],'%02x%02x%02x'%(82+t,99+t,58+t))
for _ in range(3400):
    x=rng.uniform(2312,3408);y=rng.uniform(-1378,1778)
    if gravel.front_distance(x,y)<12:continue
    border=min(x-2300,3420-x,y+1390,1790-y)<60
    if not border and rng.random()<.78:continue
    for n in range(6):
        a=rng.uniform(0,6.283)
        X=x+rng.uniform(-6,6);Y=y+rng.uniform(-6,6)
        u,v=math.cos(a),math.sin(a)
        h=(rng.uniform(6,24) if border else rng.uniform(3,9))+gravel.front_rise(x,y)
        tip=point(min(3420,max(2300,X+u*h*.42)),min(1790,max(-1390,Y+v*h*.42)),h)
        m.solid([point(X-v,Y+u,.8),point(X+v,Y-u,.8),tip],[(0,1,2)],rng.choice(['86905B','606F3D','959255','54633A']))
m.asset('SM_FrontyardGround',gravel.surface(1984,3420,2300,-1390))

