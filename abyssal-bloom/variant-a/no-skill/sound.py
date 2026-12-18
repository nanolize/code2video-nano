"""A twelve-second stereo score. All sources and reverberation are synthesized."""
import numpy as np
from scipy import signal
from scipy.io.wavfile import write

SR=44100
TAU=2*np.pi
def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)

def score(path):
    rng=np.random.default_rng(21935)
    N=12*SR
    t=np.arange(N)/SR
    stereo=np.zeros((N,2))
    def pan(x,p):
        return np.column_stack((x*np.sqrt(.5-.5*p),x*np.sqrt(.5+.5*p)))
    def noise(n,band):
        filt=signal.butter(3,band,fs=SR,btype='bandpass',output='sos')
        w=signal.sosfilt(filt,rng.standard_normal(n))
        return w/np.std(w)
    def hz(note):return 440*2**((note-69)/12)
    a=smooth((t-3.3)/1.33)
    b=smooth((t-7.25)/1.58)
    # The two stereo channels share the slow surge, with separate eddies.
    water=np.zeros_like(stereo)
    for band,level in [([28,135],.072),([150,415],.026),([460,1260],.008),([1310,3300],.002)]:
        common=noise(N,band)
        for ch in range(2):
            swell=.79+.19*np.sin(t*2.31+ch)+.116*np.sin(t*4.1+band[1])
            water[:,ch]+=level*swell*(.76*common+.53*noise(N,band))
    water*=(1.18-.68*a+.24*b)[:,None]
    # Slowly beating diatonic choral partials
    def pad(notes,envelope,amount):
        nonlocal stereo
        for i,n in enumerate(notes):
            f=hz(n)
            phase=rng.uniform(0,TAU)
            for sign in (-1,1):
                phi=TAU*t*f*(1+sign*.00165)+phase+sign*.35+.23*np.sin(1.8*t+i)
                wave=np.sin(phi)+.16*np.sin(2*phi+.12)+.052*np.sin(3*phi)
                env=(.83+.17*np.sin(t*2.41+phase))
                stereo+=pan(wave*env*envelope*amount/(1+i*.28),sign*.49)
    pad([38,45,54,61,64,69],(1-a)*(.76+.24*np.sin(t*1.54-1.)),.091)
    pad([35,42,50,57,61],a*(1-b),.062)
    pad([31,38,47,54,57],b*(1-smooth((t-9.14)/1.75)),.101)
    pad([38,45,50,54,61,64],smooth((t-9.09)/1.59),.104)
    # A soft, inharmonic mallet. Partial decay is faster at high frequencies.
    def chime(at,note,level,p,duration,attack):
        j=round(at*SR)
        u=t[:min(round(duration*SR),N-j)]
        tone=np.zeros_like(u)
        for ratio,amp in [(1,1),(2.003,.37),(3.015,.139),(4.19,.036)]:
            ph=TAU*hz(note)*ratio*(u+.00032*(1-np.exp(-u*17)))
            tone+=amp*np.sin(ph)*np.exp(-4.8*(1+.33*(ratio-1))*u/duration)
        tone*=smooth(u/attack)*smooth((duration-u)/.28)
        stereo[j:j+len(u)]+=pan(tone*level,p)
    for i,n in enumerate([78,81,85,88,86,81,78,76,81,85,90,88,81]):
        chime(.18+i*.277,n,.025+.008*np.cos(i*2.),np.sin(i*1.7)*.81,2.67,.31)
    for i,(at,n) in enumerate([(3.95,74),(4.34,81),(4.56,85),(5.12,78),(5.77,73),
                                (6.1,69),(6.53,76),(6.82,81),(7.48,78),(8.08,74)]):
        chime(at,n,.122 if i%3==0 else .077,.68*np.sin(i*2.1-.82),2.94,.016)
    chime(9.46,69,.063,-.23,2.54,.09)
    chime(10.08,78,.039,.58,1.92,.144)
    # A breathy ascending call, bending back towards the fifth
    for when,length,start,end,p in [(3.63,3.02,204,344,-.43),(5.94,2.98,264,156,.39)]:
        j=int(when*SR)
        u=t[:int(length*SR)]/length
        f=start+(end-start)*smooth(u*1.43)+33*np.sin(np.pi*u)+2.2*np.sin(51*u)
        ph=TAU*np.cumsum(f)/SR
        call=(np.sin(ph)+.29*np.sin(2*ph)+.082*np.sin(3*ph))*.073*np.sin(np.pi*u)**2
        stereo[j:j+len(u)]+=pan(call,p+.2*np.sin(5*u))
    # Stereo early reflections followed by a diffuse band-limited tail.
    for ch in range(2):
        u=t[:int(2.62*SR)]
        ir=noise(len(u),[180,5400])*np.exp(-2.37*u)*smooth((u-.031)/.064)
        ir=ir/np.linalg.norm(ir)
        wet=signal.fftconvolve(stereo[:,ch],ir)[:N]
        for delay,amp in [(.197+.013*ch,.24),(.433-.039*ch,.17),(.631,.115)]:
            n=int(delay*SR)
            wet[n:]+=stereo[:-n,ch]*amp
        stereo[:,ch]+=wet*.59
    mix=stereo+water
    mix=signal.sosfilt(signal.butter(2,27,'highpass',fs=SR,output='sos'),mix,axis=0)
    mix*= (smooth(t/.27)*smooth((12.-t)/1.14))[:,None]
    mix=np.tanh(1.24*mix)
    write(path,SR,np.rint(mix*(.596*32767/np.max(np.abs(mix)))).astype('<i2'))
