"""Partition the measured two-floor map into revealable rooms and door sides.
Uses actual BSP interiors plus explicit zones for open galleries/stairs.
Run after InspectDoors and render_floorplans.py. Requires Pillow and Shapely.
"""
import json, re, runpy, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
m = runpy.run_path(str(ROOT / 'Tools/MapAuthoring/render_floorplans.py'))
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from PIL import Image, ImageDraw

OUT = ROOT / 'Tools/MapAuthoring/Generated/Exploration'
OUT.mkdir(parents=True, exist_ok=True)
project, polys = m['project'], m['polys']
rooms = []
names_file = ROOT / 'Tools/MapAuthoring/room_names.json'
room_names = json.loads(names_file.read_text(encoding='utf-8')) if names_file.exists() else {}

def rectangles(p):
    """Exact orthogonal decomposition; tiny bevels below one world unit are simplified."""
    p = p.simplify(1, preserve_topology=True)
    ys = sorted(set(round(y, 2) for q in polys(p) for r in [q.exterior, *q.interiors] for x,y in r.coords))
    result = []
    for lo,hi in zip(ys, ys[1:]):
        if hi-lo < 1: continue
        for q in polys(p.intersection(box(-10000,lo,10000,hi))):
            x0,y0,x1,y1=q.bounds
            if x1-x0>2 and q.area>20:
                result.append([round(x0,2),round(lo,2),round(x1,2),round(hi,2)])
    return result

def add_room(rid, floor, name, p, anchor, reveal=None):
    name = room_names.get(str(rid), name)
    p=p.buffer(0).simplify(1,preserve_topology=True)
    reveal=(reveal if reveal is not None else p).buffer(23,join_style=2)
    mask=Image.new('L',m['SIZE'],0); d=ImageDraw.Draw(mask)
    for q in polys(reveal):
        d.polygon([project(v) for v in q.exterior.coords],fill=255)
        for ring in q.interiors: d.polygon([project(v) for v in ring.coords],fill=0)
    bounds=mask.getbbox()
    tile=Image.open(ROOT/f'Tools/MapAuthoring/Generated/Floor{floor}.png').convert('RGBA')
    tile.putalpha(mask); tile.crop(bounds).save(OUT/f'Room{rid}.png')
    x0,y0,x1,y1=bounds; ax,ay=project(anchor)
    rooms.append(dict(id=rid,floor=floor,name=name,regions=rectangles(p),
                      offset=[x0*.6,y0*.6],size=[(x1-x0)*.6,(y1-y0)*.6],
                      label_offset=[(ax-x0)*.6-55,(ay-y0)*.6-12],anchor=list(anchor),
                      polygon=[list(q.exterior.coords) for q in polys(p)]))
    return p

def interiors(z):
    closed=unary_union([m['section'](b,z) for b in m['brushes'] if b['type']==1]).buffer(.1,join_style=2)
    return [Polygon(r).simplify(1,preserve_topology=True) for p in polys(closed) for r in p.interiors if Polygon(r).area>18000]

stairs=box(640,-300,1180,0)
first=interiors(340)
for index,entry in enumerate(m['data']['floors'][0]['rooms'][:-1],101):
    seed=Point(entry['x'],entry['y'])
    p=min(first,key=lambda q:q.distance(seed))
    if index==103: p=p.difference(stairs)
    add_room(index,1,entry['name'],p,(entry['x'],entry['y']))
add_room(110,1,'STAIRS',stairs,(910,-150))

second=interiors(640)
for rid,anchor in [(201,(440,1180)),(202,(1470,1180)),(203,(210,600)),(206,(920,-730))]:
    p=min(second,key=lambda q:q.distance(Point(anchor)))
    add_room(rid,2,f'ROOM {rid}',p,anchor)
