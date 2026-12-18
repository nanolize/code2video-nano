"""Heliostat. Sixteen bars at 160 bpm, written and synthesized for the flight."""
import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys

sr = 44100
duration = 24
N = duration * sr
rng = np.random.default_rng(7168)
mix = np.zeros((N, 2))
hall = np.zeros_like(mix)
tau = np.pi * 2
def times(d):
    return np.arange(round(d*sr))/sr
def hz(key):
    return 440.0 * 2.**((key-69)/12.)
def fade(t, length):
    return .5-.5*np.cos(np.pi*np.clip(t/length,0,1))
def filt(x, band, mode='bandpass', poles=2):
    return signal.sosfilt(signal.butter(poles,band,mode,fs=sr,output='sos'),x)
def noise(t, low, high):
    y=filt(rng.standard_normal(len(t)),[low,high])
    return y/(y.std()+1e-10)
def send(s,y,pan=0.,wet=.3):
    start=round(s*sr)
    begin=max(0,-start)
    n=min(len(y),N-start)
    if begin>=n: return
    p=(pan+1)*np.pi*.25
    src=np.stack([y*np.cos(p),y*np.sin(p)],axis=1)[begin:n]
    mix[start+begin:start+n]+=src
    hall[start+begin:start+n]+=wet*src

# Section models. Each player has independent onset, vibrato, tuning, and bow noise.
def strings(at,key,duration,level,pan=0,short=False):
    atk=.028 if short else min(.42,duration*.35)
    release=.115 if short else .42
    t=times(duration+release)
    f=hz(key)
    for k in range(3 if short else 5):
        cents=rng.uniform(-7,7)
        amount=.002 if short else .0044
        phase=t*f*2.**(cents/1200)+rng.random()
        phase+=amount*f/32*np.sin(t*tau*rng.uniform(4.35,5.64)+rng.random()*tau)
        phase+=.00188*f*np.sin(.8*t+rng.random()*tau)
        phase-=f*.00024*(1-np.exp(-t/.033))
        v=signal.sawtooth(phase*tau, .865+.065*rng.random())
        v+=.32*np.sin(phase*tau)+.041*noise(t,1300,5100)
        v=filt(v,min(6300,1060+2.6*f),'lowpass')
        v+=.48*filt(v,[370,515])+ .31*filt(v,[1020,1330])
        e=fade(t,atk)*(1-fade(t-duration,release))
        if short:
            e*=.43+.95*np.exp(-t/.117)
        else:
            e*=.71+.31*np.sin(t/duration*2.38)+.038*np.sin(13.*t+k)
        send(at+rng.uniform(-.014,.009),level*v*e/(1.57 if short else 2.25),np.clip(pan+(k-1.5)*.204,-1,1),.46)
def horn(at,key,duration,level,pan=0,edge=.58):
    # Lip pressure excites upper partials later than the fundamental.
    t=times(duration+.33)
    a=min(duration*.29,.195)
    env=fade(t,a)*(1.-fade(t-duration,.328))
    for part in range(3):
        f=hz(key+rng.normal(0,.044))
        phase=f*t+.00037*f*np.exp(-t/.08)+.000119*f*np.sin(tau*rng.uniform(4.4,5.5)*t+part)
        phase=phase*tau+rng.normal(0,.5)
        breath=(.23+edge*fade(t,a+.15))*(1.-fade(t-duration,.28))*(.79+.17*np.cos(3.9*t))
        v=np.sin(phase)+breath*(.77*np.sin(2*phase)+.62*np.sin(3*phase+.18))
        v+=breath**2*(.61*np.sin(4*phase+.41)+.44*np.sin(5*phase)+.36*np.sin(6*phase))
        v+=breath**3*(.26*np.sin(7*phase)+.2*np.sin(8*phase+.31)+.23*np.sin(9*phase))
        v+=.026*noise(t,180,950)
        send(at+part*.009,level*.42*env*v,pan+.182*(part-1),.47)
def sub(at,key,d,lvl):
    t=times(d+.276)
    p=tau*hz(key)*t
    v=np.sin(p)+.328*np.sin(p*2)+.16*np.sin(p*3+.18)+.065*np.sin(p*5)
    env=fade(t,.071)*(1-fade(t-d,.257))*(.78+.22*np.cos(tau*t/.75))
    send(at,lvl*env*v,0,.028)
