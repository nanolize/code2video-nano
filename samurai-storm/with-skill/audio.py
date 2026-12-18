import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
DUR,SR=24,44100
N_SAMPLES=round(DUR*SR)
TAU=2*np.pi
rng=np.random.default_rng(805)
rand=rng.uniform
def span(d): return np.arange(round(d*SR))/SR
def freq(m): return 440*2**((m-69)/12)
def wave(p): return np.sin(TAU*p)
def filt(x,lo,hi):
    return sosfilt(butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos'),x)
def air(t,lo,hi):
    y=filt(rng.standard_normal(len(t)),lo,hi)
    return y/np.std(y)
def gate(t,d): return 1-np.exp(-t/d)
mix=np.zeros((2,N_SAMPLES))
def put(x,at,g=1,p=.5):
    i=round(at*SR)
    a=max(-i,0)
    b=min(len(x),N_SAMPLES-i)
    if b>a:
        mix[:,i+a:i+b]+=np.sqrt([[1-p],[p]])*x[a:b]*g

def drum(at,f,g,p):
    t=span(2.9)
    phase=f*(t+.0067*gate(t,.018)+.022*gate(t,.29))
    tone=sum(a*wave(phase*r)*np.exp(-t*k*f/60) for r,a,k in
        [(1,1,2.96),(1.476,.46,5.1),(1.61,.27,8.2),(2.11,.38,6.4),(2.64,.22,9.4),(3.28,.18,15),(4.23,.12,18)])
    hit=.33*air(t,240,2200)*np.exp(-51*t)+.17*air(t,1250,6700)*np.exp(-113*t)
    put(np.tanh((tone+hit)*1.31)*gate(t,.0009)*np.exp(-.52*t),at,g,p)
def string(at,m,g,p):
    t=span(1.76)
    f=freq(m)*rand(.997,1.003)
    bend=.00167*gate(t,.027)+.00026*wave(5*t)*gate(t,.45)
    x=0
    for k in range(1,19):
        a=np.sin(k*.66)*(.37+1.56*np.exp(-((k*f-980)/690)**2))/k**.62
        x+=a*wave(k*f*(t+bend)*(1+k*k*.000021))*np.exp(-(3.7+.94*k)*t)
    buzz=filt(np.tanh(x*8),1640,5500)
    slap=.6*air(t,660,6100)*np.exp(-t*106)+.46*wave(268*t)*np.exp(-t*34)
    put((x+.39*buzz+slap)*gate(t,.0008),at,g,p)
def flute(at,m,d,bend,p):
    t=span(d+.48)
    env=gate(t,.09)*np.exp(-10*np.maximum(0,t-d))
    vibr=wave(t*5.15+.077*wave(t*1.55))*gate(t,.32)
    hz=freq(m+vibr*.14+air(t,2,17)*.026-1.28*np.exp(-t*18)+bend*.5*(1+np.tanh((t-d*.7)*12)))
    phase=np.cumsum(hz)/SR
    body=wave(phase)+.33*wave(2*phase+.045)+.12*wave(3*phase+.085)+.082*wave(4*phase)
    breath=air(t,930,4800)*(.09+.31*np.exp(-10*t))+.1*air(t,380,860)
    put((body*(.84+vibr*.11+.058*air(t,2,18))+breath)*env*gate(t,.071),at,.264,p)
    put(air(t,1400,4600)*np.exp(-((t-.11)/.076)**2),at-.09,.049,p)

SHOTS=[
 (0, [(.0,61,.64), (1.5,92,.28),(3,58,.53),(4.5,86,.31),(5.24,68,.37),(5.62,99,.28),(5.81,115,.23)],
  [(0,50),(.56,57),(.75,58),(1.49,55),(2.23,51),(2.62,50),(3,45),(3.72,50),(4.12,51),(4.5,55),(5.25,57),(5.62,62)],
  [(.33,74,1.45,-2),(1.93,69,.88,1),(3.15,70,1.07,-.8),(4.41,67,.93,-1)],[(4.94,.34)]),
 (6,[(0,51,.87),(.79,64,.93),(1.5,90,.33),(2.25,69,.5),(2.82,105,.36),(3,56,.77),(3.74,67,.55),(4.5,76,.42),(5.24,65,.45),(5.63,94,.49)],
  [(0,38),(.75,50),(1.51,57),(2.25,62),(2.63,63),(3,62),(3.75,57),(4.49,55),(4.87,51),(5.24,50),(5.62,45)],
  [(1.39,81,1.25,-2),(2.76,79,.68,-.45),(3.6,75,.58,-1),(4.28,74,1.04,.03)],[(.19,.31),(.8,1),(1.26,.42),(3.74,.7),(4.07,.34)]),
 (12,[(i*.1875, [54,118,89,121][i%4], .82 if i%8==0 else .54 if i%4==0 else .31) for i in [0,2,3,4,6,8,9,11,12,13,14,16,19,20,22,23,24,26,27,28,29,30,31]],
  [(i*.1875,n) for i,n in enumerate([50,57,62,0,58,57,55,51,50,0,50,57,58,0,57,55,45,50,51,55,57,0,62,63,62,58,57,55,51,50,45,51]) if n],
  [(2.97,69,.55,1),(3.7,74,1.36,1)],[(1.78,.43),(4.91,.52)]),
 (18,[(0,49,.92),(.04,75,.54),(1.49,62,.59),(2.24,90,.25),(3,57,.63),(3.7,97,.32),(3.98,72,.6),(4.49,49,.96)],
  [(0,50),(.04,57),(.08,62),(.74,63),(1.49,62),(2.26,58),(2.6,57),(3,55),(3.56,51),(3.78,50),(4.5,38),(4.55,50)],
  [(.12,81,1.24,-2),(1.49,75,.67,-1),(2.32,70,.52,-1),(2.99,74,1.96,-.24)],[(1.36,.6),(1.69,.24),(3.97,.79),(4.38,.31),(4.82,.21)])]
for t0,beats,plucks,notes,strikes in SHOTS:
    for t,f,g in beats: drum(t0+t+rand(0,.008),f*rand(.973,1.024),g,.5+rand(-.23,.23)*(f>65))
    for i,(t,m) in enumerate(plucks): string(t0+t, m,.254 if t0!=12 else .206,.23 if i%3 else .72)
    for t,m,d,b in notes: flute(t0+t,m,d,b,.61)
    t=span(6.5)
    put((wave(freq(38)*t)+.51*wave(freq(45)*t)+.29*wave(freq(50)*t))*gate(t,.52)*gate(6.5-t,.48),t0,.114)
    for dt,g in strikes:
        t=span(4)
        pop=air(t,370,5400)*np.exp(-32*t)*.48
        crack=air(t,124,1080)*np.exp(-6.1*t)*.36
        rumble=air(t,27,107)*(.72+.29*wave(1.98*t)+.13*wave(4.71*t))*np.exp(-1.22*t)
        put((pop+crack+rumble*.46)*gate(t,.0015),t0+dt+.058,g,rand(.19,.72))
        for p in [.06,.94]:
            put(air(t,31,245)*gate(t,.31)*np.exp(-1.02*t),t0+dt+.14,.32*g,p)
t=span(3.2)
for p in range(2):
    ir=filt(rng.normal(size=len(t)),142,5360)*np.exp(-2.24*t)*gate(t,.032)
    ir[:1323]=0
    ir*=.36/np.linalg.norm(ir)
    for d in [.061,.105,.192,.317,.56]:ir[int(SR*d*rand(.89,1.18))]+=.11
    mix[p]+=fftconvolve(mix[p],ir)[:N_SAMPLES]
t=span(DUR)
for p in [0,1]:
    gust=np.clip(.9+.23*air(t,.15,.62),.45,1.63)
    put((.048*air(t,189,720)+.043*air(t,1380,9270)+.045*air(t,55,196)*gust)*(.8+.2*gust),0,1,p)
    for i in range(1040):
        u=span(rand(.012,.053))
        dr=wave(rand(720,5020)*u*(1-5*u))*.38+rng.standard_normal(len(u))
        put(dr*gate(u,.0004)*np.exp(-189*u),rand(0,24),rand(.012,.097),p)
    roar=air(t,105,1800)
    put(roar,0,.074*np.exp(-((t-7.65)/2.36)**2),p)
for at,g in [(1.27,.098),(4.12,.11),(5.95,.21),(11.98,.18),(13.67,.12),(16.77,.17),(18.16,.175),(22.09,.07)]:
    t=span(1.54)
    whoosh=air(t,79,579)*np.exp(-((t-.67)/.33)**2)
    for p in range(2): put(whoosh*(t/1.54 if p else 1-t/1.54),at-.67+.041*p,g,p)
for i in range(21):
    t=span(.54)
    at=12+(TAU*(i+1)/60-.05)*6/2.35
    fire=air(t,142,1920)*np.exp(-((t-.24)/.128)**2)+air(t,2500,8900)*np.exp(-t*70)
    put(fire,at-.27,.075*np.exp(-((at-15.57)/1.36)**2),.24)
t=span(DUR)
mix=np.tanh(.93*mix)*np.minimum(1,t/.026)*np.minimum(1,(24-t)/.51)
peak=np.max(np.abs(mix))
assert np.isfinite(peak) and peak>1e-3 and mix.shape==(2,N_SAMPLES)
wavfile.write('build/audio.wav',SR,(mix.T*(.746*32767/peak)).astype(np.int16))
