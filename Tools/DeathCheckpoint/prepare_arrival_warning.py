"""Arrange existing user-project footsteps into a clear five-second warning."""
import wave,json
from pathlib import Path
import numpy as np
src=Path('C:/Users/Administrator/AppData/Local/Temp/RE01_EnemyFootstepAudit_jbams4mu')
out=Path('C:/Users/Administrator/AppData/Local/Temp/RE01_ArrivalWarningSources');out.mkdir(exist_ok=True)
steps=[]
for name in ('S_EnemyStepLeft.wav','S_EnemyStepRight.wav'):
    with wave.open(str(src/name),'rb') as w:
        rate=w.getframerate();assert w.getsampwidth()==2
        a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64).reshape(-1,w.getnchannels()).mean(axis=1)/32768
    steps.append(a)
mix=np.zeros(rate*5)
for i,t in enumerate(np.arange(.05,4.8,.48)):
    a=steps[i%2]*(.78+.22*i/9);start=round(t*rate);mix[start:start+len(a)]+=a
mix*=.85/max(abs(mix))
with wave.open(str(out/'S_EnemyArrivalWarning.wav'),'wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes((mix*32767).astype('<i2').tobytes())
(out/'source.json').write_text(json.dumps({'sources':[str(src/n) for n in ('S_EnemyStepLeft.wav','S_EnemyStepRight.wav')],'duration':5,'steps':10,'peak':float(max(abs(mix))),'rms':float(np.sqrt(np.mean(mix**2)))},indent=2))
print(out)