def timpani(at,key,level,pan=0,wide=False):
    d=2.77 if wide else 1.36
    t=times(d)
    p=tau*(hz(key)*t+(1.27 if wide else .98)*(1-np.exp(-t*35)))
    v=np.sin(p)*np.exp(-t*5.72/d)
    for ratio,partial in [(1.485,.47),(1.984,.3),(2.44,.14),(3.04,.1),(4.112,.09)]:
        v+=partial*np.sin(p*ratio)*np.exp(-t*ratio*7.04/d)
    v+=.22*noise(t,81,248)*np.exp(-t*19)+.098*noise(t,514,2161)*np.exp(-t*52)
    v*=level*fade(t,.004)*(1-fade(t-d+.11,.105))
    send(at,v,pan,.45 if wide else .29)
def glint(at,key,level,pan):
    t=times(2.5)
    v=np.zeros_like(t)
    for ratio,m in [(1,.78),(2.01,.31),(2.99,.26),(4.08,.18),(5.79,.082)]:
        v+=m*np.sin(hz(key)*tau*t*ratio)*np.exp(-t*(1.9+.46*ratio))
    send(at,level*fade(t,.004)*v,pan,.91)

# Sustained violas, cellos and high desk, over an open fifth in the bass.
chords=[
(0.,3.,26,[38,45,50,53,64]),
(3.,3.,22,[41,46,50,57,65]),
(6.,3.,29,[41,48,52,57,67,69]),
(9.,3.,24,[36,43,50,55,64,67]),
(12.,1.5,26,[38,45,53,57,64]),
(13.5,1.5,26,[38,46,50,58,65]),
(15.,1.5,19,[38,43,50,58,67]),
(16.5,1.5,24,[40,43,50,55,67,70]),
(18.,3.,26,[38,45,50,57,64,66,74]),
(21.,2.88,26,[38,45,52,57,62,66,69])]
for i,(at,d,bass,notes) in enumerate(chords):
    sub(at,bass,d-.16,.335 if at>=6 else .27)
    for j,note in enumerate(notes):
        gain=[.11,.108,.141,.116,.072,.073,.101,.119,.157,.13][i]*(.73 if note>65 else 1)
        strings(at-.112,note,d+.062,gain,(j%3-1)*.4)
    # Low brass fanfare
    if at in (0,3,6,9,12,15,16.5,18,21):
        horn(at-.038,bass+12,d*.86,.11 if at<6 else .159,-.32,.82)
        horn(at-.036,notes[1],d*.78,.082,.39,.69)
        if at in (6,9,18,21):
            horn(at+.013,notes[2],d*.87,.102,.12,.86)
# Ascending horn call answered by divided strings
for at,note,beats in [(1.5,50,2.51),(2.625,52,1.03),(3,53,4),(4.5,57,2.39),(5.438,60,1.46),
                      (6,62,3.45),(7.313,60,1.37),(7.875,57,2.73),(9,55,2.81),(10.125,52,1.77),(10.875,50,2.67),
                      (15,50,1.68),(15.75,55,1.76),(16.5,58,1.72),(17.25,60,1.7),
                      (18,62,3.85),(19.5,64,1.96),(20.25,66,1.82),(21,69,3.55),(22.5,62,2.99)]:
    length=beats*.375
    horn(at-.045,note,length,.129 if at<6 else .154,.08,.72)
    if at>=6: strings(at-.1,note+12,length+.061,.087,-.34)
# Spiccato ostinato, changing to double subdivisions in the fly-through.
for bar,notes in enumerate([
 [38,45,50,45],[38,45,53,50],[34,41,50,46],[34,46,53,57],
 [41,48,53,57],[41,48,57,60],[36,43,50,55],[36,43,52,55],
 [38,45,50,53],[38,46,50,53],[31,43,50,55],[36,43,52,58],
 [38,45,50,57],[38,45,54,57],[38,45,52,57]]):
    count=8 if 8<=bar<=11 or bar==3 else 4
    for k in range(count):
        beat=1.5/count
        note=notes[[0,1,0,2,0,1,3,2][k] if count==8 else k]
        if bar<2 and k%2: continue
        level=(.19 if k%4==0 else .124)*(.66 if bar<2 else 1.)
        strings(bar*1.5+k*beat,note,.66*beat,level,(-1)**k*.33,True)
        if 8<=bar<=11: strings(bar*1.5+k*beat+.011,note+12,.48*beat,level*.68,.31,True)

for i in range(15):
    time=i*1.5
    key=[33,33,34,34,29,29,31,31,33,33,31,31,26,33,26][i]
    down=i%4==0
    timpani(time,key,.81 if down else .48,0,down)
    if down:
        timpani(time+.026,key+12,.39,-.31,True)
    if 1<=i<=11:
        timpani(time+.749,key+7,.351,.24)
    if i in (3,5,7,8,9,10,11):
        timpani(time+1.119,key+12,.29,-.42)
        timpani(time+1.308,key+7,.199,.32)

