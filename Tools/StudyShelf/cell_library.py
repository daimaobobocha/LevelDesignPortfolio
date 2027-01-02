"""Build desk books and pinned survey papers in the desk's local cm frame."""
import math, random, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import painted_mesh as m

out = Path(tempfile.gettempdir()) / 'RE01Basement'
out.mkdir(exist_ok=True)
rng = random.Random(79)
atlas = Image.new('RGB', (2048,2048), '#b79b67')
tiles = {}

def tile(key, rect, paper):
    global im,d
    x,y,w,h=rect
    tiles[key]=rect
    im=Image.new('RGB',(w,h),paper)
    d=ImageDraw.Draw(im)

def finish(key):
    atlas.paste(im,tiles[key][:2])

def label(x,y,text,size,color,font='georgia'):
    d.text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',size),fill=color,anchor='mm')

ink='#473928'
red='#922d1b'
tile('map',(0,0,1536,1024),'#c6b281')
for i in range(75):
    x,y=rng.randrange(1536),rng.randrange(1024)
    r=rng.randrange(20,145)
    d.ellipse((x-r,y-r,x+r,y+r),fill=rng.choice(['#ada875','#b4aa76','#bfb17f']))
# Survey contours, river, streets and the mill district.
for cx,cy in [(258,255),(1124,765),(1310,198),(280,890)]:
    for radius in range(24,375,15):
        points=[]
        for a in np.linspace(0,math.tau,145):
            r=radius*(1+.17*math.sin(3*a+radius*.003)+.08*math.cos(7*a))
            points.append((cx+1.3*r*math.cos(a),cy+.75*r*math.sin(a)))
        d.line(points,'#998555',2)
river=[(740+145*math.sin(y*.008)+60*math.cos(y*.015),y) for y in range(-20,1050,3)]
for w,c in [(48,'#486963'),(42,'#769591')]:d.line(river,c,w)
for x in range(0,1536,96):d.line((x,0,x,1024),'#917c59',1)
for y in range(0,1024,96):d.line((0,y,1536,y),'#917c59',1)
for x,y in [(450,390),(905,134),(776,616)]:
    for i in range(7):
        for j in range(6):
            a,b=x+i*36+j*6,y+j*32-i*7
            if rng.random()<.8:d.rectangle((a,b,a+rng.randrange(12,29),b+19),'#695c44')
for route in [[(0,720),(303,607),(590,540),(856,280),(1100,221),(1536,305)],[(360,0),(397,320),(590,540),(820,692),(980,1024)],[(0,380),(280,475),(597,395),(949,574),(1260,534),(1536,722)]]:
    for width,col in [(16,ink),(11,'#ebd495')]:d.line(route,col,width)
for x,y,t in [(305,254,'NORTH RIDGE'),(493,632,'MILL ROAD'),(1113,370,'EAST BANK'),(1138,825,'QUARRY')]:
    label(x,y,t,29,ink,'timesbd')
for x,y,r in [(590,530,77),(1022,218,87),(315,690,42)]:
    d.ellipse((x-r,y-r*.76,x+r,y+r*.76),outline=red,width=10)
    d.line((x-14,y-16,x+15,y+17),red,7)
    d.line((x+15,y-16,x-14,y+17),red,7)
d.line([(314,690),(410,650),(582,531),(753,440),(942,243),(1022,218)],red,7)
d.rectangle((54,810,523,967),'#dbc28f',ink,5)
label(290,864,'RIVER VALLEY',49,ink,'timesbd')
label(290,929,'S U R V E Y    /    1 : 25 000',26,ink)
for inset in [17,26]:d.rectangle((inset,inset,1535-inset,1023-inset),outline=ink,width=4)
for x in (384,768,1152):
    d.line((x,0,x,1024),'#8e7955',5)
    d.line((x+5,0,x+5,1024),'#ebd8ab',4)
d.line((0,512,1536,512),'#8e7955',4)
finish('map')
for i,(color,lines) in enumerate([('#e5c076',['Check gate','before dark','  7 : 30']),('#d6c9a6',['West wing','2nd floor','No. 14']),('#c09c67',['Mill Rd.','Friday','  18 : 00']),('#d8bf83',['Supplies','oil, matches','batteries'])]):
    tile('note'+str(i),(1536,i*400,512,400),color)
    for y in range(146,390,78):d.line((30,y,483,y),'#9c8664',2)
    for j,s in enumerate(lines):label(255,113+j*78,s,55,ink,'segoesc')
    d.line((121,304,379,298),red,5)
    finish('note'+str(i))
