"""Build both halves of the 210 x 105 cm study desk. FBX +Y faces the chair."""
from pathlib import Path
import tempfile
import painted_mesh as mesh

stage=Path(tempfile.gettempdir())/'RE01SquareOffice'
stage.mkdir(exist_ok=True)
box=mesh.box
wood,edge,dark,brass='663B28','90593A','321F19','BD944F'

# Crown, shadow line, bullnose and a flush writing inset.
for z,size,h,color in [(1,202,2,wood),(2.5,205,1,dark),(3.6,207,1.2,edge),
                       (6.5,210,4.6,wood),(8.4,210.1,.22,brass),(9.3,209,1,edge)]:
    box(0,0,z,size,size/2,h,color)
box(0,0,9.87,208,104,.14,'805035')
box(0,3,9.95,163,89,.02,dark)
box(0,3,9.97,161,87,.02,'223835')
for side in (-1,1):
    box(0,3+41.5*side,9.99,157,.26,.02,brass)
    box(78.5*side,3,9.99,.26,83,.02,brass)
mesh.export(stage/'SM_OfficeDeskTop.fbx')
for data in (mesh.verts,mesh.colors,mesh.indices,mesh.uv):data.clear()

def drawer(x,z,width,height):
    box(x,95,z,width,3,height,wood)
    box(x,96.8,z,width-4,.8,height-3.5,edge)
    box(x,97.3,z,width-5,.5,height-4.5,'70422A')
    for side in (-1,1):
        box(x+side*6,98,z,2.4,1,3,brass)
        box(x+side*6,99,z,1.3,2,1.3,dark)
    box(x,100,z,13.6,1.4,1.5,brass)

# Two banks of drawers, panelled sides, inset plinths and an open knee well.
for side in (-1,1):
    x=side*72
    box(x,0,3,49,182,6,dark)
    box(x,0,7,55,193,2,edge)
    box(x,0,9,54,191,2,wood)
    box(x,-1,45,52,189,70,dark)
    for s in (-1,1):
        box(x+s*24.5,0,45,3,193,70,wood)
        box(x+s*24.5,96,45,3,2,70,edge)
    for y in (-47,47):
        box(x+side*26,y,45,1,85,60,edge)
        box(x+side*26.55,y,45,.5,83,58,wood)
    for z,h in [(24,26),(49,22),(70,18)]:drawer(x,z,45,h)
    box(x,-96,45,45,2,63,wood)
box(0,0,73,92,187,14,dark)
drawer(0,73,90,12)
box(0,-91,49,94,5,34,wood)
box(0,-94,49,85,1,26,edge)
box(0,-95,49,82,1,23,wood)
# Reduce cabinet depth while retaining full-size pulls and drawer faces.
for i in range(1,len(mesh.verts),3):
    y=mesh.verts[i]
    mesh.verts[i]=y*.48 if y<=93.5 else y-93.5*.52
mesh.export(stage/'SM_OfficeDeskBase.fbx')
