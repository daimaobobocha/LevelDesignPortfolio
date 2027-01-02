"""Project individual polygon corners into CellDetail or the continuous desk grain."""
import painted_mesh as m
def surface(kind):
    start=0
    keys={}
    for end,idx in enumerate(m.indices):
        if idx>=0:continue
        ids=m.indices[start:end]+[-idx-1]
        points=[m.verts[i*3:i*3+3] for i in ids]
        c=''.join('%02X'%round(255*v) for v in m.colors[start*4:start*4+3])
        spans=[max(axis)-min(axis) for axis in zip(*points)]
        a,b=sorted(range(3),key=lambda k:-spans[k])[:2]
        slot={'155858':0,'388680':5,'101617':1,'2C3232':4,'CE974D':2,'B28347':2,'966D39':2,'B7B09B':2,'F4DEAF':3,'D8BD8C':3,'28423E':0,'3E524B':5}.get(c,1)
        key=None
        if kind=='Writer' and c in ('F4DEAF','AA301F') and spans[2]<.001 and points[0][2]<12 and spans[0]<2.1:
            # Drum triangles share the first vertex of each cap.
            cap=ids[0]
            if cap not in keys and points[0][2]>7.6 and abs((points[0][2]-7.66)/1.13-round((points[0][2]-7.66)/1.13))<.01:
                keys[cap]=len(keys)
            key=keys.get(cap)
        for i,p in enumerate(points,start):
            x,y,z=p
            u=(p[a]-min(q[a] for q in points))/(spans[a] or 1)
            v=(p[b]-min(q[b] for q in points))/(spans[b] or 1)
            s=slot%3*512+6+500*(1-u)
            t=1024+slot//3*512+6+500*(v if b!=2 else 1-v)
            metal=[.16,.48,.81,0,.68,.12][slot]
            if kind=='Desk':
                s=1024-2044*x/146 if a==0 else 4+2040*u
                t=512+1020*y/72 if b==1 else 450+60*v
                if a==2:s=500+12*z
                metal=0
            elif kind=='Pad' and c=='293937':
                s=1024-2040*x/68.5
                t=512+1016*(y-4)/44.5
                metal=0
            elif c=='F4E8C9':
                s=1792-504*x/23
                t=1280-504*(z-27.3)/20.5
                metal=0
            elif key is not None:
                cx,cy=m.verts[cap*3:cap*3+2]
                s=1568+64*(key%8)-31*(x-cx+.98)
                t=1568+64*(key//8)+31*(y-cy)
                metal=0
            m.uv[2*i:2*i+2]=[s/2048,1-t/(1024 if kind=='Desk' else 2048)]
            m.colors[4*i:4*i+4]=[metal,0,0,1]
        start=end+1
    if kind=='Writer':assert len(keys)==43,len(keys)
    return 'SM_CellHD'+kind.removeprefix('SM_Cell')
