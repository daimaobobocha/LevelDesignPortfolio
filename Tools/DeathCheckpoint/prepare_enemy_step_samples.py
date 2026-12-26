"""Extract individual steps from the existing exported Enemy_walk recording."""
import wave,json,sys
from pathlib import Path
import numpy as np
source=Path(sys.argv[sys.argv.index('--')+1])
with wave.open(str(source),'rb') as w:
    rate=w.getframerate();channels=w.getnchannels();assert w.getsampwidth()==2
    raw=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,channels).astype(float)/32768
mono=raw.mean(axis=1);block=int(rate*.01)
rms=np.array([np.sqrt(np.mean(mono[i:i+block]**2)) for i in range(0,len(mono),block)])
peaks=[]
for i in np.argsort(rms)[::-1]:
    if all(abs(i-j)>35 for j in peaks):peaks.append(int(i))
    if len(peaks)>=12:break
print(json.dumps({'rate':rate,'duration':len(mono)/rate,'rms_max':rms.max(),'peaks':[(i*.01,float(rms[i])) for i in sorted(peaks)]}))
for name,start,end in [('S_EnemyStepLeft',.09,.35),('S_EnemyStepRight',1.07,1.36)]:
    clip=mono[int(start*rate):int(end*rate)].copy()
    clip*=.70/max(np.max(np.abs(clip)),.01)
    fade_in=int(.003*rate);fade_out=int(.03*rate)
    clip[:fade_in]*=np.linspace(0,1,fade_in);clip[-fade_out:]*=np.linspace(1,0,fade_out)
    target=source.parent/(name+'.wav')
    with wave.open(str(target),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes((clip*32767).astype('<i2').tobytes())
    print('STEP_SAMPLE '+str(target))
