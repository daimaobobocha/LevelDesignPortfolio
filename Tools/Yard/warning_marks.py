"""Safety markings in the YZ plane. Distances are centimetres."""
from math import sin,cos,pi,hypot
from random import Random
import model as m


def tape(y0,y1,z0,z1,x,width,peel=2,drop=1):
    """Attached at the first end, a frayed, peeling tail at the other."""
    length=hypot(y1-y0,z1-z0)
    rng=Random(y0*199+y1)
    cols=round(length/(width*.78))
    depth=1 if x>0 else -1
    for row in range(15):
        v=row/14-.5
        tear=rng.uniform(-.14,.14)-(.31 if row in (4,11) else 0)
        start=rng.uniform(-.06,.06)
        path=[]
        for col in range(cols+1):
            shift=(.68*v if 0<col<cols else start if col==0 else .48*v+tear)
            t=col/cols+shift*width/length
            curl=max(0,(t-.56)/.44)**2
            path.append((x+depth*peel*curl*(1+.4*v),y0+(y1-y0)*t,
                         z0+(z1-z0)*t+width*v-drop*curl))
        if row:
            for j in range(cols):
                m.solid([last[j],last[j+1],path[j+1],path[j]],[(0,1,2,3)],
                        'FFCC09' if j%2 else '111213')
        last=path


def stop(side):
    """Galvanized octagon with a rolled rim, white keyline and two nail heads."""
    def face(x,points,color):
        vertices=[(side*(x+9),side*y,118+z) for y,z in points]
        m.solid(vertices,[tuple(range(len(vertices)))],color)
    def ring(radius,n=8):
        return [(radius*cos((2*i+1)*pi/n),radius*sin((2*i+1)*pi/n)) for i in range(n)]
    edge=ring(46)
    m.solid([(side*x,side*y,118+z) for x in (58,59.5) for y,z in edge],
            [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)],'74777A')
    face(49,edge,'5D6368')
    face(50.5,edge,'BCC0BD')
    face(50.61,ring(45.4),'BC0D0B')
    face(50.73,ring(43.6),'FFFBF2')
    face(50.85,ring(41.3),'CE1011')
    # Vector lettering, readable from both approaches even in a cooked build.
    def glyph(y,outline):
        face(51.02,[(y+a,b) for a,b in outline],'FFFCF0')
    glyph(-35,[(14,6),(10,6),(10,8),(5,8),(4,7),(4,4),(14,-1),
               (14,-9),(11,-12),(3,-12),(0,-9),(0,-5),(4,-5),(4,-7),
               (5,-8),(10,-8),(10,-4),(0,1),(0,9),(3,12),(11,12),(14,9)])
    glyph(-17.5,[(0,12),(15,12),(15,8),(9.6,8),(9.6,-12),(5.4,-12),(5.4,8),(0,8)])
    for start,low in [(1,-12),(20,-2)]:
        outer=[(0,low+3),(0,9),(3,12),(12,12),(15,9),(15,low+3),(12,low),(3,low)]
        inner=[(4,low+5),(4,7),(5,8),(10,8),(11,7),(11,low+5),(10,low+4),(5,low+4)]
        for j in range(8):
            k=(j+1)%8
            glyph(start,[outer[j],outer[k],inner[k],inner[j]])
    glyph(20,[(0,1),(3,-2),(4,-2),(4,-12),(0,-12)])
    for z in (-32,32):
        for x,r,c in [(51,1.8,'3C3530'),(51.2,1.15,'AAA7A1')]:
            face(x,[(y,h+z) for y,h in ring(r,12)],c)
