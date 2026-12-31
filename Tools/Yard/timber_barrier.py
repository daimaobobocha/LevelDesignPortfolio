"""Blender geometry for the crossed log roadblock. X runs along the driveway."""
from math import cos, sin, tau
from random import Random
from mathutils import Vector
import model as m
from warning_marks import tape,stop


def build(export):
    rng = Random(621)
    up = Vector((0, 0, 1))
    rope = ['AF8450', '967046', 'B78F62', '805C3B']
    iron = ['A59685', '928879', '736355', '837D74']

    def tube(points, r, palette, sides=6):
        """Sweep a small polygon section along the wire or lashing."""
        pts = list(map(Vector, points))
        axis = up
        for i, p in enumerate(pts):
            tangent = (pts[min(i+1, len(pts)-1)] - pts[max(0, i-1)]).normalized()
            if abs(axis.dot(tangent)) > .99:
                axis = tangent.orthogonal()
            b = tangent.cross(axis).normalized()
            axis = b.cross(tangent)
            ring = [p + r*(axis*cos(j*tau/sides)+b*sin(j*tau/sides)) for j in range(sides)]
            if i:
                m.solid(last+ring, [(j,(j+1)%sides,(j+1)%sides+sides,j+sides)
                                   for j in range(sides)], rng.choice(palette))
            last = ring

    def log(start, end, radius, pointed=False, foot=False):
        a, b = Vector(start), Vector(end)
        v = b-a
        d = v.normalized()
        u = d.cross(up).normalized()
        w = d.cross(u)
        n = 18 if not pointed else 10
        rays = [(u*cos(i*tau/n)+w*sin(i*tau/n))*radius*rng.uniform(.93,1.04)
                for i in range(n)]
        rings = []
        grain = rng.choice([['897463','A28C73','AE9882','8D7864','786450'],
                            ['90745B','97795B','AB8D6D','82674E','987D62']])
        colors = rng.choices(grain, k=n)
        cut = 1-29/v.length if pointed else .974
        for k,(t,scale) in enumerate([(0,.92),(.08 if foot else .035,1),(.50,.98),(cut,.94),(1,.035 if pointed else .86)]):
            ring = []
            for ray in rays:
                p = a + t*v + ray*scale + d*rng.uniform(-.55,.55)
                if foot and k==0:
                    p -= d*(p.z/d.z)
                ring.append(p)
            if k:
                for j in range(n):
                    h = (j+1)%n
                    face = [rings[-1][j],rings[-1][h],ring[h],ring[j]]
                    c = colors[j]
                    if k==4 and pointed:c = rng.choice(['D7B687','B59471','C9AB83'])
                    elif k==1 and foot:c = '594637'
                    m.solid(face, [(0,1,2,3)], c)
                    if k in (2,3):
                        # Tapered splits and highlights follow the grain.
                        off = (rays[j]+rays[h]).normalized()*.07
                        p,q = face[0].lerp(face[1],.34),face[3].lerp(face[2],.43)
                        mid = p.lerp(q,.46)+(face[1]-face[0])*rng.uniform(.04,.13)
                        m.solid([p.lerp(q,rng.uniform(.02,.34))+off,mid+off,
                                 p.lerp(q,rng.uniform(.63,.97))+off],[(0,1,2)],
                                rng.choice(['624A38','544439','B99B78']))
            rings.append(ring)
        # Cut ends with irregular concentric growth rings.
        for edge,normal in [(rings[0],-d),(rings[-1],d)]:
            center = sum(edge, Vector())/n
            for size,c in [(.88,'624835'),(.74,'C6A376'),(.68,'A1825E'),
                           (.45,'BD986D'),(.38,'9C7652'),(.13,'BC976F'),(0,'806145')]:
                inner = [center.lerp(p,size) for p in edge]
                for j in range(n):
                    h = (j+1)%n
                    face = [edge[j],edge[h],inner[h],inner[j]][:4 if size else 3]
                    if normal.dot(d)<0:face.reverse()
                    m.solid(face,[tuple(range(len(face)))],c)
                edge = inner

    # Three crossed trestles share the spine and the two lower side poles.
    for y in (-171,0,171):
        for sign in (-1,1):
            z = rng.uniform(137,145)
            log((sign*76,y+sign*9,0),(sign*(76-z*.85),y+sign*9,z),10.6,foot=True)
        for k in range(4):
            tube([(15*cos(t),20*sin(t)+y,85+2.65*k+4*cos(t))
                  for t in (tau*j/24 for j in range(25))],1.45,rope)
        for sign in (-1,1):
            for k in (-1,1):
                tube([(14*cos(t),y+sign*8+1.6*k+7*sin(t),101+18*sin(t))
                      for t in (tau*j/20 for j in range(21))],1.45,rope)
    log((0,-202,110),(0,202,110),11)
    for side in (-1,1):
        log((side*49,-201,46),(side*49,201,46),8.6)
        for y in (-171,0,171):
            for k in (-1,1):
                tube([(side*42+17*cos(t),y+side*9+k*1.6+6*sin(t),46+11*sin(t))
                      for t in (tau*j/18 for j in range(19))],1.65,rope)
    for y in (-137,-98,-59,-28,30,64,102,138):
        log((49,y,5),(-108+rng.uniform(-6,6),y+rng.uniform(-6,6),rng.uniform(80,92)),5.6,True)

    # A continuous coil above the beam, with crossed barbs and a tension strand.
    coil = []
    for j in range(15*20+1):
        t = tau*j/20
        y = -189 + 378*j/300
        r = 27+1.5*sin(t*.21)
        p = Vector((r*sin(t), y+4*sin(t), 145-r*cos(t)))
        coil.append(p)
        if j%4==2:
            for sign in (-1,1):
                delta = Vector((sin(t),sign*.68,-cos(t)))*3.9
                tube([p-delta,p+delta],.49,iron,4)
    tube(coil,.85,iron)
    tube([(0,-188,121),(0,188,121)],.88,iron)
    # Fasten a plate on each face of the central trestle, clear of the wire.
    for side in (-1,1):
        m.box(side*32,0,110,45,12,13,'78614D')
        m.box(side*55,0,116,7,11,77,'806C55')
    warning_start=len(m.faces)
    for side in (-1,1):
        tape(-142,-81,111,107,side*11.8,10,8,16)
        tape(143,103,111,109,side*11.8,10,6,8)
        tape(138,68,47,44,side*58.3,10,9,14)
        stop(side)
    # Leave room beside the obstacle. The collision shapes follow the feet,
    # projecting timber tips and coil without a full-depth invisible wall.
    export('SM_TimberWireBarrier',[(0,0,24,160,389,48),
        (-27,0,70,161,384,53),(0,0,132,78,388,75)],warning_start)
