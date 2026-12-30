"""Continuous gravel and graded lawn edges. Coordinates are UE centimetres."""
from math import cos, sin, tau, exp, hypot
from random import Random
import struct
import model as m
from road_layout import END, half_width, drive_width, merge, walk_distance

TILE = 132


def ramp(t):
    return min(1,max(0,t))


def lawn_rise(distance):
    # The lawn continues underneath the gravel, then rises at the shoulder.
    return 3.5*ramp((distance+5)/22)


# Centreline turns tangent to the straights at the gate and the rear steps.
REAR_BENDS = ((-655,895,225),(-310,370,120))


def rear_distance(x,y):
    (a,b,r),(c,d,s)=REAR_BENDS
    if x<a: dist=abs(y-1120)
    elif y>b: dist=abs(hypot(x-a,y-b)-r)
    elif y>=d: dist=abs(x+430)
    elif x<c: dist=abs(hypot(x-c,y-d)-s)
    else: dist=abs(y-250)
    return dist-72


def front_distance(x,y):
    return merge(abs(y+700)-half_width(x),walk_distance(x,y),165)


def front_rise(x,y):
    return lawn_rise(front_distance(x,y))


def rear_sections():
    (a,b,r),(c,d,s)=REAR_BENDS
    for i in range(43):
        yield -1320+(a+1320)*i/43,1120,0,1
    for i in range(27):
        t=tau*i/(4*26)
        yield a+r*sin(t),b+r*cos(t),sin(t),cos(t)
    for i in range(1,35):
        yield -430,b+(d-b)*i/35,1,0
    for i in range(19):
        t=tau*i/(4*18)
        yield c-s*cos(t),d-s*sin(t),cos(t),sin(t)
    yield -282,250,0,1


def backyard():
    first = len(m.faces)
    rng = Random(294)
    prev = None
    for x,y,nx,ny in rear_sections():
        row = []
        for offset,z,tone in [(-82,.4,92),(-67,2.35,125),(-56,1.75,202),
                              (-23,1.68,217),(7,1.64,213),(41,1.72,206),
                              (67,2.35,125),(82,.4,92)]:
            t=offset+rng.uniform(-3,3)
            row.append(((x+1320+nx*t,-1200-y-ny*t,z),tone+rng.uniform(-13,13)))
        if prev:strip(prev,row)
        prev = row
    return first


def strip(prev,row):
    for j in range(len(row)-1):
        quad = [prev[j],prev[j+1],row[j+1],row[j]]
        if all(v==0 for p,v in quad):continue
        c = round(sum(v for p,v in quad)/4)
        m.solid([p for p,v in quad],[(0,1,2,3)],'%02x%02x%02x'%(c,c,c))


def path_point(x,y,ox,oy):
    # Share one height field through the junction, so no two gravel surfaces
    # overlap. The matching grass rises through the buried lip at the verge.
    distance=front_distance(x,y)
    if distance>35:return ((x-ox,oy-y,.48),0)
    d=distance+2.6*sin(x*.077+y*.14)+1.9*cos(y*.19-x*.13)
    z=1.85+.65*ramp((x-3280)/140)
    z+=.5*ramp((d+16)/13)
    z+=(.48-z)*ramp((d+3)/14)
    tone=211+9*sin(x*.043+y*.027)+8*cos(x*.089-y*.122)-108*ramp((d+17)/18)
    return ((x-ox,oy-y,z),tone)


def outside_walk():
    # Raised turf flanks the short path beyond the pedestrian opening.
    prev=None
    for x in range(3420,4301,10):
        row=[]
        for y in (-140,-50,*range(20,281,10),350,440):
            d=walk_distance(x,y)
            z=.85+3.8*ramp((d+5)/22)*ramp((200-d)/150)
            row.append((x,-y,z))
        if prev:
            for j in range(len(row)-1):
                quad=[prev[j],prev[j+1],row[j+1],row[j]]
                if max(p[2] for p in quad)>1.2:
                    m.solid(quad,[(0,1,2,3)],'526139')
        prev=row
    first=len(m.faces)
    prev=None
    for x in range(3420,4151,10):
        row=[path_point(x,y,0,0) for y in range(20,281,10)]
        if prev:strip(prev,row)
        prev=row
    surface(3420,END)
    return first


def shoulder_tint(v,color):
    # Soil showing through the thinner gravel at the foot of the barricade.
    x,d=v.x,700-v.y
    extra=drive_width(x,1)-half_width(x)
    if extra<=0 or d<130:return color
    feather=sin(x*.092+d*.053)*9+cos(x*.037-d*.146)*7
    a=ramp((d-147+feather)/51)*ramp(extra/38)
    a*=.92+.08*sin(x*.176+d*.105)
    return (color[0]*(1-.19*a),color[1]*(1-.33*a),color[2]*(1-.44*a),color[3])


