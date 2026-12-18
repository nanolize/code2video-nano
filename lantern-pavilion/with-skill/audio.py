import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
SR,DUR=44100,9
N_SAMPLES=round(DUR*SR)
tau=2*np.pi
sin=np.sin
rng=np.random.default_rng(725)
U=rng.uniform
mix=np.zeros((2,N_SAMPLES))
def span(d): return np.arange(round(d*SR))/SR
def put(x,start,g,pan):
    i=round(start*SR)
    n=min(len(x),N_SAMPLES-i)
    if n>0: mix[:,i:i+n]+=g*x[:n]*np.sqrt([[1-pan],[pan]])
def noise(t,lo,hi):
    y=sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),rng.standard_normal(len(t)))
    return y/y.std()
def hz(m): return 440*2**((m-69)/12)
for start,key,g,p in [(.14,62,.54,.35),(.89,69,.31,.69),(1.31,76,.17,.55),(2.22,71,.28,.27),
                      (3,57,.47,.6),(3.47,64,.3,.4),(4.13,69,.34,.2),(4.67,74,.23,.71),
                      (5.34,76,.21,.45),(6,50,.45,.49),(6.08,69,.39,.68),(6.81,66,.24,.28),(7.44,74,.33,.52)]:
    t=span(4)
    x=tau*hz(key)*t
    y=sum(a*sin(x*f)*np.exp(-t*d) for f,a,d in [(1,1,2.15),(2.006,.31,3),(2.71,.29,14),(4.13,.2,6),(6.33,.1,24)])
    put((y+.19*np.exp(-99*t)*noise(t,800,5900))*(1-np.exp(-t*550)),start,g,p)
for start,d,notes,g in [(0,4.38,[38,45,57,64,66],.067),(2.23,4.95,[35,42,54,62,69],.082),(5.01,4.4,[38,45,50,57,66],.116)]:
    t=span(d)
    for i,m in enumerate(notes):
        for k in (-1,1):
            x=tau*t*hz(m)*(1+k*.0016)+U(0,6)+.27*sin(t*2+i)
            put((sin(x)+.2*sin(2*x)+.073*sin(3*x))*sin(np.pi*t/d)**1.35,start,g/(1+i*.33),.5+k*.32)
t=span(2.65)
for ch in range(2):
    ir=noise(t,145,5300)*np.exp(-2.4*t)*(1-np.exp(-42*t))
    mix[ch]+=.38*fftconvolve(mix[ch],ir/np.linalg.norm(ir))[:N_SAMPLES]
t=span(DUR)
for ch in range(2):
    for lo,hi,g in [(90,470,.015),(550,1550,.006),(1600,6200,.0034)]:
        tide=1+.24*sin(2.6*t+ch)+.18*sin(4.4*t+U(0,6))
        put(noise(t,lo,hi)*tide,0,g,ch)
t=span(.19)
for i in range(310):
    put(sin(tau*U(370,2300)*t*(1+U(.5,4)*t))*np.exp(-t*U(39,110))*np.minimum(1,t*530),U(0,DUR),U(.004,.032),U(0,1))
t=span(DUR)
mix*=np.clip(t/.15,0,1)*np.minimum(1,(DUR-t)/1.15)**1.5
peak=np.max(abs(mix))
assert mix.shape==(2,N_SAMPLES) and np.isfinite(peak) and peak>.01
wavfile.write('audio.wav',SR,(mix.T*(.84*32767/peak)).astype('int16'))
