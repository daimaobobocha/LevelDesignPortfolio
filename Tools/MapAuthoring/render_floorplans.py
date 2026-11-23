"""Render measured BSP sections, not a schematic approximation. Run after -run=MapBlueprintAuthoring."""
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'Saved/MapAuthoring/python_libs'))
from shapely.geometry import LineString, Polygon, box
from shapely.ops import polygonize, unary_union
from PIL import Image, ImageDraw

brushes = json.loads((ROOT/'Saved/MapAuthoring/brush_geometry.json').read_text(encoding='utf-8-sig'))
def section(brush, z):
    segments = []
    for face in brush['polygons']:
        points = []
        for a,b in zip(face, face[1:]+face[:1]):
            if (a[2] < z <= b[2]) or (b[2] < z <= a[2]):
                t = (z-a[2])/(b[2]-a[2])
                p = (round(a[0]+t*(b[0]-a[0]), 3), round(a[1]+t*(b[1]-a[1]), 3))
                if p not in points: points.append(p)
        if len(points) == 2 and points[0] != points[1]: segments.append(LineString(points))
    return unary_union(list(polygonize(unary_union(segments)))) if segments else Polygon()

def csg(z):
    result = Polygon()
    for b in brushes:
        if b['type'] not in (1,2): continue
        p = section(b,z)
        if not p.is_empty:
            result = result.union(p) if b['type']==1 else result.difference(p)
    return result.buffer(0)

# Top-down view with world +Y up: world +X must point LEFT in UE's
# left-handed world. +X right / +Y up was a reflected view from below.
# This is the UE XY top view rotated 90 degrees, without a reflection.
BOUNDS = [-650, -1450, 2250, 1800]
SIZE = (1160,1300)
SCALE = SIZE[0]/(BOUNDS[2]-BOUNDS[0])
PROJECTION = 'top_down_y_up_x_left'
def project(p): return ((BOUNDS[2]-p[0])*SCALE, (BOUNDS[3]-p[1])*SCALE)
def polys(g):
    if g.geom_type == 'Polygon': return [g]
    return [p for p in getattr(g,'geoms',[]) if p.geom_type=='Polygon']
out = ROOT/'Tools/MapAuthoring/Generated'
out.mkdir(parents=True,exist_ok=True)
data = dict(bounds=BOUNDS,size=SIZE,projection=PROJECTION,floor_split_z=490, floors=[])
for floor,z in [(1,340),(2,640)]:
    walls = csg(z)
    # A slice above door lintels gives enclosed regions useful for provisional labels.
    headers = unary_union([section(b,z) for b in brushes if b['type']==1]).buffer(0.1)
    image = Image.new('RGBA',SIZE,(17,25,32,255))
    draw = ImageDraw.Draw(image)
    for x in range(-650,2251,250):
        draw.line([project((x,BOUNDS[1])),project((x,BOUNDS[3]))], fill=(29,40,49,255))
    for y in range(-1450,1801,250):
        draw.line([project((BOUNDS[0],y)),project((BOUNDS[2],y))], fill=(29,40,49,255))
    # Paint the footprint, then the actual wall section with preserved door openings.
    for p in polys(csg(199 if floor==1 else 499)):
        draw.polygon([project(v) for v in p.exterior.coords], fill=(28,43,52,255))
        for ring in p.interiors: draw.polygon([project(v) for v in ring.coords],fill=(17,25,32,255))
    for p in polys(walls):
        if p.area < 300: continue
        draw.polygon([project(v) for v in p.exterior.coords],fill=(194,208,213,255))
        for ring in p.interiors: draw.polygon([project(v) for v in ring.coords],fill=(28,43,52,255))
    # The main existing stair rises from Z=199 to Z=487. Show its footprint on both floors.
    for x in range(640,1181,60):
        draw.line([project((x,-300)),project((x,0))],fill=(102,131,144,255),width=2)
    draw.line([project(v) for v in [(640,-300),(1180,-300),(1180,0),(640,0),(640,-300)]],fill=(102,131,144,255),width=2)
    image.save(out/f'Floor{floor}.png')
    rooms=[]
    # Enclosed voids at header height are candidates; labels stay editable UMG text.
    for p in polys(headers):
        for ring in p.interiors:
            room=Polygon(ring)
            if room.area>18000 and box(*BOUNDS).contains(room.representative_point()):
                anchor=room.representative_point()
                rooms.append(dict(x=anchor.x,y=anchor.y,area=room.area))
    rooms.sort(key=lambda r:(-round(r['y']/300),r['x']))
    if floor==2:
        # Open galleries do not form closed polygons. Explicit anchors also label these spaces.
        rooms=[dict(x=x,y=y,area=0,name=n) for x,y,n in [
            (440,1180,'ROOM 201'),(1470,1180,'ROOM 202'),(210,600,'ROOM 203'),
            (-80,400,'GALLERY'),(210,180,'ROOM 204'),(1170,300,'OPEN TO BELOW'),
            (180,-760,'ROOM 205'),(920,-730,'ROOM 206'),(1450,-760,'ROOM 207'),
            (1450,-1060,'ROOM 208'),(1150,-440,'GALLERY')]]
    else:
        for i,r in enumerate(rooms,1): r['name']=f'ROOM {100+i}'
    rooms.append(dict(x=910,y=-150,area=0,name='STAIRS'))
    data['floors'].append(dict(floor=floor,cut_z=z,rooms=rooms))
    print(f'Floor {floor}: section bounds={walls.bounds}, area={walls.area:.0f}; {len(rooms)} candidate rooms')
(out/'map_layout.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