for j,key in enumerate([69,76,81,84,88,84,81,76,72,67,72,79,83,79]):
    glint(6.29+j*.334,key,.063, .74*np.sin(j*1.5))
for j,key in enumerate([74,81,86,90,97]):
    glint(18.02+j*.748,key,.068,.57*np.sin(4*j))

# Corona, magnetic resonance and passing spars. Moving sources change pitch and azimuth.
def wind(at,d,l,h,g,pan):
    t=times(d)
    v=noise(t,l,h)*np.sin(t*np.pi/d)**2
    send(at,g*v,pan,.26)
def passby(at,d,level,side,base,bright=False):
    t=times(d)
    u=t/d
    env=np.sin(np.pi*u)**2*np.exp(-np.abs(u-.52)*4.5)
    pan=.83*side*np.tanh(7.4*(u-.49))
    f=base*(1.-.39*np.tanh(8.*(u-.46)))
    phi=tau*np.cumsum(f)/sr
    v=.41*np.sin(phi)+.22*np.sin(phi*2.009)+.71*noise(t,150,634)
    v+=.26*noise(t,1240,4590)
    if bright: v+=.24*np.sin(6*phi)+.096*noise(t,4400,9900)
    send(at-d*.5,level*env*v,pan,.35)
for side in (-1,1):
    wind(-3,12,30,134,.087,side*.71)
    wind(-1.5,7.59,314,1365,.03,side)
    wind(1.59,3.4,1901,6271,.018,side)
    wind(11.6,6.91,62,290,.079,side*.8)
    wind(16.8,8.44,500,2200,.022,side)
for i in range(9):
    passby(.31+i*.548,.72,.117,(-1)**i,102+4*i)
for i,at in enumerate([13.48,14.21,14.97,15.64,16.35,17.14,17.73]):
    passby(at,.927,.211,(-1)**i,177+i*11,True)
# Expanding metallic crescendi and pressure waves mark the three changes of scale
for at in (6,12,18):
    for side in (-1,1):
        t=times(3.51)
        f=54*2**(3*t/3.51)
        s=np.sin(tau*np.cumsum(f)*(1+.009*side)/sr)
        env=fade(t,3.31)**3*(1-fade(t-3.27,.24))
        send(at-3.34,env*(.041*s+.036*noise(t,250,2000)+.022*noise(t,3700,9700)),side*.84,.52)
        t=times(3.88)
        crash=fade(t,.02)*np.exp(-t*1.54)
        send(at-.033,.064*crash*(noise(t,3648,10500)+.86*noise(t,770,3700)),side*.88,.61)
    t=times(2.47)
    send(at,.388*np.sin(tau*(28*t+4.8*(1.-np.exp(-6*t))))*fade(t,.02)*np.exp(-t*1.72),.0,.064)
passby(5.85,1.6,.28,1,78)
passby(7.57,1.67,.116,-1,372,True)
passby(17.54,1.24,.24,1,133,True)

# Decorrelated impulse responses with early reflections and shorter high-frequency decay.
for ch in range(2):
    t=times(3.28)
    tail=rng.standard_normal(len(t))*np.exp(-t*2.08)*fade(t-.026,.057)
    tail=filt(tail,4100,'lowpass')+.74*filt(tail,1000,'lowpass')
    tail/=np.sqrt((tail**2).sum())
    for delay,lvl in [(.027,.25),(.044,.197),(.077,.15),(.11,.14)]:
        tail[int((delay+rng.uniform(-.003,.003))*sr)]+=lvl
    wet=hall[:,ch]+.34*hall[:,1-ch]
    mix[:,ch]+=.68*signal.fftconvolve(wet,tail)[:N]
    mix[:,ch]=filt(mix[:,ch],23,'highpass')
# Stereo linked mastering. Keep transient headroom for the AAC reconstruction.
t=times(24)
mix*=(fade(t,.052)*(1-fade(t-22.85,1.147)))[:,None]
rms=np.sqrt(np.mean(mix**2))
mix=np.tanh(mix*(.217/rms))
mix*=.786/np.max(np.abs(mix))
print('PCM', mix.shape, 'peak %.3f dBFS, RMS %.3f dBFS' % tuple(20*np.log10([np.abs(mix).max(),np.sqrt(np.mean(mix**2))])))
assert mix.shape==(1058400,2) and np.isfinite(mix).all()
wavfile.write(sys.argv[1],sr,mix.astype(np.float32))
