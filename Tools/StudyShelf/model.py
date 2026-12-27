"""Generate a single vertex-painted FBX in an external staging directory, in cm."""
from pathlib import Path
import random, sys
rng=random.Random(72)
from painted_mesh import box, export
wood='6D402B'
edge='926044'
dark='39231C'
gold='C19854'
box(0,-15,110,116,2,208,dark)
for sign in (-1,1):
    box(58*sign,0,110,4,34,210,wood)
    box(58*sign,17,110,5,2,210,edge)
    box(58*sign,18,110,2,.4,204,wood)
for z,w,d,h,c in [(4,122,36,8,dark),(9,124,38,2,edge),(212,122,36,4,edge),(216,126,39,4,wood),(219,128,40,2,edge)]:
    box(0,0,z,w,d,h,c)
box(0,0,24,112,30,30,dark)
for x in (-28,28):
    box(x,16,24,54,3,26,wood)
    box(x,17.8,24,49,1,21,edge)
    box(x,18.5,24,46,1,18,wood)
    box(x,19.3,24,12,1,5,gold)
    box(x,20,24,10,.5,3,dark)
    box(x,20.5,24,9,1,1,gold)
palette='77352F 254347 3A503A 35425A 97613B 933F2A 684739 373235 927652 5A2733'.split()
for row in range(5):
    z=40+34*row
    box(0,0,z-1,112,34,3,wood)
    box(0,17,z-1,112,1,2,edge)
    x=-54
    limit=20 if row in (1,3) else 54
    while x+6<limit:
        w=rng.uniform(3.1,6.5)
        h=rng.uniform(22,30)
        y=rng.uniform(7,14)
        c=rng.choice(palette)
        x+=w/2
        box(x,y-10,z+.6+h/2,w,20,h,c)
        box(x,y-10,z+h+.65,w-.7,18,.18,'C7AE80')
        for p in [2,3,h-3,h-6]:
            box(x,y+.06,z+.6+p,w*.92,.18,.33,gold if row!=2 else dark)
        if rng.random()<.7:
            box(x,y+.08,z+h*.64,w*.78,.2,4,dark)
            for p in (0,1):box(x,y+.2,z+h*.64+p,w*.55,.1,.35,gold)
        x+=w/2+rng.uniform(.06,.4)
    if row in (1,3):
        for j in range(4 if row==1 else 3):
            x=38+rng.uniform(-2,2)
            y=rng.uniform(10,14)
            c=rng.choice(palette)
            box(x,y-10,z+3+j*5,27,19,4,'B59973')
            for dz in (-2,2):box(x,y-10,z+3+j*5+dz,28,20,.55,c)
            box(x,y,z+3+j*5,28,1,4.5,c)
            box(x,y+.6,z+3+j*5,10,.25,.65,gold)

stage=Path(sys.argv[1])
stage.mkdir(parents=True,exist_ok=True)
export(stage/'SM_StudyShelf.fbx')
