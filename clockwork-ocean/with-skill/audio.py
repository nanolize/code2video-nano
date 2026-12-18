import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
from numpy import sin,exp,pi,sqrt

DUR,SR=24,44100
N=round(DUR*SR)
tau=2*pi
span=lambda d: np.arange(round(SR*d))/SR
freq=lambda m: 440*2**((m-69)/12)
rng=np.random.default_rng(232)
rand=rng.uniform
mix=np.zeros((2,N))
def put(t0,x,g=1,p=.5):
    i=round(t0*SR)
    a,b=max(i,0),min(i+len(x),N)
    if b>a:
        mix[:,a:b]+=g*x[a-i:b-i]*np.array([[sqrt(1-p)],[sqrt(p)]])
def filt(x,f,k='low'):
    return sosfilt(butter(2,f,fs=SR,btype=k,output='sos'),x)
def noise(t,lo,hi):
    x=filt(rng.normal(size=t.size),[lo,hi],'band')
    return x/np.std(x)
def gate(t,a,b,d):
    return np.sin(pi/2*np.clip(np.minimum(t/a,(d-t)/b),0,1))**2
def bell(m,g,p,start):
    t=span(5.8)
    f=tau*freq(m)
    x=0
    for ratio,level,life in [(1,1,2.02),(1.004,.37,2.26),(1.502,.113,1.21),(1.998,.32,1.35),(2.414,.18,.97),(3.07,.18,.91),(4.21,.086,.56),(5.4,.06,.26),(6.89,.048,.13),(8.21,.032,.09)]:
        x+=level*exp(-t*(1+.00025*f)/life)*sin(f*ratio*t+rand(-pi,pi)+.6*exp(-38*t))
    x+=.12*noise(t,540,4100)*exp(-66*t)
    x*=gate(t,.005,.6,5.8)
    put(start,x,g,p)
    put(start+.376,x,.16*g,1-p)
    put(start+.752,x,.082*g,p)
def chord(start,notes,d):
    t=span(d)
    for j,m in enumerate(notes):
        for side in [-1,1]:
            f=freq(m)*tau
            phi=f*t*(1+.0019*side)+.19*sin(t*rand(1.2,2.7))+rand(-pi,pi)
            x=sin(phi)+.24*sin(2*phi)+.116*sin(3*phi+.53*sin(t*1.1))+.048*sin(4*phi)
            env=gate(t,.94+.087*j,1.52,d)*(.85+.15*np.cos(t*1.8+j))
            put(start,x*env,.074/(1+j*.22),.5+side*(.13+.044*j))
cues=[
 (0,[26,38,45,50,53,64],[(.18,50,1), (2,57,.68),(3.5,62,.47),(5,53,.69),(6.55,57,.36)]),
 (6,[22,34,41,50,57,60],[(0,46,.94),(.5,62,.54),(2,65,.65),(3,69,.48),(4.5,67,.62),(6,62,.46),(7,57,.32)]),
 (12,[31,38,43,50,57,58],[(0,43,.82),(.25,55,.64),(1.5,62,.52),(2.5,65,.52),(3.5,69,.48),(4.5,74,.44),(5,77,.28),(5.5,81,.34),(6,86,.24)]),
 (18,[26,38,45,54,57,64,69],[(0,38,.97),(.07,57,.77),(.5,62,.62),(1.5,69,.51),(3,76,.36),(4,74,.49),(5.5,69,.36)])]
for start,notes,hits in cues:
    chord(start-.7,notes,7.94 if start<18 else 8.58)
    for i,(beat,m,g) in enumerate(hits):
        bell(m,g*.21,.5+.31*sin(i*2.42+start),start+beat*.75)
    for beat in ([0,2,4,6] if start<12 else [0,3,4,5,6] if start==12 else [0,4]):
        t=span(2.74)
        x=sin(tau*(freq(notes[0])*t-.58*exp(-23*t)))*exp(-t*2.24)
        put(start+beat*.75,x*gate(t,.026,.2,2.74),.17)
t=span(DUR)
for pan in [.11,.89]:
    put(0,noise(t,24,113)*(.76+.24*sin(t*1.6+pan*5)),.046,pan)
    put(0,noise(t,118,680)*(.69+.31*sin(t*.78+pan*4)),.015,pan)
    put(0,noise(t,1600,4500),.0018,pan)
for start,d,p,n,vol in [(.05,5.96,.2,137,.035),(1.08,2.02,.9,102,.06),(3.31,2.01,.08,96,.058),(6.8,4.7,.66,96,.035),(15.8,2.24,.39,91,.032),(18.18,5.78,.81,131,.022)]:
    for _ in range(n):
        t=span(.16)
        f=rand(270,1420)
        x=exp(-t*rand(29,72))*sin(tau*f*(t-.0022*(1-exp(-127*t))))
        put(start+rand(0,d),x*gate(t,.003,.047,.16),vol*rand(.23,1),np.clip(p+rand(-.19,.19),0,1))
for i in range(23):
    t=span(.52)
    x=(sin(510*t)+.4*sin(1281*t))*exp(-t*10)+noise(t,116,1440)*exp(-t*46)
    put(.18+i*.25,x*gate(t,.004,.09,.52),.053 if i%3==0 else .018,.25 if i//6%2==0 else .75)
for start,d,f,p in [(.45,2.32,39,.2),(2.21,2.31,45,.83),(3.84,2.44,36,.14),(6.14,6.2,74,.36),(11,2,120,.74),(15.4,2.92,171,.54),(17.99,5.71,300,.58)]:
    t=span(d)
    u=t/d
    phi=tau*f*(1.1*t-.12*t*u)
    x=noise(t,f,5*f)*(.72+.27*sin(phi*.225))+.74*sin(phi)+.29*sin(2.03*phi)
    env=sin(pi*u)**2
    for k in [0,1]:
        put(start,x*env*((1-u) if k==0 else u),.049 if f<170 else .025,p if k==0 else 1-p)
t=span(6)
for k in range(4):
    put(12,sin(tau*freq(50+k*12)*(t+.092*t*t))*gate(t,5.7,.22,6),.034,(k+.5)/4)
put(12,noise(t,510,5600)*gate(t,5.89,.12,6)**3,.051)
put(18,noise(t,700,6400)*exp(-t*1.34)*gate(t,.087,.76,6),.051)
dry=mix.copy()
t=span(4.6)
for k in [0,1]:
    ir=noise(t,155,5550)*exp(-1.52*t)*gate(t,.054,.43,4.6)
    ir[:1300]=0
    mix[k]+=.205*fftconvolve(.67*dry[k]+.33*dry[1-k],ir/np.linalg.norm(ir))[:N]
mix=filt(mix,23,'high')
mix=np.tanh(mix*1.72)*gate(span(DUR),.32,1.37,DUR)
peak=np.max(abs(mix))
assert np.isfinite(peak) and peak>1e-3 and mix.shape==(2,N)
mix*=.852/peak
assert .02<np.sqrt(np.mean(mix**2))<.43
print(N,'stereo frames, peak and RMS dBFS',20*np.log10([np.max(abs(mix)),np.sqrt(np.mean(mix**2))]))
wavfile.write('build/audio.wav',SR,(mix.T*32767).round().astype(np.int16))
