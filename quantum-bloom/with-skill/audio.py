import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
DUR, SR = 24, 44100
N_SAMPLES = round(DUR*SR)
TAU = np.pi*2
sin, exp = np.sin, np.exp
mix = np.zeros((2,N_SAMPLES))
span = lambda d: np.arange(round(d*SR))/SR
hz = lambda m: 440*2**((m-69)/12)
sat = lambda x: np.clip(x,0,1)
def filt(x,f,kind='low'):
    return lfilter(*butter(2,np.array(f)*2/SR,btype=kind),x)
def put(x,at,g=1,p=.5):
    i=round(at*SR)
    a,b=max(0,-i),min(len(x),N_SAMPLES-i)
    if b>a:
        mix[:,i+a:i+b]+=x[a:b]*g*np.sqrt([[1-p],[p]])
def env(t,d,a,r):
    return sin(1.5708*sat(t/a))*sin(1.5708*sat((d-t)/r))**2
def chime(at,m,g,p,d=2.7):
    t=span(d); z=TAU*hz(m)*t
    body=sin(z+.58*exp(-8*t)*sin(2.002*z))+sin(1.003*z)*.49
    high=.33*sin(2.005*z)+.22*sin(3.009*z)+.14*sin(5.04*z)
    put((body*exp(-5.3*t/d)+high*exp(-6*t))*env(t,d,.008,.36),at,g,p)
def silk(at,m,d,g,p,solo=False):
    t=span(d)
    for j in (-1,0,1):
        vib=sin(TAU*(4.68+.26*j)*t+p*5+sin(1.7*t))*(.26 if solo else .12)
        z=TAU*hz(m)*(t*(1+j*.0024)+.00031*sin(2.5*t+j*2.))+vib+j*2
        tone=sin(z)+.39*sin(2*z)+.24*sin(3*z)+.088*sin(4*z)+.06*sin(5*z)+.028*sin(7*z)
        amp=env(t,d,.26 if solo else .91,.58 if solo else 1.24)*(.82+.18*sin(4.18879*t+1.7*j))
        put(tone*amp,at+.021*j,g*.43,p+.16*j)
# Bar, bass, string voicing, lead, subdivisions, intensity
cues=[
 (0,38,[50,57,61,64,69],76,8,.50),
 (3,37,[49,57,61,64,71],73,12,.72),
 (6,35,[47,54,57,62,69],78,16,.81),
 (9,31,[47,54,57,62,66],81,16,.94),
 (12,40,[52,55,59,62,66],79,12,.77),
 (15,33,[45,52,57,62,71],76,16,.87),
 (18,31,[43,50,57,59,66],78,8,1.0),
 (21,38,[50,54,57,64,69],74,8,.78)]
for at,root,ch,lead,n,v in cues:
    s=at or 1.02
    t=span(3.82)
    z=TAU*hz(root)*t
    put((sin(z)+.32*sin(2*z)+.11*sin(3*z))*env(t,3.82,.29,1.16)*(.89+.11*sin(4.18879*t)),s,v*.33)
    for j,m in enumerate(ch):
        silk(s-.42+.057*j,m,4.52,.138*v,.27+.115*j)
    silk(s+.08,lead,3.24,.075*v,.48,True)
    seq=[0,2,4,3,1,3,4,2,0,1,3,4,2,1,4,3]
    for j in range(n):
        a=at+3*j/n
        if a<1.1 or a>22.94: continue
        m=ch[seq[j]]+12+12*(j in (6,11))
        chime(a,m,(.083 if j%4 else .127)*v,.5+.39*sin(4.4*a),1.96)
    chime(s,lead,.153,.44,4.2)
    chime(s+.76,lead+7,.049,.72)
rng=np.random.default_rng(641)
def wind(at,d,band,g,p,flutter=0):
    t=span(d)
    x=filt(rng.normal(size=len(t)),band,'bandpass')
    x=x/np.std(x)*env(t,d,d*.54,d*.49)
    if flutter: x*=.62+.38*sin(TAU*flutter*t+1.4*sin(4.7*t))
    put(x,at,g,p)
for j in range(2):
    p=.1+.8*j
    wind(-2,29,[84,380],.028,p)
    wind(-.31,2.53,[950,5200],.052,p)
    wind(3.8,5.32,[320,1690],.036,p)
    wind(8.67,6.21,[410,3300],.062,p)
    wind(11.9,5.4,[1450,8100],.038,p,8.2+.67*j)
    wind(15,5.95,[370,1350],.041,p)
for at,vol in [(1.067,1),(6,.51),(11.99,.94),(18,.87),(21,.52)]:
    t=span(2.76)
    z=TAU*(48*t+6.2*(1-exp(-18*t)))
    put((sin(z)+.19*sin(z*2))*env(t,2.76,.013,.9)*exp(-2.13*t),at,vol*.5)
    wind(at-.19,2.42,[55,154],vol*.098,.5)
    for j in range(6):
        chime(at+.061*j,[86,88,93,98,100,105][j],.032*vol,.12+j*.15)
for j in range(11):
    a=5.56+.558*j
    t=span(.87)
    z=TAU*(hz([69,74,76,81][j%4])*(1.017*t-.024*t*t))
    put(sin(z)*env(t,.87,.32,.51),a,.041,.5+.47*sin(5*a))
t=span(.99)
put(sin(TAU*880*t)*exp(5*(t-.99))*env(t,.99,.38,.055),0,.16)
dry=mix.copy()
for j in range(2):
    t=span(4.3)
    ir=filt(rng.normal(size=len(t)),[245,6700],'bandpass')*exp(-1.71*t)*sat((t-.021)/.08)
    for delay,amp in [(.375,.173),(.75,.086),(1.125,.049)]:
        i=round(delay*SR)
        mix[j,i:]+=amp*dry[1-j,:-i]
    mix[j]+=fftconvolve(ir/np.linalg.norm(ir),.74*dry[j]+.26*dry[1-j])[:N_SAMPLES]*.54
t=span(DUR)
mix=np.tanh(filt(mix,27,'high')*1.1)*env(t,DUR,.22,1.44)
peak=np.max(np.abs(mix))
assert mix.shape==(2,N_SAMPLES) and np.isfinite(peak) and peak>1e-3
mix*=.834/peak
wavfile.write('build/audio.wav',SR,np.rint(mix.T*32767).astype(np.int16))
