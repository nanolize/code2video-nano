"""The Tidal Escapement. Eight bars in 4/4, with three-dimensional foley."""
import sys, wave
import numpy as np
from scipy import signal as sg

SR = 44100
N = SR * 24
R = np.random.default_rng(20417)
pi = np.pi
tau = 2*pi
sin, exp = np.sin, np.exp
mix = np.zeros((N,2))
send = np.zeros_like(mix)
def span(d): return np.arange(round(d*SR))/SR
def hz(key): return 440*2**((key-69)/12)
def rms(a): return np.sqrt(np.mean(a**2))
def curve(t): return .5-.5*np.cos(pi*np.clip(t,0,1))
def band(s,lo,hi):
    return sg.sosfilt(sg.butter(3,[lo,hi],btype='bandpass',fs=SR,output='sos'),s)
def water(t,lo,hi):
    s=band(R.normal(size=len(t)),lo,hi)
    return s/rms(s)
def place(at,s,pan=0,wet=.32):
    i=int(round(at*SR))
    if i>=N: return
    s=s[:N-i]
    if np.ndim(pan): pan=pan[:len(s)]
    theta=(pan+1)*pi*.25
    out=np.column_stack((s*np.cos(theta),s*sin(theta)))
    mix[i:i+len(s)]+=out
    send[i:i+len(s)]+=wet*out

# A struck bell has two near-degenerate modes at the lip, a slower hum
# and inharmonic high partials whose decay time depends on frequency.
def bell(at,key,amp,pan=0,glass=False):
    f=hz(key)
    t=span(4.22 if glass else 6.35)
    sig=np.zeros_like(t)
    modes=[(1,1,1.48),(2.009,.39,.73),(3.008,.18,.41),(5.23,.095,.27),(8.61,.048,.12)] if glass else [
        (.498,.28,1.86),(1,.91,1.46),(1.004,.235,1.31),(1.503,.27,.92),(2.013,.51,.83),
        (2.416,.121,.43),(2.983,.16,.59),(4.167,.21,.34),(5.626,.12,.27),(7.71,.094,.17),
        (10.36,.076,.12),(13.61,.061,.089),(17.03,.04,.051)]
    for ratio,a,dec in modes:
        if f*ratio>11200: continue
        freq=f*ratio
        l=dec*(220/f)**.22
        phi=tau*freq*(t+.000105*(1.-exp(-49*t)))
        sig+=a*sin(phi+R.uniform(-.5,.5))*exp(-t/l)
    sig+=.14*water(t,430,4100 if not glass else 7300)*exp(-74*t)
    sig*=curve(t/.004)*curve((t[-1]-t)/.24)
    place(at,amp*sig,pan,.64 if glass else .54)
    place(at+.372,amp*.118*sig,-pan*.91,.47)

def pad(at,d,keys,amp):
    t=span(d)
    env=curve(t/.95)*curve((d-t)/1.31)
    for j,k in enumerate(keys):
        f=hz(k)
        for side in [-1,1]:
            det=side*R.uniform(.001,.003)
            a=tau*f*t*(1+det)+.09*sin(tau*t*4.41+1.15*j)+R.uniform(0,tau)
            s=sin(a)+.44*sin(2*a+.4)+.23*sin(3*a-.35)+.11*sin(4*a+.22)
            s+=.082*sin(5*a)+.048*sin(a*7)
            place(at,s*env*amp*(.9+.1*sin(t*2.4+j)),side*R.uniform(.37,.93),.42)

def bass(at,key,d,amp):
    t=span(d);a=tau*hz(key)*t+.081*sin(4*t)
    s=sin(a)+.41*sin(2*a+.2)+.127*sin(3*a)+.049*sin(6*a+.6)
    place(at,s*amp*curve(t/.106)*curve((d-t)/.64),.0,.15)
def pulse(at,f,amp,pan=0):
    t=span(2.54)
    s=sin(tau*f*(t+.056*(1-exp(-18*t))))+.21*sin(tau*(f*2.04)*t)*exp(-10*t)
    s+=water(t,55,330)*.35*exp(-t*9)
    place(at,amp*s*curve(t/.011)*exp(-t*2.74)*curve((2.54-t)/.21),pan,.37)

