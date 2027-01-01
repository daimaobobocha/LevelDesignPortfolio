import json,sys,wave
from pathlib import Path
import numpy as np
folder=Path(sys.argv[sys.argv.index('--')+1]);report=json.loads((folder/'report.json').read_text());assert report['passed'],report.get('error')
with wave.open(str(folder/'ChaseAudio.wav'),'rb') as w:
    assert w.getsampwidth()==2
    rate=w.getframerate();a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64).reshape(-1,w.getnchannels())/32768
def rms(start,end):
    p=a[round(start*rate):round(end*rate)];assert len(p)>0
    return float(np.sqrt(np.mean(p*p)))
levels={name:rms(start+.2,end-.1) for name,(start,end) in report['windows'].items()}
for name in ('warning','patrol','chase'):
    assert levels[name]>.015,('Missing or quiet heartbeat',name,levels)
for name in ('quiet','pause','stopped'):
    if name in levels:assert levels[name]<.0001,('Unexpected audio',name,levels[name])
start,end=report['windows']['chase']
continuity=[rms(t,t+.5) for t in np.arange(start+.3,end-.6,.5)]
assert min(continuity)>.00005,'Unexpected gap in chase loop'
result={'passed':True,'duration':len(a)/rate,'rms_windows':levels,'minimum_half_second_chase_rms':min(continuity),'peak':float(np.max(np.abs(a))),'map':report['map'],'death_case':report['death_case']}
(folder/'audio_analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
