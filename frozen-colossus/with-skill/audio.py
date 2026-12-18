import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,lfilter,fftconvolve
DUR=24; SR=44100; TAU=2*np.pi; N_SAMPLES=round(DUR*SR)
span=lambda d: np.arange(round(d*SR))/SR
T=span(DUR)
mix=np.zeros((2,N_SAMPLES))
rng=np.random.default_rng(177)
r=rng.uniform
def filt(x,f,kind='low'):
    return lfilter(*butter(2,np.array(f)*2/SR,btype=kind),x)
def noise(t,f):
    x=filt(rng.normal(size=len(t)),f,'band')
    return x/np.std(x)
def put(x,t,g=1,p=.5):
    i=round(t*SR); j=max(-i,0); n=min(len(x),N_SAMPLES-i)
    if n>j: mix[:,i+j:i+n]+=g*np.sqrt([[1-p],[p]])*x[j:n]
def env(t,a,b):
    return (1-np.exp(-t/a))*np.minimum(1,(t[-1]-t)/b)**1.5
def hz(m): return 440*2**((m-69)/12)
def wave(c): return np.sin(TAU*c)
def brass(t0,m,d,g,p):
    t=span(d); f=hz(m)
    swell=env(t,.36,.95)*(.68+.31*np.sin(np.pi*t/d))
    for s in [-1,1]:
        phase=f*((1+.0018*s)*t+.004*np.exp(-10*t)+.00045*wave(.62*t)+.00018*wave(4.13*t))+.13*s
        breath=noise(t,[60,1800])
        x=0
        for i in range(1,15):
            amp=(1.8 if i in [2,3,5] else 1)*i**(-.82)
            x+=amp*wave(i*(phase+.00052*breath)+r())*swell**(.22*i)
        put(swell*(x+.046*breath),t0,.5*g,p+.17*s)
def bell(t0,m,g,p):
    t=span(2.8)
    x=sum(wave(t*hz(m)*a)*np.exp(-t*b)/b for a,b in [(1,1), (2.013,2.3),(3.77,3.7),(5.32,6.1)])
    put(env(t,.008,.7)*x,t0,g,p)
def impact(t0,g):
    t=span(3.7)
    x=wave(36.71*t-3.2*np.exp(-19*t))+.51*wave(55*t-1.2*np.exp(-9*t))
    put(env(t,.012,1)*(x*np.exp(-1.47*t)+noise(t,[34,154])*.46*np.exp(-2.1*t)+noise(t,[100,1240])*.21*np.exp(-11*t)),t0,g)
def crack(t0,g,p):
    t=span(.78)
    f=r(270,810)
    x=noise(t,[72,5200])*np.exp(-t*43)+noise(t,[135,580])*.74*np.exp(-t*10)
    x+=sum(wave(f*a*t+.8*np.exp(-t*48))*np.exp(-t*11*a)*.73 for a in [1,2.37,3.52])
    put(x*env(t,.0007,.1),t0,g,p)
CUES=[
 (0,[(26,6.7,.29),(38,5,.11),(45,5.2,.05)],[(.6,38,4.5,.32,.39)],.25),
 (3.32,[(50,3,.079),(57,4,.044)],[],.35),
 (6,[(29,4.5,.23),(41,4,.15),(48,4,.12)],[(.04,41,3.74,.39,.6)],.59),
 (8.72,[(34,4.5,.23),(41,4.2,.096),(53,4,.085)],[(0,46,3.46,.29,.32)],.33),
 (10.51,[(26,6,.24),(38,5,.13),(45,5.5,.15)],[(.12,38,3.87,.28,.5)],.87),
 (12.32,[(62,5.6,.041),(69,6,.03),(65,5.7,.036)],[],.52),
 (14.88,[(24,4,.22),(43,4.2,.14),(55,4.1,.066)],[(.28,43,3.47,.35,.44)],.38),
 (18,[(26,6.4,.34),(38,6,.16),(45,6,.13),(50,6,.093),(57,6,.064),(64,5,.031)],[(0,38,5.94,.52,.34),(.23,45,5.4,.26,.66),(1.72,50,4.22,.21,.48)],1)]
for start,pad,horns,level in CUES:
    impact(start,level)
    for off,m,d,g,p in horns: brass(start+off,m,d,g,p)
    for m,d,g in pad:
        t=span(d); f=hz(m)
        for s in [-1,1]:
            ph=f*(t*(1+.002*s)+.00074*wave(t*.53+s))
            put((wave(ph)+.32*wave(2*ph)+.13*wave(3*ph))*env(t,.64,1.6),start,.73*g,.5+.28*s)
for t,m in [(3.31,74),(3.78,81),(4.32,86),(8.71,77),(9.28,81),(10.44,74),(13.08,86),(13.67,89),(14.25,93),(15.11,88),(16.44,81),(17.17,76),(18.28,74),(20.3,81)]:
    bell(t,m,.067,r(.15,.85))
for t,g in [(1.8,.11),(5.85,.17),(8.48,.19),(10.14,.19),(12.16,.53),(12.59,.36),(13.32,.32),(14.06,.23),(15.37,.18),(17.87,.22)]:
    p=r(.18,.82)
    crack(t,g,p)
    for _ in range(9): crack(t+r(.025,.58),g*r(.08,.34),r())
for _ in range(44): bell(r(12.3,18),r(84,104),r(.003,.024),r())
for i in range(2):
    t=span(4.36)
    ir=noise(t,[96,3030])*np.exp(-1.41*t)*env(t,.058,.4)
    mix[i]+=fftconvolve(mix[i]*.68+mix[1-i]*.32,ir/np.linalg.norm(ir))[:N_SAMPLES]*.36
for p in [0,1]:
    gust=.41+.66*wave(.11*T+.17*p)**2+.23*wave(.33*T+.4*p)
    wind=gust*(.074*noise(T,[46,244])+.038*noise(T,[278,910])+.018*noise(T,[1150,5700]))
    for j in range(4):
        f=184*1.5**j
        wind+=noise(T,[f,f+16])*.012*(1+wave(.15*T+r()))
    put(wind,.0,np.interp(T,[0,2.1,4,6.7,9,12,17,18.28,22],[1.72,1.3,.56,1.5,.66,.87,.49,1.23,.54]),p)
    for t0,d,g in [(0,1.74,.09),(1.23,1.83,.14),(4.82,2.2,.13),(7.94,1.37,.11),(9.07,1.49,.13),(11.14,1.2,.15),(16.3,1.88,.19)]:
        t=span(d)
        put(noise(t,[112,1100])*np.sin(np.pi*(t/d)**(1.82+p*.34))**3,t0,g,p)
mix=filt(mix,27,'high')
mix=np.tanh(mix*.88)*np.clip(T/.18,0,1)*np.clip((DUR-T)/1.42,0,1)**1.62
peak=np.max(abs(mix))
assert mix.shape==(2,N_SAMPLES) and np.isfinite(peak) and peak>.001
mix*=.875/peak
assert np.max(abs(mix))<1 and np.min(np.std(mix,axis=1))>.01
wavfile.write('build/audio.wav',SR,(32767*mix.T).astype(np.int16))
