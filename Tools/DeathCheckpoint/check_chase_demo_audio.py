"""Verify chase signal is present in the real master capture and decoded MP4."""
import json,sys,wave
from pathlib import Path
import numpy as np
import aud
folder=Path(sys.argv[sys.argv.index('--')+1]);data=json.loads((folder/'recording.json').read_text());assert data['passed']
def read(name):
    with wave.open(str(folder/name),'rb') as w:
        rate=w.getframerate();assert w.getsampwidth()==2
        a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64).reshape(-1,w.getnchannels())/32768
    return rate,a
rate,chase=read('ChaseAudio.wav');mr,master=read('GameplayAudio.wav');assert mr==rate
def rms(a,start,end):return float(np.sqrt(np.mean(a[int(start*rate):int(end*rate)]**2)))
active=[s for s in data['samples'] if s['chase_audio']]
start=active[0]['seconds']+.5;end=active[-1]['seconds']-.3
cr=rms(chase,start,end);master_rms=rms(master,start,end)
assert cr>.012,('Chase cue still too quiet',cr)
assert rms(chase,.2,1.4)<.0001
assert rms(chase,end+1.4,len(chase)/rate-.1)<.0001
# Downsample to check correlation under small capture-buffer offset.
x=chase[int(start*rate):int(end*rate)].mean(axis=1)[::32]
y=master[int(start*rate):int(end*rate)].mean(axis=1)[::32]
correlations=[]
for lag in range(-150,151):
    if lag<0:a,b=x[-lag:],y[:len(y)+lag]
    elif lag>0:a,b=x[:-lag],y[lag:]
    else:a,b=x,y
    n=min(len(a),len(b));correlations.append(float(np.corrcoef(a[:n],b[:n])[0,1]))
correlation=max(correlations);assert correlation>.5,('Chase signal missing from master',correlation)
decoded=aud.Sound(str(folder/data['video_name'])).data().astype(np.float64)
peak=float(np.max(np.abs(decoded)));assert peak<.999,'Encoded audio clipping'
alive=[s for s in data['samples'] if s['enemy_alive']]
dead=next(s for s in data['samples'] if not s['enemy_alive'])
timeout=dead['game_time']-alive[-1]['last_seen'];assert 9.95<=timeout<=10.6,timeout
summary={'passed':True,'chase_rms':cr,'master_rms_during_chase':master_rms,'chase_master_correlation':correlation,
    'encoded_peak':peak,'encoded_rms':float(np.sqrt(np.mean(decoded**2))),
    'lost_sight_seconds':timeout,'chase_active_seconds':active[-1]['seconds']-active[0]['seconds'],
    'volume_gain_db_over_previous':float(20*np.log10(1/.18))}
if data.get('warning_demo'):
    wr,warning=read('WarningAudio.wav');assert wr==rate
    warning_level=rms(warning,.15,4.8);assert warning_level>.015
    warning_quiet=rms(warning,5.5,len(warning)/rate-.1);assert warning_quiet<.0001
    a=warning[int(.3*rate):int(4.5*rate)].mean(axis=1)[::32]
    b=master[int(.3*rate):int(4.5*rate)].mean(axis=1)[::32]
    correlations=[]
    for lag in range(-150,151):
        x,y=(a[-lag:],b[:len(b)+lag]) if lag<0 else ((a[:-lag],b[lag:]) if lag else (a,b))
        n=min(len(x),len(y));correlations.append(float(np.corrcoef(x[:n],y[:n])[0,1]))
    warning_correlation=max(correlations);assert warning_correlation>.5
    summary.update(warning_rms=warning_level,warning_master_correlation=warning_correlation,warning_post_spawn_rms=warning_quiet)
(folder/'chase_audio_verification.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
