"""Check actual UE mixer capture and export a short external listening preview."""
import sys,json,wave
from pathlib import Path
import numpy as np
folder=Path(sys.argv[sys.argv.index('--')+1]);report=json.loads((folder/'recording.json').read_text());assert report['passed']
with wave.open(str(folder/'EnemyFootsteps.wav'),'rb') as w:
    rate=w.getframerate();channels=w.getnchannels();width=w.getsampwidth();assert width==2
    data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,channels).astype(float)/32768
def rms(a,b):
    x=data[max(0,int(a*rate)):min(len(data),int(b*rate))]
    return float(np.sqrt(np.mean(x*x))) if len(x) else 0.
overall=rms(0,len(data)/rate);assert overall>.0001,'Silent audio capture'
pause=report['pause_audio_seconds'];pause_rms=rms(pause[0]+.2,pause[1]-.1)
tail_rms=rms(len(data)/rate-.5,len(data)/rate)
if report.get('audio_scope')=='enemy_footstep_submix':assert tail_rms<.0001,'Enemy footstep audio continued after despawn'
assert pause_rms<.0001,'Pause did not silence mixer'
summary={'duration':len(data)/rate,'steps':len(report['footsteps']),'rms':overall,'pause_rms':pause_rms,'post_despawn_rms':tail_rms,'passed':True,
         'scope':report.get('audio_scope','master')}
(folder/'audio_analysis.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
clip=data[:int(10*rate)]
with wave.open(str(folder/'Footsteps_Preview.wav'),'wb') as w:
    w.setnchannels(channels);w.setsampwidth(width);w.setframerate(rate);w.writeframes((clip*32767).astype('<i2').tobytes())