for i,(color,title) in enumerate([('#54231e','ARCHIVES'),('#283e3b','BOTANY'),('#805235','FIELD NOTES'),('#243241','ATLAS'),('#71352a','JOURNAL')]):
    tile(i,(i*300,1024,300,450),color)
    for a in (15,21,34):d.rectangle((a,a,299-a,449-a),outline='#ba9150',width=2)
    label(150,132,title,25,'#e2bb74','timesbd')
    label(150,182,'—  •  —',24,'#c79b56')
    for r in (32,39):d.ellipse((150-r,260-r,150+r,260+r),outline='#b68a49',width=2)
    label(150,260,'✦',37,'#cfab6b','seguisym')
    label(150,372,'M C M X X I',15,'#d0a660')
    finish(i)
    tile('cloth'+str(i),(i*300,1480,300,120),color)
    finish('cloth'+str(i))
tile('pages',(0,1610,800,400),'#c8ab78')
for y in range(0,400,3):d.line((0,y,800,y),rng.choice(['#e2c996','#927452','#b29668']),2)
finish('pages')
for i,col in enumerate(['#b58a46','#78201a','#423023','#e4d1a5']):
    tile('pin'+str(i),(850+i*280,1620,260,260),col)
    finish('pin'+str(i))
noise=np.random.default_rng(17)
grain=noise.normal(0,7,(2048,2048))
for w,amt in [(12,9),(90,5),(540,4)]:
    grain+=np.asarray(Image.fromarray(noise.normal(0,amt,(w,w)).astype('f')).resize(atlas.size,Image.Resampling.BICUBIC))
rgb=np.asarray(atlas)+grain[:,:,None]
Image.fromarray(np.clip(np.dstack((rgb,193+grain)),0,255).astype('uint8')).save(out/'T_CellLibrary.png')
dy,dx=np.gradient(grain*.48)
Image.fromarray(np.clip(np.stack((128-dx,128+dy,254+dx*0),axis=2),0,255).astype('uint8')).save(out/'T_CellLibrary_N.png')

def block(key,x,y,z,w,h,t,face=None,print_key=None):
    m.box(x,y,z,w,h,t,'FFFFFF')
    for k in range(6):
        a,b,p,q=tiles[print_key if k==face else key]
        for j,(s,v) in enumerate([(1,1),(0,1),(0,0),(1,0)]):
            if k==1:v=1-v
            if k==3:s=1-s
            n=len(m.uv)-48+8*k+2*j
            m.uv[n:n+2]=[(a+6+(p-12)*s)/2048,1-(b+6+(q-12)*v)/2048]

def transform(start,x,y,z,angle,wall=False):
    a=math.radians(angle)
    for n in range(start,len(m.verts),3):
        i,j,k=m.verts[n:n+3]
        if wall:j,k=k,j
        i,j=i*math.cos(a)-j*math.sin(a),i*math.sin(a)+j*math.cos(a)
        if wall:j,k=k,j
        m.verts[n:n+3]=[x+i,y+j,z+k]

def book(i,x,y,z,w,h,t,angle):
    start=len(m.verts)
    c='cloth'+str(i)
    block('pages',0,0,t/2,w-.58,h-.7,t-.4)
    block(c,0,0,.11,w,h,.22)
    block(c,0,0,t-.11,w,h,.22,1,i)
    block(c,w/2-.23,0,t/2,.55,h,t)
    for a in [-.42,-.35,.32,.42]:
        block('pin0',w/2-.21,h*a,t/2,.64,.19,t+.025)
    block('pin1',-w*.21,h*.51,.36,.86,2.6,.06)
    transform(start,x,y,z,angle)

book(0,48,-11,0,21,29,4.5,-9)
book(1,47,-10,4.5,18,25,3.7,7)
book(2,49,-9,8.2,13,19,2.2,-16)
book(3,-59,-5,0,18,25,4.1,11)
book(4,-58,-4,4.1,14,19,2.4,-13)
def save(name):
    m.export(out/('SM_Cell'+name+'.fbx'))
    for data in [m.verts,m.indices,m.colors,m.uv]:data.clear()
save('Books')
book(2,0,0,0,11,15,1.65,0)
save('PocketBook')
def sheet(key,x,z,w,h,angle,depth):
    start=len(m.verts)
    block('pin3',0,0,0,w,.09,h,3,key)
    for px in ([-w/2+2,w/2-2] if key=='map' else [0]):
        for pz in ([h/2-2,-h/2+2] if key=='map' else [h/2-1]):
            block('pin2',px,.18,pz,.36,.32,.36)
            block('pin1',px,.43,pz,.83,.42,.83)
            block('pin0',px,.66,pz+.1,.28,.05,.2)
    transform(start,x,depth,z,angle,True)
sheet('map',54,90,84,56,-3,.18)
for i,(x,z,w,h,a) in enumerate([(10,96,16,13,9),(1,81,13,15,-6),(-41,94,17,14,-9),(-59,83,14,12,6)]):
    sheet('note'+str(i),x,z,w,h,a,.38)
save('Survey')
