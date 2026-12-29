"""Run with Blender Python as for model.py. Local origin at (2300,-1390,100)."""
from pathlib import Path
import random,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m
rng=random.Random(106)
m.box(0,0,8,32,180,16,'797E80')
m.box(0,0,15,32,180,3.333333,'B7B6AB')
m.asset('SM_FrontStep')

# Widen the paving at the garage shutter. Leave a 3.72 m approach between the gate posts.
def half(x):
    return 330-144*min(1,max(0,(x-2300)/880))
def stone(x1,x2,y1,y2,c,z=3):
    m.box((x1+x2)/2-2300,-1390-(y1+y2)/2,z/2,x2-x1,y2-y1,z,c)
def point(x,y,z):
    return x-2300,-1390-y,z

for i in range(11):
    a=1984+i*130.5
    b=a+129.8
    for j in range(4):
        p,q=j/2-1+.002,(j+1)/2-1-.002
        corners=[(a,p),(a,q),(b,q),(b,p)]
        c=rng.choice(['898C8C','828789','898A87','8D908E'])
        v=[point(x,-700+f*half(x),h) for h in (0,3) for x,f in corners]
        m.solid(v,[(4,5,6,7),(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c)
for i in range(10):
    y=240-(i+1)*65
    stone(2460,2620,y+1 if i<9 else -428,y+64,rng.choice(['A29F94','A09C92','9C9A92']),3.5)
# Lawn and grass clumps stay clear of the walking surfaces.
nx,ny=40,106
grid=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=i*1120/nx+(rng.uniform(-8,8) if 0<i<nx else 0)
        y=j*3180/ny+(rng.uniform(-8,8) if 0<j<ny else 0)
        grid.append((x,-y,rng.uniform(.6,1.1)))
for j in range(ny):
    for i in range(nx):
        k=j*(nx+1)+i
        t=round(math.sin(i*.25+j*.14)*6+math.sin(i*.13-j*.38)*4+rng.uniform(-3,3))
        m.solid([grid[k+b] for b in (0,nx+1,nx+2,1)],[(0,1,2,3)],'%02x%02x%02x'%(82+t,99+t,58+t))
for _ in range(3400):
    x=rng.uniform(2312,3408);y=rng.uniform(-1378,1778)
    if abs(y+700)<half(x)+8 or (x<2628 and -425<y<252):continue
    border=min(x-2300,3420-x,y+1390,1790-y)<60
    if not border and rng.random()<.78:continue
    for n in range(6):
        a=rng.uniform(0,6.283)
        X=x+rng.uniform(-6,6);Y=y+rng.uniform(-6,6)
        u,v=math.cos(a),math.sin(a)
        h=rng.uniform(6,24) if border else rng.uniform(3,9)
        m.solid([point(X-v,Y+u,.8),point(X+v,Y-u,.8),point(X+u*h*.42,Y+v*h*.42,h)],[(0,1,2)],rng.choice(['86905B','606F3D','959255','54633A']))
m.asset('SM_FrontyardGround')

