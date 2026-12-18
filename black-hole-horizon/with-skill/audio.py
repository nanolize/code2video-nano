import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io.wavfile import write

SR,DUR=44100,24
N_SAMPLES=round(DUR*SR)
mix=np.zeros((2,N_SAMPLES))
tau=2*np.pi
span=lambda d:np.arange(round(d*SR))/SR
hz=lambda m:440*2**((m-69)/12)
norm=lambda x:x/np.sqrt(np.mean(x*x))
def ease(x):
    a=np.clip(x,0,1)
    return a*a*(3-2*a)
def env(t,d,a,r): return ease(t/a)*ease((d-t)/r)
def filt(x,f,mode='low'): return sosfilt(butter(2,f,fs=SR,output='sos',btype=mode),x)
def put(x,start,g=1,p=.5):
    i=max(0,round(start*SR)); n=min(len(x),N_SAMPLES-i)
    if n>0:
        mix[:,i:i+n]+=(g*x*np.sqrt([1-p,p]) if np.ndim(p) else g*x*np.sqrt([[1-p],[p]]))[:,:n]
rng=np.random.default_rng(7164)
rand=rng.uniform
def section(start,m,d,g,pan,horn=False):
    t=span(d); freq=hz(m)
    h=np.arange(1,min(80,int(15000/freq))+1); f=freq*h
    # Two dynamics share the same harmonic phases.
    phase=np.exp(1j*rand(0,tau,len(h)))
    if horn:
        spec=h**(-.68)*(.65+1.1*np.exp(-((f-380)/230)**2)+.56*np.exp(-((f-890)/210)**2))
        attack,release,n=.135,.56,3
    else:
        spec=h**(-.92)*(.56+.6*np.exp(-((f-510)/210)**2)+.93*np.exp(-((f-1780)/670)**2))
        attack,release,n=.45,.57,5
    short=d<1
    a=.036 if short else attack
    amp=env(t,d,a,min(release,d*.67))
    if short: amp*=np.exp(-3*t)
    swell=(.38+.62*np.sin(np.pi*(t/d)**.79)**1.5) if not horn else .45+.55*np.exp(-.9*t)
    def table(cut):
        k=spec*phase/(1+(f/cut)**3)
        return norm(np.fft.irfft(np.r_[0,k],2048))
    lo=table(465 if horn else 1610); hi=table(1830 if horn else 5900)
    for j in range(n):
        v=tau*rand(4.35,5.37)*t+rand(0,tau)
        cents=rand(-6,6)+(3 if horn else 10)*np.sin(v+.33*np.sin(t*6))*ease(t/.4)
        if horn: cents-=32*np.exp(-t/.072)
        idx=(np.cumsum(freq*2048/SR*(1+cents*.000578))+rand(0,2048)).astype(int)&2047
        w=swell*(.88+.1*np.sin(v*.61))
        y=amp*(.62+.42*w)*((1-w)*lo[idx]+w*hi[idx])
        put(y,start+rand(0,.024),g/np.sqrt(n),np.clip(pan+rand(-.235,.235),.04,.96))
def bass(s,m,d,g):
    t=span(d); z=t*hz(m)*tau
    put((np.sin(z)+.23*np.sin(z*2+.3)+.09*np.sin(z*3))*env(t,d,.21,1.),s,g)
# bass, low brass, divided strings
CUES=[
 (0,3.4,26,[],[50,57,64,69],.27),
 (2.76,3.64,26,[38,45,50],[50,53,57,64,69],.84),
 (6,3.28,22,[34,41],[46,53,57,62],.66),
 (9,3.36,24,[36,43,48],[48,55,62,64],.73),
 (12.26,3.27,19,[31,38,46],[50,55,58,65,69],.94),
 (15,3.49,22,[34,41,48],[53,58,62,69,74],.81),
 (18,5.65,26,[38,45,50],[50,57,64,65,69,74],.89)]
for s,d,m,low,high,g in CUES:
    bass(s,m,d,.52*g)
    for j,b in enumerate(low):
        section(s,b,d-.28,g*.29/(1+j*.42),.45+.1*j,True)
    for j,b in enumerate(high):
        section(s+.043*j,b,d,g*.141*(1-j*.083),[.62,.34,.7,.25,.43,.55][j])
for i in range(16):
    m=[34,41,46,48,36,43,48,55][(i//8)*4+i%4]
    section(6+.375*i,m,.53,.156 if i%3 else .245,.39)
for s,m,d in [(3,57,1.7),(4.49,53,1.8),(10.5,55,2.1),(12.5,62,2.94),(15,60,1.83),(16.49,57,1.72),(18,50,4.32)]:
    section(s,m,d,.18,.49,True)
air=np.random.default_rng(2028)
def wind(t,lo,hi):return norm(filt(air.standard_normal(len(t)),[lo,hi],'band'))
for p in [.14,.86]:
    t=span(DUR)
    put((wind(t,33,104)*.058+wind(t,182,842)*.009)*env(t,DUR,1.2,3),0,1,p)
    t=span(7.1)
    put((wind(t,86,440)+wind(t,760,3610)*.31)*env(t,7.1,.4,2.81),12.48,.064,p)
    t=span(8)
    put(wind(t,87,538)*env(t,8,2.5,2.3)*(.56+.29*np.sin(3*t+p*4)),4.7,.112,p)
for s,g in [(2.75,1),(6,.54),(7.5,.32),(8.62,.33),(9,.56),(10.5,.47),(12.48,1.18),(15,.6),(18,.84)]:
    t=span(3.35)
    impact=np.sin(tau*(32*t+5.1*(1-np.exp(-t*13))+.9*(1-np.exp(-3*t))))
    put((impact*np.exp(-2.54*t)+.45*wind(t,46,185)*np.exp(-3.13*t)+.16*wind(t,300,2800)*np.exp(-11*t))*ease(t/.009),s,g*.68)
for i,(s,d,g) in enumerate([(2.78,2.38,.137),(5.95,1.65,.13),(7.28,.83,.156),(8.44,.65,.11),(9.61,1.02,.172),(10.82,.98,.158),(12.57,2.3,.225),(15.92,2.22,.125),(17.98,1.93,.104)]):
    t=span(d); u=(t/d-.54)*6
    p=.5+(-1)**i*.45*np.tanh(u*1.49)
    phase=tau*(183*t-56*d*np.log(np.cosh(u))/6)
    rush=wind(t,140,832)+.35*wind(t,920,4940)+.32*np.sin(phase)
    put(rush*np.exp(-u*u*.75),s-.54*d,g,p)
t=span(3.42)
mono=mix.mean(0)
for i,x in enumerate(mix):
    ir=norm(filt(air.standard_normal(len(t)),4100))*np.exp(-t*2.27)*ease(t/.052)
    wet=fftconvolve(.67*mono+.33*x,ir/np.linalg.norm(ir))[:N_SAMPLES]
    x+=.36*wet
t=span(DUR)
mix=filt(mix,24,'high')*env(t,DUR,.42,1.83)
mix=np.tanh(.208*norm(mix))
peak=np.max(abs(mix))
assert mix.shape==(2,N_SAMPLES) and np.isfinite(peak) and peak>.001
write('build/audio.wav',SR,(mix.T*(.85*32767/peak)).astype(np.int16))
