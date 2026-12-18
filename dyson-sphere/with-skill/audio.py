import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
from numpy import sin, exp, pi
DUR, SR, TAU = 24, 44100, 2*pi
N_SAMPLES = round(DUR*SR)
mix = np.zeros((2,N_SAMPLES))
rng = np.random.default_rng(303)
rand = rng.random
def span(d): return np.arange(round(d*SR))/SR
def hz(m): return 440*2**((m-69)/12)
def filt(x,f,b='low'): return lfilter(*butter(2,np.array(f)/(SR/2),btype=b),x)
def air(t,lo,hi):
    x = filt(rng.standard_normal(len(t)),[lo,hi],'band')
    return x/np.std(x)
def env(t,a,r): return (1-exp(-3*t/a))*np.clip((t[-1]-t)/r,0,1)**1.6
def put(x,start,g=1,pan=.5):
    i = round(start*SR)
    j = max(0,-i)
    n = min(len(x),N_SAMPLES-i)
    if n>j:
        a = x[j:n]*g
        if np.ndim(pan): pan = pan[j:n]
        mix[0,i+j:i+n] += a*np.sqrt(1-pan)
        mix[1,i+j:i+n] += a*np.sqrt(pan)
def section(start,m,d,g,p,voice=0):
    t = span(d)
    f = hz(m)
    horn,short = voice==1,voice==2
    a,r = (.031,.21) if short else (.21,.4) if horn else (.78,.67)
    bow = env(t,a,r)*(exp(-5.9*t) if short else .78-.22*np.cos(TAU*t/d))
    for j in range(3):
        ph = TAU*rand()
        pitch = f*(1+.0034*(j-1)+.0014*rand())
        v = t+(.000089 if horn else .000156)*sin(TAU*(4.7+.9*rand())*t+ph)*(1-exp(-4*t))
        x = TAU*pitch*(v+.00044*exp(-15*t))+ph
        y = np.zeros_like(t)
        for k in range(1,19):
            u = k*f
            if u>8600: break
            if horn:
                b = (.76+2.3*exp(-((u-540)/330)**2)+.5*exp(-((u-1120)/460)**2))/k**1.12
                amp = b if k<3 else b*(.15+.85*bow**2)
            else:
                amp = (.58+.77*exp(-((u-485)/228)**2)+.68*exp(-((u-2200)/980)**2))/k**.99
            y += amp*sin(k*x+TAU*rand())
        put(y*bow,start+rand()*.017,g*.55,p+.129*(j-1))
def drum(start,g):
    t = span(2.34)
    y = sin(TAU*(39*t-1.9*exp(-32*t)-3*exp(-4*t)))*exp(-2.7*t)
    for f in [76,112,153,226]:
        y += .33*sin(TAU*(f*t-.76*exp(-22*t)))*exp(-t*f/19)
    y += .52*air(t,84,720)*exp(-19*t)+.21*air(t,1000,5700)*exp(-72*t)
    put(y*(1-exp(-920*t)),start,g)
def sweep(at,d,g,side):
    t = span(d)-d*.5
    w = t*6/d
    v = np.arctan(w)
    p = .5+.29*side*v
    wind = air(t,170,1570)+.27*air(t,2500,8700)+1.6*air(t,55,185)
    put((wind+.57*sin(831*t+17*v-16*np.sqrt(1+w*w)))*exp(-w*w*.63),at-d/2,g,p)
def chime(at,m,g,p):
    t = span(4)
    y = sum(sin(TAU*hz(m)*k*t)*exp(-t*(.86+.33*k))/k for k in [1,2.006,2.98,4.18,5.36])
    put(y*env(t,.019,1.2),at,g,p)
# 80 bpm, two bars per camera move
bars = [(26,50,57,62,65,76),(22,46,53,62,65,69),(19,43,50,58,65,70),(24,48,55,60,64,67),
        (26,50,57,62,65,69),(22,46,53,60,62,65),(26,50,57,62,66,73),(26,50,57,61,66,69)]
for i,(bass,*chord) in enumerate(bars):
    a = 3*i
    level = [.57,.72,.93,1,.87,1,1.16,.75][i]
    for m,p in zip(chord,[.42,.68,.52,.22,.78]):
        section(a-.12,m,3.86,.112*level,p)
    section(a,bass+12,3.63,.149*level,.5,1)
    for beat in range(4 if i<7 else 1):
        z = a+.75*beat
        t = span(1.54)
        put((sin(TAU*hz(bass)*t)+.34*sin(TAU*hz(bass)*2*t))*env(t,.097,.6)*exp(-t*2.13),z,.57*level)
        if beat%2==0: drum(z,level*(.79 if beat==0 else .51))
    if i<6:
        for j in range(8):
            m = chord[[0,1,0,2,1,3,2,4][j]]
            section(a+j*.375,m-12,.49,(.19 if j%2==0 else .114)*level,.47,2)
            if i>=2: section(a+j*.375+.008,m,.42,.103*level,.28,2)
    if i in [1,3,5]:
        for j in range(3): drum(a+2.25+.1875*j,.19+.09*j)
    if i%2==0:
        t = span(4.5)
        for p in [.11,.89]:
            put(air(t,4100,13600)*exp(-1.5*t)*env(t,.075,.9),a,.059*level,p)
for a,m,d in [(3,53,1.55),(4.5,57,1.62),(6,58,2.34),(8.25,62,.9),(9,60,1.64),(10.5,67,1.56),
              (12,65,2.41),(14.25,62,.84),(15,60,1.59),(16.5,58,.81),(17.25,60,.82),(18,62,3.29),(21,57,2.76)]:
    section(a,m,d+.18,.193,.55,1)
    section(a,m+12,d+.34,.062,.33)
for a,m in [(1.5,76),(4.5,77),(6,82),(9,79),(10.5,84),(12,81),(16.5,77),(18,86),(19.5,81),(21,78)]:
    chime(a,m,.091,.22+.57*rand())
for a in [6,10.5,12,18]:
    sweep(a-.13,2.25,.137,1)
    t = span(1.74)
    put(air(t,600,7300)*env(t,1.7,.11)*exp(3.14*(t-1.74)),a-1.74,.117,.35)
for i,x in enumerate([-38,-34,-23,-15,-3,1,11,22,32,40]):
    a = 12+6*(x+61)/108
    sweep(a,.58,.132,(-1)**i)
    t = span(.49)
    put(sin(4147*t-42*exp(-21*t)+1.6*sin(82*t))*env(t,.041,.39),a-.08,.039,.22+.55*(i%2))
for i in range(6): sweep(.45+i*.994,1.12,.087,(-1)**i)
t = span(DUR)
for p in [.04,.96]:
    put((air(t,29,93)+.42*air(t,220,970)+.12*air(t,2910,9700))*(.54+.22*sin(1.87*t)+.24*sin(.71*t)),0,.068,p)
dry = mix.copy()
for i in range(2):
    t = span(3.8)
    ir = air(t,140,7100)*exp(-t*1.86)*env(t,.103,.9)
    mix[i] += .36*fftconvolve(dry[i]*.65+dry[1-i]*.35,ir/np.linalg.norm(ir))[:N_SAMPLES]
t = span(DUR)
mix = np.tanh(filt(mix,24,'high')*1.21)*env(t,.16,1.18)
peak = abs(mix).max()
assert mix.shape==(2,N_SAMPLES) and np.isfinite(peak) and peak>1e-3
wavfile.write('build/audio.wav',SR,(mix.T*(.865/peak)*32767).astype(np.int16))