def surface(start, stop, ox=0, oy=0):
    rng = Random(start)
    first = len(m.faces)
    def point(x, y, z):
        return x-ox, oy-y, z

    def edge(x, s):
        # Fixed endpoints at the garage, gate and road. Let the rest wander.
        blend = min(1, (x-start)/90, (stop-x)/90)
        return drive_width(x,s) + blend*(4*sin(x*.023+s)+3*sin(x*.071-s)+rng.uniform(-4,4))

    def depth(x, d):
        # Meet the higher road deck, the timber feet and the highway flush.
        z = 1.85 + .65*ramp((x-3280)/140)
        z += .85*max(ramp((200-abs(x-(3420+END)/2))/130),ramp((x-END+160)/130))
        return z - .4*exp(-((abs(d)-78)/20)**2)*ramp((END-x)/100)

    # Share vertices between strips so the surface has no paving joints.
    lanes = [-140,-110,-95,-78,-62,-45,-24,0,24,45,62,78,95,110,140]
    rows = round((stop-start)/(11 if stop==3420 else 19))
    for i in range(rows+1):
        x = start+(stop-start)*i/rows
        left,right = edge(x,-1),edge(x,1)
        ds = [-left-12,-left+4,-left+19]+lanes+[right-19,right-4,right+12]
        drift = 3*sin(x*.013)+2*cos(x*.022)
        row = []
        for d in ds:
            rut = exp(-((abs(d-drift)-78)/19)**2)
            margin = min(d+left,right-d)
            fade = ramp(margin/19)
            z = depth(x,d)
            bank = min(ramp((x-2280)/45),ramp((END-x)/90))
            if margin<0:z += (.48-z)*bank
            else:z += .8*bank*(1-fade)
            tone = (215 + 12*sin(x*.016+d*.027) + 10*cos(x*.043-d*.054)
                    + rng.uniform(-12,12) - 42*rut - (1-fade)*101)
            row.append((point(x,-700+d,z),tone))
        if start==3420:
            # Subdivide without changing the road's seeded chips and wheel tracks.
            (a,ta),(b,tb)=row[-4:-2]
            row[-3:-3]=[(tuple(v+(w-v)*k/5 for v,w in zip(a,b)),ta+(tb-ta)*k/5)
                        for k in range(1,5)]
        if stop==3420 and x>=2300:
            # Extend the right-hand shoulder into the walk. Use the same
            # boundary samples at X=3420 on both sides of the fence.
            low=-700+right-19
            row=row[:-2]
            for k in range(1,53):
                y=low+(20-low)*k/53
                row.append(path_point(x,y,ox,oy))
            row.extend(path_point(x,y,ox,oy) for y in range(20,281,10))
        if i:
            strip(prev,row[:len(prev)])
        prev = row

    # Low, irregular chips, concentrated just outside the compacted wheel tracks.
    for _ in range(round((stop-start)*.43)):
        x = rng.uniform(start+6,stop-6)
        s = rng.choice([-1,1])
        width = drive_width(x,s)
        d = s*(width+rng.uniform(-21,17) if rng.random()<.68 else rng.uniform(0,width))
        if abs(abs(d)-78)<22 or (2460<x<2620 and d>264):continue
        r = rng.uniform(.5,2.1)
        angle = rng.uniform(0,tau)
        h = depth(x,d)
        verts = [point(x+r*cos(angle+j*tau/5),-700+d+r*.78*sin(angle+j*tau/5),h-.42)
                 for j in range(5)]
        verts.append(point(x+r*.23,-700+d,h+r*.55))
        m.solid(verts,[(j,5,(j+1)%5) for j in range(5)],
                rng.choice(['897F72','A79E95','B1ADAA','EAE6DF','D1BDA1','E1DACE']))
    return first


def bake():
    """Bake a seamless gravel height field into two mipmapped UE texture sources."""
    import numpy as np
    size = 1024
    rng = np.random.default_rng(724)
    def noise(n):
        grid = rng.normal(size=(n,n))
        t = np.arange(size)*n/size
        i = t.astype(int)
        j = (i+1)%n
        a = t-i
        strip = grid[:,i]*(1-a) + grid[:,j]*a
        return strip[i,:]*(1-a[:,None]) + strip[j,:]*a[:,None]
    fine = noise(size)
    sand = noise(384)
    dirt = noise(96)
    value = 138 + 10*dirt + 12*sand + 11*fine + 7*noise(13)
    warm = 14 + 2*dirt
    height = .12*dirt + .18*sand + .08*fine
    # Each fragment has a rotated, slightly chipped outline and an uneven crown.
    for radius,count in [(2.4,19200),(5.3,4700),(9.8,780),(15,100)]:
        pad = int(radius*1.65)+2
        y,x = np.mgrid[-pad:pad+1,-pad:pad+1]
        for _ in range(count):
            cx,cy = rng.integers(size,size=2)
            ix,iy = (cx+x)%size,(cy+y)%size
            a = rng.uniform(0,tau)
            r = radius*rng.uniform(.65,1.36)
            u = (x*cos(a)+y*sin(a))/r
            v = (y*cos(a)-x*sin(a))/(r*rng.uniform(.52,1.02))
            dist = .71*(u*u+v*v)+.29*np.maximum(u*u,v*v)+.12*sand[iy,ix]
            crown = np.maximum(0,1-dist)**.52
            top = crown*(.43+r*.33)+.07*fine[iy,ix]
            mask = (dist<1)&(top>height[iy,ix])
            p = iy[mask],ix[mask]
            height[p] = top[mask]
            value[p] = rng.normal(135,28)+35*crown[mask]+6*fine[p]+7*u[mask]
            warm[p] = rng.uniform(-3,17)
    def save(name,channels):
        # TGA, uncompressed, top-left origin.
        bgr = np.stack(channels[::-1],axis=-1).clip(0,255).astype('uint8')
        with (m.out/(name+'.tga')).open('wb') as f:
            f.write(struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,size,size,24,32))
            f.write(bgr.tobytes())
    dx,dy = [(np.roll(height,1,k)-np.roll(height,-1,k))*.53 for k in (1,0)]
    inv = 127/np.sqrt(1+dx*dx+dy*dy)
    save('T_DriveGravel_N',(128+dx*inv,128+dy*inv,128+inv))
    ao = sum(np.roll(height,n,k) for k in (0,1) for n in (-3,3))*.25
    value -= np.maximum(0,ao-height)*29
    save('T_DriveGravel_D',(value+warm,value,value-warm*1.36))
