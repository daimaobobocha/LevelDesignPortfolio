"""Generate the writing table and enamel pendant. Units are cm."""
from pathlib import Path
import tempfile,random,math,sys
hd='--hd' in sys.argv
import painted_mesh as m
from painted_mesh import box
out=Path(tempfile.gettempdir())/'RE01Basement'
out.mkdir(exist_ok=True)
rng=random.Random(72)
dark,edge,wood,gold='39251E','61371E','804928','B28347'
def save(name):
    if hd:
        from cell_uv import surface
        name=surface(name)
    m.export(out/(name+'.fbx'))
    for a in (m.verts,m.indices,m.colors,m.uv):a.clear()
for s in (-1,1):
    for j in (-1,1):
        x,y=s*62,j*27
        box(x,y,37,7.8,7.8,74,edge)
        box(x,y,3.8,8.25,8.25,7.6,dark)
        for z,h,w,c in [(10,2,8.45,wood),(53,2,8.4,wood),(62,14,8.4,edge),(71,3,9,wood)]:
            box(x,y,z,w,w,h,c)
    box(s*62,0,64,5,51,16,edge)
    box(s*62,0,18,5,49,6,wood)
    box(0,s*27,64,124,5,16,dark)
    box(0,s*27,56,124,6,2,wood)
    x=s*29
    box(x,30,64,56.8,2.5,13,wood)
    box(x,31.4,64,52,.7,9.5,edge)
    box(x,31.82,64,50,.3,8,'754326')
    for k in (-1,1):
        box(x+6*k,32.4,64,2.8,1,3.3,gold)
        box(x+6*k,33.5,64,1,2,1,dark)
    box(x,34.5,64,13.6,1.2,1.2,gold)
box(0,-25,18,124,4,6,edge)
box(0,0,73,142,70,2,dark)
for i,c in enumerate(['885231','975E38','88512C','8D5733','955D36','82502E']):
    y=(i-2.5)*12
    box(0,y,76,146,11.87,4,c)
    for _ in range(0 if hd else 12):
        x=rng.uniform(-67,67)
        box(x,y+rng.uniform(-5.8,5.8),78,min(rng.uniform(2,40),144-2*abs(x)),rng.uniform(.09,.19),.10,rng.choice(['98623B','794827']))
    for x in (-62,62):box(x,y,78.03,.55,.55,.035,dark)
# Dark leather writing pad with a narrow brass border.
if hd:save('Desk')
box(0,4,78.22,71,47,.36,'291D19')
box(0,4,78.43,69,45,.09,'966D39')
box(0,4,78.50,68.5,44.5,.09,'293937')
save('Pad' if hd else 'SM_CellOakTable')
# Rolled edge and flared metal shade.
box(0,0,40,.85,.85,80,'252828')
for r,h,z,c in [(5,2,79,'353938'),(4,7,15,'423833'),(6,1,12,gold),(17,2,0,'232727')]:
    for k in range(16):
        box(0,(k-7.5)*r/8,z,2*r*math.sqrt(1-((k-7.5)/8)**2),r/8+.02,h,c)
for k in range(32):
    a=math.tau*k/32
    for bot,top,r0,r1,col in [(1,10,17,7,'28423E'),(10,12,7,6,'3E524B'),(-.7,0,17.2,17.2,gold)]:
        start=len(m.verts)//3
        for z,r,t in [(bot,r0,a),(bot,r0,a+math.tau/32),(top,r1,a+math.tau/32),(top,r1,a)]:
            m.verts.extend((r*math.cos(t),r*math.sin(t),z))
        m.indices.extend([start,start+1,start+2,-start-4])
        m.colors.extend(([int(col[j:j+2],16)/255 for j in (0,2,4)]+[1])*4)
        m.uv.extend([0,0,1,0,1,1,0,1])
save('SM_CellPendant')

