"""Original three-bar cue in D pentatonic. All sources are oscillators or filtered noise."""
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

fs=44100
n=fs*9
tau=2*np.pi
rng=np.random.default_rng(3024)
clock=np.arange(n)/fs
music=np.zeros((n,2))
lake=np.zeros_like(music)
def add(bus,start,mono,pan):
    i=int(start*fs)
    count=min(n-i,len(mono))
    if count>0:
        bus[i:i+count]+=mono[:count,None]*np.sqrt([.5-.5*pan,.5+.5*pan])
def band(size,lo,hi):
    filt=signal.butter(2,[lo,hi],btype='bandpass',fs=fs,output='sos')
    v=signal.sosfilt(filt,rng.standard_normal(size))
    return v/(np.std(v)+1e-9)
def ease(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

# Small waves, wind at the waterline, individual bubbles with rising resonance.
for ch,pan in enumerate((-.83,.83)):
    v=band(n,120,470)*.45+band(n,470,1650)*.25+band(n,1750,6100)*.16
    ebb=.65+.16*np.sin(3.5*clock+ch*1.9)+.19*np.cos(5*clock+ch*2.1)
    add(lake,0,v*ebb*.041,pan)
for _ in range(68):
    t=clock[:int(fs*rng.uniform(.08,.58))]
    v=band(len(t),rng.uniform(280,700),rng.uniform(1150,5300))
    add(lake,rng.uniform(0,9),v*(np.sin(t*np.pi/t[-1])**2)*rng.uniform(.0015,.008),rng.uniform(-1,1))
for _ in range(118):
    t=clock[:int(fs*.14)]
    f=rng.uniform(420,2300)
    wave=np.sin(tau*f*(t+.00087*np.expm1(-t*146)))*np.exp(-t*rng.uniform(41,108))
    add(lake,rng.uniform(0,9),wave*ease(t/.003)*rng.uniform(.003,.019),rng.uniform(-.9,.9))
lake*= (1-.53*ease((clock-2.5)/.9)+.27*ease((clock-5.7)/1.25))[:,None]
def hz(midi):return 440*2**((midi-69)/12)

# The wood strike has a short, pitch-bent transient and a bell-like tail.
def mallet(at,midi,level,pan,ring):
    freq=hz(midi);t=clock[:int(3.35*fs)]
    sound=np.zeros_like(t)
    for ratio,ampl,decay in [(1,1,.52),(2.002,.29,.287),(3.015,.118,.174),(4.117,.132,.087),(5.43,.053,.061),(7.012,.032,.052)]:
        phase=tau*freq*ratio*(t-.00014*np.exp(-t*113))
        sound+=ampl*np.sin(phase)*np.exp(-t/(decay*ring))
    sound+=.12*band(len(t),850,3400)*np.exp(-t*103)
    sound*=ease(t/.004)*ease((t[-1]-t)/.4)
    add(music,at,sound*level*.23,pan)
for cue in [
    (.14,62,.96,-.19,1.54),(.887,69,.72,.32,1.23),(1.462,74,.48,.02,1.42),
    (2.237,71,.54,-.44,1.16),(2.75,69,.27,.44,1.16),
    (3.015,54,.86,-.18,.82),(3.396,62,.69,.19,.85),(3.781,66,.68,-.36,.86),
    (4.503,69,.82,.27,.98),(4.881,76,.42,.43,1.15),(5.257,74,.57,-.39,1.29),
    (6.003,50,.96,-.12,1.81),(6.064,69,.59,.22,1.55),(6.764,66,.47,-.33,1.48),
    (7.483,74,.72,.04,1.76),(7.522,81,.195,.35,1.65)]:
    mallet(*cue)
# Detuned airy strings swell into the last chord.
for start,stop,notes,amp in [
    (0,3.98,[38,45,57,64,66],.041),(2.49,6.74,[35,42,54,62,69],.036),
    (5.46,9.17,[38,45,50,57,66,76],.061)]:
    t=clock[:int((stop-start)*fs)]
    env=ease(t/1.3)*ease((stop-start-t)/1.58)
    for j,midi in enumerate(notes):
        for side in (-1,1):
            p=tau*hz(midi)*t*(1+side*.00176)+rng.uniform(0,tau)+.09*np.sin(tau*.38*t+j)
            body=np.sin(p)+.19*np.sin(p*2.002)+.074*np.sin(3*p)
            add(music,start,env*body*amp*(.84**j),side*.58)
# Independent early reflections, then exponentially decaying diffuse tails.
dry=music.copy()
for i in range(2):
    t=clock[:int(2.52*fs)]
    ir=band(len(t),180,4600)*np.exp(-t*3.53)*ease((t-.036)/.079)
    ir*=.32/np.sqrt(np.sum(ir*ir))
    for dt,g in [(.036+i*.006,.147),(.079-i*.009,.107),(.19+i*.023,.084),(.377-i*.029,.09)]:
        ir[int(fs*dt)]+=g
    music[:,i]+=signal.fftconvolve(dry[:,1-i],ir)[:n]
mix=(music+lake)*(ease(clock/.082)*ease((9-clock)/.78))[:,None]
mix=np.tanh(mix*2.5)
mix*=.464/np.abs(mix).max()
wavfile.write(sys.argv[1],fs,np.round(mix*32767).astype('<i2'))
