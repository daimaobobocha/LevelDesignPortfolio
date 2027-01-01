"""Edit generated non-musical effect stems into a seamless chase ambience."""
import wave,json,sys
from pathlib import Path
import numpy as np
folder=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else Path('C:/Users/Administrator/AppData/Local/Temp/RE01_ChaseAudioSources_20261225')
sources=[('Heartbeat','music-12s-17bb8452ebb6.wav',.255),('Pressure','music-12s-69364cccf618.wav',.013),('Metal','music-12s-254da7b25445.wav',.008)]
def focus_heartbeat(loop,rate):
    # The recorded pulse is mostly 40-70 Hz. Add its upper harmonics for small
    # speakers, filtering the complete period so the seam remains continuous.
    freq=np.fft.rfftfreq(len(loop),1/rate)
    pulse=np.tanh(loop/(1.6*np.sqrt(np.mean(loop**2))))
    harmonics=np.fft.rfft(pulse**2-.65*pulse**3)
    band=(1-np.exp(-(freq/115)**4))*np.exp(-(freq/430)**4)
    body=np.fft.irfft(harmonics*band,n=len(loop))
    # Bring out the paired impacts in the midrange, leaving the space between beats quiet.
    attack=np.fft.rfft(np.tanh(4*body))
    presence=(1-np.exp(-(freq/320)**4))*np.exp(-(freq/850)**4)
    detail=np.fft.irfft(attack*presence,n=len(loop))
    return np.tanh(.85*pulse+3.4*body+1.15*detail)
def write(path,a,rate):
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
mix=None;report=[]
for label,name,target in sources:
    with wave.open(str(folder/name),'rb') as w:
        assert w.getsampwidth()==2
        rate=w.getframerate();a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64).reshape(-1,w.getnchannels()).mean(axis=1)/32768
    a-=a.mean();rms=float(np.sqrt(np.mean(a*a)));assert rms>.0001
    write(folder/(label+'_Review.wav'),a[::2],rate//2)
    # Overlap tail and head, then rotate the seam away from the file boundary.
    n=round(.3*rate);fade=np.linspace(0,1,n,endpoint=False)
    joined=a[-n:]*(1-fade)+a[:n]*fade
    loop=np.concatenate((joined,a[n:-n]))
    loop=np.roll(loop,-n)
    if label=='Heartbeat':loop=focus_heartbeat(loop,rate)
    loop*=target/max(np.sqrt(np.mean(loop*loop)),.00001)
    mix=loop if mix is None else mix+loop
    write(folder/('S_Chase'+label+'.wav'),loop,rate)
    report.append({'stem':label,'source':name,'raw_rms':rms,'loop_seconds':len(loop)/rate,'mix_rms':target})
mix*=min(1,.90/max(abs(mix)))
write(folder/'S_ChaseTensionLoop.wav',mix,rate)
write(folder/'ChaseMix_Review.wav',np.tile(mix,2)[::2],rate//2)
(folder/'audio_preparation.json').write_text(json.dumps({'stems':report,'mix_rms':float(np.sqrt(np.mean(mix*mix))),'peak':float(max(abs(mix))),'boundary_step':float(abs(mix[0]-mix[-1]))},indent=2))
print('Prepared chase loop',len(mix)/rate,'seconds')