# D minor pentatonic cells expand into a major ninth at the ascent.
for at,key,notes,vol in [(0,26,[50,57,60,65],.032),(3,22,[46,53,57,62],.03),
                         (6,29,[53,57,60,67],.037),(9,24,[48,55,62,64],.032),
                         (12,26,[50,57,62,65],.032),(15,21,[45,52,57,62,67],.037),
                         (18,26,[50,57,62,66,69,76],.044),(21,26,[50,57,64,66,69],.033)]:
    bass(at,key,3.35,.156 if at<15 else .193)
    pad(max(0,at-.38),4.43,notes,vol)
    pulse(at+.034,hz(key),.235 if at in (0,6,12,18) else .135)

theme=[(.07,50,.295,-.23),(1.12,57,.151,.31),(2.23,60,.147,.04),(2.6,57,.081,-.25),
 (3.02,53,.197,-.22),(4.12,55,.14,.18),(4.88,57,.141,.36),(5.61,60,.138,-.23),
 (6.01,65,.218,.124),(6.036,41,.167,-.12),(7.11,67,.127,-.36),(7.89,69,.147,.3),
 (8.64,65,.122,-.134),(9.03,62,.221,.227),(10.12,60,.161,-.241),(10.87,55,.139,.3),
 (11.64,57,.081,-.343),(12.01,50,.251,-.13),(12.044,62,.19,.17),(13.1,65,.151,-.32),
 (13.89,67,.159,.27),(14.61,69,.142,-.08),(15.01,57,.175,.22),(15.75,64,.162,-.33),
 (16.5,69,.159,.22),(17.24,74,.114,-.14),(18.01,38,.207,.07),(18.02,62,.26,-.18),
 (18.061,69,.154,.32),(19.12,76,.103,-.31),(19.87,74,.176,.25),(20.63,69,.137,.031),
 (21.,66,.187,-.163),(21.77,64,.121,.21),(22.48,62,.191,-.06)]
for event in theme: bell(*event)
for i,chord in enumerate([[65,69,72,77,74,72,69,67],[67,72,74,79,76,74,72,67],
                          [62,69,74,77,81,79,77,74],[69,74,76,81,83,81,76,74]]):
    for j,key in enumerate(chord):
        bell(6.18+3*i+j*.375,key,.038+(.014 if j%2==0 else 0),.66*sin(i+j*1.22),True)
for i,k in enumerate([62,66,69,74,76,81,86,88]):
    bell(18.06+.114*i,k,.046,.71*sin(i*1.44),True)

# Stereo current and distant low-frequency pressure fluctuations.
t=span(24)
for side in (-1,1):
    bed=water(t,32,141)*.027+water(t,173,689)*.0098+water(t,861,4600)*.0025
    place(0,bed*(.94+.19*sin(t*1.54+side)+.16*sin(.371*t)),side*.91,.07)
place(0,(sin(2*pi*36.72*t+.885*sin(t*.42))+.16*sin(tau*110.105*t))*.039,.0,.07)
# Strikes of the escapement and paired, alternately panned hydraulic surges.
for j in range(16):
    s=span(.46)
    a=R.uniform(121,226)
    knock=sin(tau*a*s)+.47*sin(3.56*tau*a*s)+.21*sin(6.76*tau*a*s)
    knock+=water(s,300,2450)*.76*exp(-107*s)
    place(.154+j*.375,knock*curve(s/.0017)*exp(-24*s)*(.074 if j%2==0 else .046),.56*(-1)**j,.36)
for at,pan in [(.33,-.84),(1.48,.81),(2.68,-.71),(3.62,.78),(4.93,-.81)]:
    s=span(1.48)
    whoosh=water(s,63,284)*.049+water(s,350,1280)*.008
    wob=tau*(85*s+5*sin(2.1*s))+.32*sin(20*s)
    whoosh+=.062*sin(wob)+.017*sin(2.03*wob)
    place(at,whoosh*curve(s/.52)*curve((1.48-s)/.889),pan,.21)

