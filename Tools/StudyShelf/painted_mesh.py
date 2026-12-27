"""Box geometry and vertex-painted FBX export, in cm."""

import math

verts,indices,colors,uv=[],[],[],[]
def box(x,y,z,w,d,h,c,angle=0):
    first=len(verts)//3
    a=math.radians(angle)
    rgb=[int(c[i:i+2],16)/255 for i in (0,2,4)]
    for i in range(8):
        dx=(i%2-.5)*w
        dz=((i>>2)-.5)*h
        verts.extend((x+dx*math.cos(a)+dz*math.sin(a),y+((i>>1)%2-.5)*d,z+dz*math.cos(a)-dx*math.sin(a)))
    for face in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(3,2,6,7),(2,0,4,6),(1,3,7,5)]:
        indices.extend(first+i for i in face)
        indices[-1]=-indices[-1]-1
        colors.extend((rgb+[1])*4)
        uv.extend([0,0,1,0,1,1,0,1])
def array(name,values):
    return name+': *'+str(len(values))+' {\n a: '+','.join(str(round(v,5)) for v in values)+'\n }\n'
def layer(kind,field,data):
    return 'LayerElement'+kind+''': 0 {
 Version: 101
 Name: "Paint"
 MappingInformationType: "ByPolygonVertex"
 ReferenceInformationType: "Direct"
 '''+array(field,data)+'}\n'
def export(path):
    fbx='''; FBX 7.4.0 project file
FBXHeaderExtension: {
 FBXHeaderVersion: 1003
 FBXVersion: 7400
}
GlobalSettings: {
 Version: 1000
 Properties70: {
 P: "UpAxis", "int", "Integer", "",2
 P: "UpAxisSign", "int", "Integer", "",1
 P: "FrontAxis", "int", "Integer", "",1
 P: "FrontAxisSign", "int", "Integer", "",-1
 P: "CoordAxis", "int", "Integer", "",0
 P: "CoordAxisSign", "int", "Integer", "",1
 P: "UnitScaleFactor", "double", "Number", "",1
 }
}
Documents: {
 Count: 1
 Document: 100, "Scene", "Scene" {
 RootNode: 0
 }
}
References: {
}
Definitions: {
 Version: 100
 Count: 3
 ObjectType: "GlobalSettings" {
 Count: 1
 }
 ObjectType: "Model" {
 Count: 1
 }
 ObjectType: "Geometry" {
 Count: 1
 }
}
Objects: {
 Geometry: 101, "Geometry::Shelf", "Mesh" {
 GeometryVersion: 124
'''+array('Vertices',verts)+array('PolygonVertexIndex',indices)+layer('Color','Colors',colors)+layer('UV','UV',uv)+'''
 Layer: 0 {
 Version: 100
 LayerElement: {
 Type: "LayerElementColor"
 TypedIndex: 0
 }
 LayerElement: {
 Type: "LayerElementUV"
 TypedIndex: 0
 }
 }
 }
 Model: 102, "Model::Shelf", "Mesh" {
 Version: 232
 Shading: T
 Culling: "CullingOff"
 }
}
Connections: {
 C: "OO",101,102
 C: "OO",102,0
}
'''
    path.write_text(fbx,encoding='ascii')
