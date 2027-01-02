"""Generate a portable mechanical typewriter in centimetres. The keys face FBX +Y."""
import math,tempfile,sys
from pathlib import Path
import painted_mesh as m
from painted_mesh import box

cell='--cell' in sys.argv
hd=cell and '--hd' in sys.argv
out=Path(tempfile.gettempdir())/('RE01Basement' if cell else 'RE01_Typewriter')
out.mkdir(exist_ok=True)
ink,iron,teal,trim,ivory,brass='101617','2C3232','155858','388680','F4DEAF','CE974D'

def drum(x,y,z,r,h,color,axle=False,n=16):
    first=len(m.verts)//3
    rgb=[int(color[i:i+2],16)/255 for i in (0,2,4)]+[1]
    for height in (-h/2,h/2):
        for i in range(n):
            a=math.tau*i/n
            u,v=r*math.cos(a),r*math.sin(a)
            m.verts.extend((x+height,y+u,z+v) if axle else (x+u,y+v,z+height))
    def face(ids):
        m.indices.extend(first+i for i in ids)
        m.indices[-1]=-1-m.indices[-1]
        m.colors.extend(rgb*len(ids))
        m.uv.extend([0,0]*len(ids))
    for i in range(n):
        j=(i+1)%n
        face([i,j,n+j,n+i])
        if 0<i<n-1:
            face([0,j,i])
            face([n,n+i,n+j])

# Enameled case and stepped keyboard bed.
for s in (-1,1):
    for t in (-1,1):drum(15*s,14*t,.6,1.65,1.2,ink)
box(0,0,2,37,36,2,iron)
box(0,0,3.55,38,36,2.3,teal)
box(0,0,4.76,37.8,35.8,.18,trim)
box(0,0,5.1,37,35,.6,ink)
box(0,-8.5,9.6,37.5,18,9,teal)
box(0,-8.5,14.2,37,17,.4,trim)
for s in (-1,1):
    for i in range(6):
        box(18*s,15-i*3,5.45+i*.45,1.6,3.05,2+i*.9,teal)
    box(s*17,-11,16,3.4,11,4.5,teal)
    box(s*17,-11,18.3,3,10,.35,trim)
for row,count in enumerate([10,10,11,12]):
    y=12.3-row*3.08
    z=7+row*1.13
    for col in range(count):
        x=(col-(count-1)*.5)*2.72
        drum(x,y,(z+5)/2,.32,z-5,brass,n=8)
        drum(x,y,z,1.19,.78,iron,n=12)
        drum(x,y,z+.45,1.14,.18,brass,n=12)
        drum(x,y,z+.59,.98,.14,ivory if col or row else 'AA301F',n=12)
        if hd:continue
        box(x,y,z+.68,.13,.68,.055,ink)
        box(x+.11,y+(col%3-1)*.22,z+.68,.42,.11,.055,ink)
box(0,15.6,6.2,19,1,1.6,iron)
box(0,15.6,7.15,21,2.3,.66,ivory)
box(0,15.6,7.51,20.8,2.15,.1,'D8BD8C')
# Ribbon reels, type bars, platen and carriage lever.
for s in (-1,1):
    drum(11*s,-4.8,14.8,4.16,1.1,ink)
    drum(11*s,-4.8,15.42,3.3,.2,iron)
    drum(11*s,-4.8,15.68,.93,.35,brass)
    for i in range(6):
        a=i*math.tau/6
        drum(11*s+2.3*math.cos(a),-4.8+2.3*math.sin(a),15.55,.6,.12,ink,n=8)
for i in range(-12,13):
    box(i*.41,-4.7,14.8,.19,6+i*i*.014,.75,'B7B09B',i*2)
box(0,-1,12,13,2,4,iron)
box(0,.12,12,9,.3,2,brass)
box(0,.31,12,8,.12,1.45,ink)
for i in range(-2,3):box(i*1.1,.42,12,.65,.12,.76,ivory)
drum(0,-13,18.6,2.7,32,ink,True,24)
drum(0,-13,18.6,.65,44,brass,True)
for s in (-1,1):
    drum(s*21,-13,18.6,2.25,2.7,iron,True)
    drum(s*22.4,-13,18.6,1.55,.25,brass,True)
box(19,-7,20.4,.5,13,.52,brass)
box(21,-.5,21.2,5,.72,.8,brass,-18)
box(23,-.5,22.1,2.5,1.5,1.2,iron,-18)
# Typed sheet with a red margin and a mechanical ruler.
box(0,-12,27.3,23,.23,20.5,'F4E8C9')
if not hd:box(9.9,-11.85,28,.1,.12,18.8,'B75841')
for j in range(0 if hd else 7):
    for i in range(4):
        box(6.7-i*4.5,-11.84,29-j*1.05,2.3+((j*3+i)%4)*.45,.09,.16,'61534B')
letters=[[7,4,7,1,7],[2,5,7,5,5],[5,5,5,5,2],[7,4,6,4,7]]
for k,rows in enumerate([] if cell else letters):
    for j,bits in enumerate(rows):
        for i in range(3):
            if bits & (4>>i):box(5.6-(4*k+i)*.8,-11.8,35-j*.8,.81,.14,.81,ink)
box(0,-9.75,18.3,33,.65,1.65,brass)
for i in range(-30,31):box(i*.5,-9.38,18.45,.1,.12,1 if i%5==0 else .5,ink)
if hd:
    from cell_uv import surface
    m.export(out/(surface('Writer')+'.fbx'))
else:
    m.export(out/('SM_CellTypewriter.fbx' if cell else 'SM_Typewriter.fbx'))

