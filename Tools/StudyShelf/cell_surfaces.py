"""Offline PBR surfaces. RGB albedo, alpha roughness, tangent normals."""
from pathlib import Path
import tempfile, math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
out=Path(tempfile.gettempdir())/'RE01Basement'
out.mkdir(exist_ok=True)
rng=np.random.default_rng(576)
W,H=2048,1024
y,x=np.mgrid[:H,:W].astype('f')
def noise(w,h):
    return np.asarray(Image.fromarray(rng.standard_normal((h,w),dtype='f')).resize((W,H),Image.Resampling.BICUBIC))
def clip(v):return np.clip(v,0,1)
def byte(v):return np.clip(v,0,255).astype('uint8')
def color(rgb,v):return np.array(rgb,dtype='f')*v[:,:,None]
def mix(a,b,k):return a+(b-a)*clip(k)[:,:,None]
def scratches(count):
    im=Image.new('L',(W,H))
    d=ImageDraw.Draw(im)
    for i in range(count):
        a,b=rng.uniform([0,0],[W,H])
        t=rng.normal(0,.52)
        l=rng.exponential(38)
        d.line((a,b,a+l*math.cos(t),b+l*math.sin(t)),int(rng.uniform(40,255)),1+(i%17==0))
    return np.asarray(im,dtype='f')/255
def save(name,rgb,height,rough):
    dy,dx=np.gradient(height)
    scale=127/np.sqrt(1+dx*dx+dy*dy)
    normal=np.stack([128-dx*scale,128+dy*scale,128+scale],axis=-1)
    Image.fromarray(byte(normal)).save(out/('T_'+name+'_N.png'))
    Image.fromarray(byte(np.dstack([rgb,rough*255]))).save(out/('T_'+name+'.png'))
def walnut():
    # Wavy growth rings, open pores and six independently sawn boards.
    f=noise(W,H)
    wave=y+noise(5,13)*12+noise(14,26)*2+noise(68,148)*.7+f*.26
    for cx,cy,r in [(290,525,48),(1680,845,64),(1380,263,35),(455,115,46)]:
        d=((x-cx)/2.4)**2+(y-cy)**2
        wave+=32*np.exp(-d/r**2)*np.tanh((y-cy)/6)
    phase=wave*.68+noise(7,100)*1.3
    rings=(.5+.5*np.sin(phase))**6
    pore=clip(noise(200,920)-1.1)
    board=np.minimum(5,(y*6/H).astype(int))
    tone=np.array([.94,1.09,.95,1.02,.89,1.06],dtype='f')[board]
    grain=tone+.098*noise(5,54)+.044*noise(54,550)+.039*f-.17*rings-.24*pore+.07*np.sin(wave*.12)
    edge=np.minimum.reduce([x,W-x,np.minimum(y%(H/6),H/6-y%(H/6))])
    pits=noise(94,82)+.7*noise(312,178)+.3*f
    wear=clip((pits-1.4)*1.6+(6-edge)*.42)
    chips=clip((pits+noise(23,19)*.6-2.95)*3)
    lines=scratches(1030)*clip(.65+f*.31)
    rub=clip(noise(12,8)*.34+noise(70,90)*.16-.19)
    varnish=clip(.72*wear+chips+lines+rub*.47)
    rgb=mix(color([91,55,39],grain),color([173,122,77],grain),varnish)
    rgb*=clip(.48+edge*.32)[:,:,None]
    h=grain*.64-pore*.28-lines*.62-chips*1.3-wear*.48+np.minimum(edge,3)*.24
    save('CellWalnut',rgb,h,.41+.27*varnish+.047*f+.07*noise(13,14))
def hardware():
    f=noise(W,H)
    patch=noise(14,11)*.44+noise(72,56)*.27+noise(380,260)*.16
    scuff=scratches(640)
    edge=np.minimum.reduce([x,W-x,y,H-y])
    stitch=(abs(edge-37)<1.6)*(np.cos((x+y)*.38)>.03)
    leather=1+patch*.14+f*.064+noise(600,340)*.065+scuff*.28
    rgb=color([47,59,50],leather)
    rgb[stitch]=[150,116,73]
    heights=.17*noise(630,330)+.06*f-.24*scuff+.24*stitch
    rough=.57+.08*patch+.06*f
    # Bottom atlas: six swatches, paper and individual key legends.
    sw=np.zeros_like(rgb)
    sh=.043*f-.36*scuff
    sr=.36+.07*f+.15*patch
    for i,c in enumerate([(25,86,78),(29,31,30),(164,113,58),(213,190,144),(49,55,54),(64,119,104)]):
        a=(i//3)*512;b=(i%3)*512
        sl=np.s_[a:a+512,b:b+512]
        dist=np.minimum.reduce([x%512,511-x%512,y%512,511-y%512])
        distress=clip((noise(88,85)+.45*f+patch-2.36)*2+scuff*.7+clip(1-dist/16)*1.4)
        coat=color(c,1+.085*patch+.048*f)
        worn=color(([148,118,83] if i!=3 else [130,99,62]),1+.23*patch)
        sw[sl]=mix(coat,worn,distress)[sl]
        sh[sl]-=.48*distress[sl]
        sr[sl]+=.26*distress[sl]
    sw[:512,1536:]=color([225,208,173],1+.037*patch+.024*f)[:512,1536:]
    sr[:512,1536:]=.82
    img=Image.fromarray(byte(sw))
    d=ImageDraw.Draw(img)
    selected=Image.fromarray(byte(sw[:512,1536:]))
    red=ImageDraw.Draw(selected)
    # 504px of the paper swatch span 20.5cm. Keep the bottom clear of the platen.
    font=ImageFont.truetype('cour.ttf',25)
    for label,row in [('RE01',151),('Start Game',213),('Quit Game',260)]:
        d.text((1536+86,row),label,font=font,anchor='lm',fill=(34,25,21))
        if label!='RE01':
            for xpos,part in [(71,'['),(86,label),(86+round(font.getlength(label)),']')]:
                red.text((xpos,row),part,font=font,anchor='lm',fill=(119,7,5))
    selected.save(out/'T_CellSelected.png')
    d.line((1580,22,1580,490),(164,77,58),2)
    font=ImageFont.truetype('courbd.ttf',35)
    for j,ch in enumerate('.,MNBVCXZ?\';LKJHGFDSA' + '=-POIUYTREWQ' + '0987654321'):
        cx,cy=1568+j%8*64,544+j//8*64
        d.ellipse((cx-31,cy-31,cx+31,cy+31),fill=(159,54,32) if j==0 else (219,196,149),outline=(102,77,46),width=3)
        d.text((cx,cy),ch,font=font,anchor='mm',fill=(37,26,19))
    save('CellDetail',np.vstack([rgb,np.asarray(img)]),np.vstack([heights,sh]),np.vstack([rough,sr]))
if __name__=='__main__':
    walnut()
    hardware()
