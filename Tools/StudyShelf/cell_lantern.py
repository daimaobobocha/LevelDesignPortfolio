"""Build a small hurricane lantern for the writing desk, dimensions in cm."""
from math import sin,cos,tau,pi,atan2
import tempfile
from pathlib import Path
import painted_mesh as m
from cell_uv import surface
out=Path(tempfile.gettempdir())/'RE01Basement'
out.mkdir(exist_ok=True)
black,bronze,iron='101617','CE974D','2C3232'
def quad(points,c):
    i=len(m.verts)//3
    for x,y,z in points:
        m.verts.extend([x,y,z])
        if c:
            rgba=[int(c[j:j+2],16)/255 for j in (0,2,4)]+[1]
        else:
            k=max(0,1-abs(z-12)/7)
            rgba=[.27+.73*k,.055+.44*k*k,.012+.123*k**4,1]
        m.colors.extend(rgba)
    m.indices.extend([i,i+1,i+2,-i-4])
    m.uv.extend([0,0,1,0,1,1,0,1])
def revolve(profile,c,x=0,y=0):
    for i in range(40):
        def p(j,r,z):return x+r*cos(j*tau/40),y+r*sin(j*tau/40),z
        for a,b in zip(profile,profile[1:]):
            quad([p(i,*a),p(i+1,*a),p(i+1,*b),p(i,*b)],c)
def wire(path,r,c):
    prev=None
    for j,(x,y,z) in enumerate(path):
        a=path[max(0,j-1)]
        b=path[min(len(path)-1,j+1)]
        theta=atan2(b[2]-a[2],b[0]-a[0])
        ring=[(x+r*sin(theta)*cos(i*tau/10),y+r*sin(i*tau/10),z-r*cos(theta)*cos(i*tau/10)) for i in range(10)]
        if prev:
            for i in range(10):quad([prev[i-1],prev[i],ring[i],ring[i-1]],c)
        prev=ring
# Rolled fuel tank, wick collar and filler cap.
revolve([(5.9,0),(6.4,.27),(6.4,.82),(6,1),(5.8,3.3),(5.5,3.8),(3,4.6),(2,4.6)],iron)
revolve([(6.4,.48),(6.48,.52),(6.48,.72),(6.4,.78)],bronze)
revolve([(3.3,4),(3.6,4.8),(4.7,5.45),(4.7,5.87),(3.6,6.3)],black)
revolve([(4.7,5.6),(4.8,5.63),(4.8,5.85),(4.5,6.05)],bronze)
revolve([(1,3.8),(1.16,4.35),(1.16,4.88),(.9,5),(.01,5)],bronze,2,4)
# Vented chimney and brass trim.
revolve([(3.8,17),(5.1,17.6),(5.1,18),(3.6,19.1),(3.55,21.6),(4.4,22),(4.4,22.4),(2,23.5),(1.3,23.65),(.01,23.65)],iron)
for z,r in [(17.7,5.16),(19.15,3.64),(21.45,3.65),(22.22,4.46)]:
    revolve([(r,z),(r,z+.18)],bronze)
for i in range(16):
    a=tau*i/16
    revolve([(.22,19.48),(.22,21.16)],black,3.45*cos(a),3.45*sin(a))
for s in [-1,1]:
    wire([(s*x,0,z) for x,z in [(4.9,2.6),(6.1,4),(6.95,6),(7,8),(7,17.2),(6.7,18.7),(5.8,19.6),(3.25,20.2)]],.69,iron)
    revolve([(.8,16.5),(.86,16.6),(.86,17.3),(.8,17.45)],bronze,7*s)
    for side in [-1,1]:
        wire([(s*x,side*y,z) for x,y,z in [(-5.7,.5,6),(-4.6,3.3,8),(-2.2,5.36,10),(0,5.55,11.6),(2.5,4.36,14.3),(5.46,.7,17.8)]],.105,iron)
wire([(-7.65,0,17),(-8.13,0,22)]+[(-8.13*cos(i*pi/24),0,23+8.7*sin(i*pi/24)) for i in range(25)]+[(8.13,0,22),(7.65,0,17)],.19,black)
wire([(-1.15*cos(i*pi/16),0,23.45+1.8*sin(i*pi/16)) for i in range(17)],.19,bronze)
m.export(out/(surface('Lantern')+'.fbx'))
for a in (m.verts,m.indices,m.colors,m.uv):a.clear()
revolve([(3.5,5.9),(4.5,6.6),(5.2,8),(5.44,9.5),(5.35,11),(5.1,12),(4.55,14),(4.2,16),(4.15,17.7)],None)
m.export(out/'SM_CellHDChimney.fbx')
