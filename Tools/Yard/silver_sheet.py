"""Blender export. A single bare sheet cut to fit the existing cover collision."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m
from warning_marks import tape

# Same pitch and phase as the 22 ribs on the scaled steel crawl fence.
pitch=(240-26)/22*(282.5/240)
profile=[(-78.,1.)]
for i in range(-7,7):
    center=(i+.5)*pitch
    for offset,height in [(-3.75,-1.),(-2.4,1.),(2.4,1.),(3.75,-1.)]:
        if -78<center+offset<78:
            profile.append((center+offset,height))
profile.append((78.,1.))

# One bent sheet with a matching back and closed cut edges.
for i,((a,h),(b,k)) in enumerate(zip(profile,profile[1:])):
    points=[(x+dx,y,z) for y,x in ((a,h),(b,k))
            for dx,z in ((.29,-68.5),(.29,68.5),(-.29,68.5),(-.29,-68.5))]
    sides=[(j,j+4,(j+1)%4+4,(j+1)%4) for j in range(4)]
    if i==0:sides.append((0,1,2,3))
    if i==len(profile)-2:sides.append((7,6,5,4))
    m.solid(points,sides,'C6CBD0' if h+k>=0 else 'B4BAC0')

def clip(poly,y,side):
    result=[]
    for p,q in zip(poly[-1:]+poly,poly):
        if (p[1]-y)*(q[1]-y)<0:
            t=(y-p[1])/(q[1]-p[1])
            result.append((p[0]+t*(q[0]-p[0]),y,p[2]+t*(q[2]-p[2])))
        if side*(q[1]-y)>=0:
            result.append(q)
    return result

warning_start=len(m.faces)
first_vertex=len(m.verts)
# Torn remnants, leaving the bare centre and interaction prompt clear.
tape(-77,-29,51,41,.41,9,3,2)
tape(77,46,22,29,.41,8,1.5,1)
tape(-76,-20,-42,-23,.41,9,3.5,3)
# Split every stripe at the bends so it follows the metal even at grazing angles.
stripes=[([m.verts[j] for j in face],color)
         for face,color in zip(m.faces[warning_start:],m.colors[warning_start:])]
del m.verts[first_vertex:],m.faces[warning_start:],m.colors[warning_start:]
for poly,color in stripes:
    for (a,h),(b,k) in zip(profile,profile[1:]):
        piece=clip(clip(poly,a,1),b,-1)
        if len(piece)>=3:
            m.solid([(x+h+(k-h)*(y-a)/(b-a),y,z) for x,y,z in piece],
                    [tuple(range(len(piece)))],color)
m.asset('SM_SilverSheet',warning_start=warning_start)
