import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,lfilter
DUR=12; SR=44100; N_SAMPLES=round(DUR*SR)
tau=2*np.pi
sin,exp=np.sin,np.exp
rng=np.random.default_rng(73)
span=lambda d:np.arange(round(d*SR))/SR
hz=lambda n:440*2**((n-69)/12)
ramp=lambda t,d:np.clip(t/d,0,1)
mix=np.zeros((2,N_SAMPLES))
def put(x,t,g=1,p=.5):
    i=round(SR*t); n=min(len(x),N_SAMPLES-i)
    if n>0:
        mix[0,i:i+n]+=x[:n]*g*(1-p)
        mix[1,i:i+n]+=x[:n]*g*p
def noise(t,f,kind='low'):
    return lfilter(*butter(2,f*2/SR,btype=kind),rng.standard_normal(len(t)))
def echo(x,t,g,p):
    for i in range(4):
        put(x,t+i*.375,g*.41**i,p if i%2==0 else 1-p)
t=span(DUR)
for p in [0,1]:
    rain=noise(t,7000)*.05+noise(t,900)*.11+noise(t,105)*.37
    put(rain*(1+.29*sin(2.5*t+p))*np.interp(t,[0,3,4,8,11,12],[1,.82,.41,.53,.3,0]),0,1,p)
    for i in range(650):
        a=rng.uniform(0,11.9); u=span(.018)
        put(noise(u,3500)*exp(-290*u),a,rng.uniform(.02,.16),p)
    for a in [4,5.58,8]:
        u=span(1.5)
        put((noise(u,2700)*.22+noise(u,270)*.8)*exp(-abs(u-1)*6),a-1,.8,p)
for bar,(root,ch) in enumerate([(30,[54,57,61,68]),(26,[54,57,62,64]),(30,[54,57,61,66]),(28,[52,56,59,66]),(26,[54,57,61,64]),(33,[52,57,61,71])]):
    start=bar*2; drive=2<=bar<4; end=bar>=4
    t=span(2.85)
    env=(1-exp(-t*(13 if end else 5)))*exp(-4*np.maximum(t-1.89,0))
    for j,n in enumerate(ch):
        for p in [0,1]:
            a=tau*hz(n)*t*(1+(p-.5)*.008)+.21*sin(17*t+j)+j
            pad=sin(a)+.43*sin(2*a)+.23*sin(3*a)+.16*sin(4*a)+.1*sin(6*a)
            put(pad*env,start,.083 if end else .034,p)
    for i in range(16):
        a=start+i*.125; beat=i%4
        if drive or i%2==0:
            t=span(.185 if drive else .34)
            b=tau*t*hz(root+12*(i in [3,7,11,14]))
            amp=exp(-t*(11 if drive else 6))*ramp(t,.006)*ramp(t[-1]-t,.04)
            bass=np.tanh(1.4*sin(b)+.52*sin(2*b)+amp*.37*sin(3*b))
            put(amp*bass,a,.48 if beat else .59)
        if drive or (bar==1 and i>=12):
            n=ch[[0,2,1,3,2,1,3,2][i%8]]+12
            t=span(.35); b=tau*hz(n)*t
            pluck=sin(b+1.32*exp(-22*t)*sin(b))+.48*sin(1.006*b)+.27*sin(2*b)
            echo(pluck*exp(-15*t)*ramp(t,.005),a,.18,.27+.46*(i%2))
            t=span(.125)
            put(noise(t,6900,'high')*exp(-(36 if beat==2 else 92)*t),a,.14 if beat==2 else .061,.35+.3*(i%2))
        if beat==0 and (drive or i%8==0):
            t=span(.45)
            put(sin(tau*(47*t+2.6*(1-exp(-49*t))))*exp(-10*t)*ramp(t,.002),a,.93 if drive else .69)
        if i%8==4 and (drive or end):
            t=span(.45)
            snare=sin(tau*(178*t+.57*(1-exp(-100*t))))*exp(-27*t)+1.1*noise(t,8900)*exp(-13*t)
            echo(snare,a,.39 if drive else .23,.53)
        if end and i%2==0:
            t=span(1.65); b=tau*t*hz(ch[[0,1,2,3,2,1,3,2][i//2]]+24)
            bell=sin(b)+.37*sin(2.002*b)+.17*sin(3.01*b)*exp(-6*t)
            echo(bell*exp(-4*t)*ramp(t,.009),a,.137,.5+.42*sin(i*2))
mix=np.tanh(mix*1.44)*ramp(span(DUR),.05)*ramp(12-span(DUR),.6)**1.5
peak=np.max(abs(mix))
assert np.isfinite(peak) and peak>1e-3 and mix.shape==(2,N_SAMPLES)
wavfile.write('build/audio.wav',SR,(mix.T/peak*.88*32767).astype(np.int16))
