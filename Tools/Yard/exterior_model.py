"""Blender Python. Exterior render shells follow measured BSP faces in centimetres."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as m
def block(x0,x1,y0,y1,z0,z1):
    m.box((x0+x1)/2,-(y0+y1)/2,(z0+z1)/2,x1-x0,y1-y0,z1-z0,'FFFFFF')

trim=[]
def wall(side,k,l,r,b,t,windows=(),door=None):
    def panel(offset,a,c,h,H,d):
        y=k+offset*(1 if side in ('E','N') else -1)
        if side in ('E','W'):return (y-d/2,y+d/2,a,c,h,H)
        return (a,c,y-d/2,y+d/2,h,H)
    holes=[]
    for x in windows:
        z=360 if b<460 else 660
        holes.append((x-70,x+70,z-60,z+60))
        trim.extend([panel(2,x-83,x+83,z-67,z-60,7),
                     panel(1.7,x-80,x+80,z+60,z+69,6)])
        for edge in (x-70,x+70):
            trim.append(panel(-8,edge-2,edge+2,z-60,z+60,24))
    if door is not None:
        holes.append((door-60,door+60,b,b+220))
        trim.append(panel(2,door-74,door+74,b+220,b+232,7))
        for edge in (door-62,door+62):
            trim.append(panel(2,edge-3,edge+3,b,b+220,7))
    for a,c,h,H in sorted(holes):
        if a>l:block(*panel(1,l,a,b,t,2))
        if h>b:block(*panel(1,a,c,b,h,2))
        if H<t:block(*panel(1,a,c,H,t,2))
        l=c
    if l<r:block(*panel(1,l,r,b,t,2))

wall('W',0,-900,1500,200,460,[-550,-70,570,1050],240)
wall('E',2000,-260,1500,200,460,[-140,410],door=150)
wall('N',1500,-2,2002,200,460)
wall('S',-900,-2,640,200,460)
wall('W',640,-1140,-900,200,460)
wall('S',-1140,638,2040,200,460)
wall('W',-200,-300,1500,500,800,[-70,590,1250])
wall('W',-40,-1200,-300,500,800,[-450])
wall('S',-300,-202,-40,500,800)
wall('S',-1200,-42,700,500,800)
wall('W',700,-1300,-1200,500,800)
wall('S',-1300,698,2002,500,800)
wall('E',2000,-1300,860,500,800)
wall('S',860,2000,2142,500,800)
wall('E',2140,860,1700,500,800,[1120,1480])
wall('N',1700,798,2142,500,800,[960,1450,1950])
wall('N',1500,-202,800,500,800,[210,610],-50)
wall('W',800,1500,1700,500,800,door=1580)
m.asset('SM_RedBrickSkin')

for dims in trim:block(*dims)
# Footings and perimeter slab returns. No overlap across the shutter.
for x0,x1,y0,y1 in [(0,2000,-300,1500),(0,940,-900,-300),(640,940,-1140,-900),(940,1980,-1140,-1100)]:
    block(x0-3,min(x1+3,940) if x1==940 else x1+3,y0-3 if y0!=-300 else y0,y1+3 if y1!=-1100 else y1,99,199.7)
for y in (-1120,-280):
    block(1979,2043,y-22,y+22,100,540)
block(1980,2043,-1100,-300,500,542)
block(1979,2037,-1100,-300,443,501)
block(1999,2063,-302,-258,539,801)
# Soffits, belt course, balcony and roof coping.
for a,b,c,d in [(-204,0,-300,1500),(-44,0,-900,-300),(-44,640,-1200,-900),
                (640,2004,-1300,-1140),(2000,2144,860,1500),(-204,2144,1500,1704)]:
    block(a,b,c,d,458.8,460)
for a,b,c,d in [(-204,0,-300,1700),(-44,0,-1200,-300),(696,700,-1300,-1200),
                (2000,2004,-1300,860),(2140,2144,860,1700)]:
    block(a,b if a>0 else a+4,c,d,460,499.8)
for a,b,c in [(-204,2144,1700),(-204,-40,-300),(-44,700,-1200),(696,2004,-1300),(2000,2144,860)]:
    block(a,b,c-4,c+4,460,499.8)
# Only clad the exposed edges of the overhang, leaving interior ceilings untouched.
block(-199,800,1500,1699,499.9,500.45)
for a,b,c,d in [(-201,2301,1701,1801),(-201,2301,-1401,-1301),
                (-201,-39,-1301,-300),(-39,700,-1301,-1200),
                (2001,2301,-1301,860),(2141,2301,860,1701),(-200,799,1502,1701)]:
    block(a,b,c,d,799.45,821)
block(-201,-200,-300,1701,800,821)
block(-205,2305,-1405,1805,820.9,827)
# Rear stair treads and risers.
for i in range(4):
    block(-320.8+30*i,-290.8+30*i,139.5,360.5,100,120.6+20*i)
    block(-322+30*i,-291+30*i,139,361,117+20*i,120.8+20*i)
# Hardscape beneath the separate lawns. Keep clear of the garage interior.
for a,b,c,d in [(-1520,0,-1650,2030),(1984,3620,-1650,2030),(0,1984,1500,2030),(0,1984,-1650,-1140),(0,640,-1140,-900)]:
    block(a,b,c,d,99.4,100.26)
m.asset('SM_ExteriorConcrete')
block(-19,19,-19,19,0,360)
block(-24,24,-24,24,0,24)
block(-22,22,-22,22,24,31)
block(-22,22,-22,22,331,342)
block(-26,26,-26,26,342,360)
m.asset('SM_PorchColumn')

# Front windows, centered in a 40 cm wall. Local -X faces into the room.
oak='875538'
edge='AA7951'
shadow='412D24'
paint='C9BEA2'
for s in (-1,1):
    m.box(-1,s*68,0,42,4,120,oak)
    m.box(-22,s*70,0,4,9,124,edge)
    m.box(-24.4,s*72,0,1,2,124,oak)
    m.box(1,0,s*57,42,132,6,oak)
    m.box(5,s*63,0,12,6,108,shadow)
    m.box(5,0,s*51,12,120,6,shadow)
    m.box(5,s*63,0,14,4,104,paint)
    m.box(5,0,s*51,14,122,4,paint)
m.box(-22,0,62,4,152,7,edge)
m.box(-24,0,64,2,156,3,oak)
m.box(-16,0,-53,31,160,4,edge)
m.box(-21,0,-57,3,149,4,oak)
m.box(5,0,0,11,4,98,paint)
for s in (-1,1):
    m.box(5,s*31,16,10,58,3.5,paint)
    m.box(5,s*31,14,8,58,1,shadow)
m.asset('SM_FrontWindow')