def fizz(mid,pan,count,spread):
    for i in range(count):
        at=R.normal(mid,spread)
        if not 0<=at<24: continue
        f=exp(R.uniform(np.log(338),np.log(2700)))
        d=R.uniform(.063,.156)
        s=span(d)
        phase=tau*f*(s+.19*s*s/d)
        wavelet=sin(phase)*exp(-s*5/d)*curve(s/.0025)*curve((d-s)/.01)
        place(at,wavelet*R.uniform(.012,.059),np.clip(pan+R.uniform(-.29,.29),-1,1),.44)
for args in [(1.81,-.57,69,.45),(1.94,.68,48,.33),(3.92,.57,67,.55),(5.73,-.47,52,.39),
             (9.8,.55,43,.62),(12.21,-.31,47,.292),(13.1,.49,42,.5),(18.96,.47,34,.58),(20.24,-.48,28,.47)]:
    fizz(*args)
# Approaching propeller, Doppler shift and the wing sweeps close to the camera.
s=span(5.41)
phase=tau*(93*s-1.87*s**2)
rotor=sin(phase)+.39*sin(2.01*phase)+.18*sin(4*phase)
rotor=rotor*(.7+.29*sin(phase*.123))+water(s,84,650)*.298
place(6.07,.117*rotor*curve(s/3.51)*curve((5.41-s)/1.65),np.tanh(s-2.85)*.83,.23)
for at,pan,d in [(8.21,-.29,.76),(10.64,.45,1.03),(11.19,-.51,.87),(11.53,.62,.81),
                 (13.51,-.58,1.42),(14.94,.51,1.35),(16.15,-.36,1.25)]:
    s=span(d)
    jet=water(s,162,864)+.218*water(s,730,2480)
    place(at,.041*jet*curve(s/(d*.49))*curve((d-s)/(d*.5)),pan*np.cos(pi*s/d),.36)
# A gradually accelerating turbine and a reversed peal which resolves on the sun.
s=span(6.28)
a=tau*(.72*s+.226*s**2)
for side in [-1,1]:
    p=tau*hz(57)*s+side*(.34*s+.7*sin(a))
    shimmer=sin(p)+.56*sin(p*2)+.25*sin(p*3)+.11*sin(p*5)
    shimmer*=.77+.23*sin(a)
    place(11.86,.048*shimmer*curve(s/5.39)*curve((6.28-s)/.53),side*.64,.77)
s=span(2.56)
for side in [-1,1]:
    place(15.47,(water(s,150,930)+.24*water(s,900,4200))*.065*curve(s/2.48)**2*curve((2.56-s)/.38),side*.75,.35)
    swell=sum(sin(tau*hz(k)*s+side*.91*s) for k in [62,69,76,81])
    place(15.44,.032*swell*curve(s/2.49)**2*curve((2.56-s)/.26),side*.474,.76)
s=span(5.72)
for side in [-1,1]:
    place(17.84,(water(s,65,483)*.741+water(s,1350,9200)*.248)*.062*curve(s/.32)*exp(-s*.72),side*.91,.43)

# Cross-coupled early reflections and a frequency-dependent diffuse tail.
for ch in [0,1]:
    s=span(3.87)
    impulse=(.64*water(s,103,1479)*exp(-s*1.601)+.37*water(s,660,7900)*exp(-s*3.3))*curve((s-.047)/.12)
    impulse/=np.sqrt(np.sum(impulse**2))
    source=send[:,ch]*.93+send[:,1-ch]*.31
    mix[:,ch]+=.82*sg.fftconvolve(source,impulse)[:N]
    for delay,level in [(.063,.26),(.116,.21),(.247,.174)]:
        n=int(SR*delay*(1+.077*ch))
        mix[n:,ch]+=send[:-n,1-ch]*level
for ch in [0,1]:
    mix[:,ch]=band(mix[:,ch],25,16300)
mix*=(curve(t/.076)*curve((24.-t)/1.27))[:,None]
mix=np.tanh(.173*mix/rms(mix))
mix*=.827/np.max(abs(mix))
print('Score',N,'samples/ch | dBFS peak, RMS',20*np.log10(np.max(abs(mix))),20*np.log10(rms(mix)))
with wave.open(sys.argv[1],'wb') as wav:
    wav.setparams((2,2,SR,N,'NONE',''))
    wav.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
