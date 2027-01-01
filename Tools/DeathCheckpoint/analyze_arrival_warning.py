import sys,json,wave
from pathlib import Path
import numpy as np
folder=Path(sys.argv[sys.argv.index('--')+1]);report=json.loads((folder/'report.json').read_text());assert report['passed']
with wave.open(str(folder/'WarningAudio.wav'),'rb') as w:
    rate=w.getframerate();assert w.getsampwidth()==2
    audio=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64).reshape(-1,w.getnchannels())/32768
def rms(start,end):return float(np.sqrt(np.mean(audio[int(start*rate):int(end*rate)]**2)))
warning=rms(.1,4.8);quiet=rms(5.5,len(audio)/rate-.1);peak=float(np.max(np.abs(audio)))
# Spatial steps measured from the living room (~8 m), below the heartbeat.
assert .001<warning<.01,('Warning outside expected range',warning)
assert quiet<.0001,('Warning continued after spawn',quiet)
assert peak<.99,'Warning clipped'
step_levels=[rms(.05+i*.48,.35+i*.48) for i in range(10)]
assert min(step_levels)>.001 and max(step_levels)<2*min(step_levels),('Missing/uneven footstep',step_levels)
result={'passed':True,'warning_rms':warning,'post_spawn_rms':quiet,'peak':peak,'step_rms':step_levels,'map':report['map']}
(folder/'audio_analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