add_room(204,2,'ROOM 204',box(80,-260,340,300),(210,180))
add_room(205,2,'ROOM 205',box(0,-1160,700,-600),(180,-760))
add_room(207,2,'ROOM 207',box(1140,-860,1960,-600),(1450,-760))
add_room(208,2,'ROOM 208',Polygon([(740,-900),(1140,-900),(1140,-860),(1960,-860),(1960,-1260),(740,-1260)]),(1450,-1060))
# The open gallery includes the visible atrium void, but only walking on its actual
# floor (or arriving at the staircase) discovers it. Looking down from 1F cannot.
west=unary_union([box(-160,-260,40,1460),box(0,-560,370,-260),box(0,-260,80,300)])
gallery=box(410,-560,1960,-300)
atrium=box(380,-260,1960,860)
walking=unary_union([gallery,atrium.intersection(m['csg'](499)).difference(m['csg'](640)),stairs])
add_room(210,2,'GALLERY',walking,(1150,-440),unary_union([gallery,atrium,stairs]))
add_room(211,2,'WEST HALL',west,(-80,400))
add_room(209,2,'BALCONY',unary_union([box(-160,1500,800,1660),box(80,1460,680,1500)]),(400,1560))

def vector(s):
    return [float(v) for v in re.findall(r'[XYZ]=([-\d.]+)',s)]

inspection=(ROOT/'Saved/MapAuthoring/door_inspection.txt').read_text(encoding='utf-8-sig')
doors=[]
for block in inspection.split('\nINSTANCE ')[1:]:
    header=block.splitlines()[0]
    objname=re.search(r'name=(\S+)',header).group(1)
    cls=re.search(r'class=(\S+)',header).group(1)
    comps={}
    for line in block.splitlines():
        match=re.match(r'  COMP (\S+) loc=(.*?) rot=(.*?) bounds=(.*?) extent=(.*)',line)
        if match: comps[match[1]]=dict(location=vector(match[2]),extent=vector(match[5]))
    if 'Cube' not in comps: continue
    c=comps['Cube']; x,y,z=c['location']; ex,ey,_=c['extent']
    normal=(1,0) if ex<ey else (0,1)
    floor=1 if z<490 else 2
    sides=[]
    for sign in [-1,1]:
        probe=Point(x+normal[0]*sign*65,y+normal[1]*sign*65)
        candidates=[(r,unary_union([Polygon(p) for p in r['polygon']])) for r in rooms if r['floor']==floor]
        room,geom=min(candidates,key=lambda pair:pair[1].distance(probe))
        if geom.distance(probe)>35: continue  # Exterior/unmapped side stays hidden.
        rule=2 if 'OneSide' in cls else 1 if 'WithKey' in cls else 0
        trigger=comps.get('colide4' if rule==2 else 'colide3')
        allowed=True
        if trigger:
            axis=0 if normal[0] else 1
            delta=(trigger['location'][axis]-c['location'][axis])*sign
            if rule==2: allowed=delta>0
            else: allowed=delta+trigger['extent'][axis]>=40
        # One marker just inside each room; orientation follows the door panel.
        px,py=project((x+normal[0]*sign*22,y+normal[1]*sign*22))
        size=[4,24] if normal[0] else [24,4]
        sides.append(dict(room=room['id'],allowed=allowed,offset=[px*.6-size[0]/2,py*.6-size[1]/2],size=size,sign=sign))
    doors.append(dict(name=objname,label=header.split(' name=')[0],cls=cls,floor=floor,location=[x,y,z],rule=rule,sides=sides))

for floor in [1,2]:
    im=Image.new('RGBA',m['SIZE'],(8,12,16,255)); d=ImageDraw.Draw(im)
    for r in [r for r in rooms if r['floor']==floor]:
        col=((r['id']*57)%150+60,(r['id']*91)%150+60,(r['id']*121)%150+60,255)
        for p in r['polygon']: d.polygon([project(v) for v in p],fill=col,outline='white')
        d.text(project(r['anchor']),str(r['id']),fill='black')
    for door in [d for d in doors if d['floor']==floor]:
        for side in door['sides']:
            x,y=[v/.6 for v in side['offset']]; w,h=[v/.6 for v in side['size']]
            d.rectangle((x,y,x+w,y+h),fill='lime' if side['allowed'] and door['rule']!=1 else 'red')
    im.save(OUT/f'Zones{floor}.png')

payload=dict(projection=m['PROJECTION'],rooms=rooms,doors=doors)
(OUT/'exploration_layout.json').write_text(json.dumps(payload,indent=2),encoding='utf-8')
print('Rooms:',len(rooms),'Doors:',len(doors),'Door sides:',sum(len(d['sides']) for d in doors))
for r in rooms: print(r['id'],r['name'],'regions=',len(r['regions']))
for d in doors: print(d['label'],[(s['room'],s['allowed']) for s in d['sides']])
