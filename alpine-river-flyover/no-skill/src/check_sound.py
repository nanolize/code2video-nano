import numpy as np
from scipy.signal import sosfilt, butter, resample_poly
import subprocess, sys
def db(x):
    return 20*np.log10(np.maximum(x,1.e-10))
for path in sys.argv[1:]:
    raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','2','-i',path,'-map','0:a:0','-filter_threads','1','-ar','48000','-ac','2','-f','f32le','-'])
    a=np.frombuffer(raw,'<f4').reshape((-1,2))
    peak=db(np.abs(a).max())
    tp=max([db(np.abs(resample_poly(x,4,1)).max()) for x in a.T])
    print(path,len(a)/48000,'peak/true peak/rms dBFS',np.round([peak,tp,db(np.std(a))],3))
    a=a[:48000*60]
    print('seconds RMS',np.round(db(np.std(a.reshape(60,-1),axis=1)),1))
    print('max sample delta',np.max(np.abs(np.diff(a,axis=0))),'correlation', np.corrcoef(a.T)[0,1])
    # Look for an isolated high-frequency impulse within each 10 ms block.
    hf=np.diff(a,2,axis=0,prepend=a[:2]).reshape(-1,480,2)
    spikes=np.max(np.abs(hf),axis=1)
    crest=spikes/np.maximum(1e-7,np.sqrt(np.mean(hf*hf,axis=1)))
    candidates=np.flatnonzero(np.any((spikes>.002)&(crest>12),axis=1))
    print('10 ms impulse candidates',len(candidates),'first times (s)',candidates[:10]/100)
    print('RMS of each band (dBFS)')
    for lo,hi in [(30,100),(100,300),(300,1000),(1000,3000),(3000,8000),(8000,20000)]:
        y=sosfilt(butter(3,[lo,hi],fs=48000,btype='bandpass',output='sos'),a,axis=0)
        print(lo,hi,round(db(y.std()),2),'peak',round(db(abs(y).max()),2))
    print('opening/closing 10ms peaks',db(abs(a[:480]).max()),db(abs(a[-480:]).max()))
    assert np.isfinite(a).all() and tp<=-1
