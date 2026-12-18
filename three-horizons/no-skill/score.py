"""Original 12-second miniature in D major. All times are in seconds."""
import wave
import numpy as np
from scipy import signal

RATE = 44100
TAU = np.pi*2

def ease(t, a, b):
    k = np.clip((t-a)/(b-a),0.,1.)
    return k*k*(3.-2.*k)

def hz(note):
    return 440.*2**((note-69)/12)

def synth(path):
    rng = np.random.default_rng(1703)
    t = np.arange(12*RATE,dtype=np.float64)/RATE
    bus = np.zeros((len(t),2))
    def add(y,pan):
        bus[:,0] += y*np.sqrt(.5-.5*pan)
        bus[:,1] += y*np.sqrt(.5+.5*pan)

    def noise(lo,hi):
        filt = signal.butter(2,[lo,hi],btype='bandpass',fs=RATE,output='sos')
        y = signal.sosfilt(filt,rng.standard_normal(len(t)))
        return y/np.std(y)

    def chord(notes, gain, window, partials, swell):
        for k,note in enumerate(notes):
            for detune,side in [(-.0018,-.66),(.0019,.66)]:
                phi = rng.uniform(0,TAU)
                phase = t*TAU*hz(note)*(1+detune)+phi+.28*np.sin(t*2.3+phi)
                tone = np.zeros_like(t)
                for j,weight in enumerate(partials):
                    tone += weight*np.sin(phase*(j+1)+.07*j)*(
                        1. if j==0 else swell**(.36*j))
                amp = .78+.22*np.sin((1.6+.11*k)*t+phi)
                add(tone*window*gain*amp/(1+.155*k),side)

    # Equal-power crossfades share the two edit centers.
    x = ease(t,3.26,4.74)*np.pi/2
    y = ease(t,7.26,8.74)*np.pi/2
    warm = np.cos(x)*ease(t,0.,.58)
    high = np.sin(x)*np.cos(y)
    sea = np.sin(y)
    swell = .33+.67*np.sin(.73*t)**2
    chord([38,45,50,54,57,64],.127,warm*(.6+.4*swell),
          [1,.51,.34,.21,.132,.08,.046,.022,.008],swell)
    chord([43,50,59,62,66,69],.096,high,[1,.21,.12,.064,.048,.045],.76)
    chord([35,42,47,54,57,62],.128,sea,[1,.39,.13,.06],.63)
    # Wind, distant breakers and the hiss of retreating water.
    for s in [-.85,.85]:
        breath = .71+.22*np.sin(t*2.53+s)+.07*np.cos(t*5.6)
        add(noise(110,765)*.036*high*breath+noise(1000,3800)*.009*high,s)
        wavelet = .5+.5*np.cos(3.12*(t-8.73)+s*.23)
        add((.026+.045*wavelet)*noise(28,190)*sea,s)
        add(noise(380,3900)*(.009+.028*wavelet**2)*sea,s)
        add(noise(130,620)*.012*warm,s)

    # A rising A-D-E motif returns in a lower, slower bell register.
    def bell(onset, note, level, side, decay):
        u = t[int(RATE*onset):]-onset
        z = np.zeros_like(t)
        v = z[-len(u):]
        for partial,amp in [(1,1),(2.003,.34),(3.008,.13),(4.17,.055),(5.38,.035)]:
            v += amp*np.sin(TAU*hz(note)*partial*u)*np.exp(-u*partial**.56/decay)
        v *= level*ease(u,0,.031)
        add(z,side)
    for event in [(1.28,57,.052,-.2,1.18),(2.35,62,.051,.38,1.08),
                  (3.75,81,.09,-.5,1.3),(4.29,86,.058,.48,1.56),
                  (4.83,88,.053,.23,1.14),(5.83,78,.063,-.4,1.17),
                  (6.35,83,.049,.4,1.22),(7.14,81,.049,-.14,1.26),
                  (8.09,69,.13,-.42,1.86),(8.88,74,.094,.52,1.32),
                  (9.69,76,.074,.12,1.21),(10.37,71,.097,-.32,1.42)]:
        bell(*event)
    # Two decorrelated, softly damped impulse responses.
    dry = bus.copy()
    for i in range(2):
        u = t[:int(RATE*2.65)]
        ir = rng.standard_normal(len(u))*np.exp(-3.1*u)*ease(u,.024,.081)
        ir = signal.sosfilt(signal.butter(2,5300,fs=RATE,output='sos'),ir)
        ir *= .31/np.linalg.norm(ir)
        bus[:,i] += signal.fftconvolve(.74*dry[:,i]+.26*dry[:,1-i],ir)[:len(t)]
    bus *= (ease(t,0,.16)*(1.-ease(t,11.18,11.985)))[:,None]
    bus = .86*np.tanh(.193*bus/np.std(bus))
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,RATE,len(t),'NONE','uncompressed'))
        out.writeframes(np.round(bus*32767).astype('<i2').tobytes())
