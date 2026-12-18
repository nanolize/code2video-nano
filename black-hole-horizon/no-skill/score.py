"""Horizon, 80 bpm in D. All sources and the hall response are synthesised here."""
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

sr = 44100
n = sr * 24
pi = np.pi
tau = 2*pi
rng = np.random.default_rng(97141)
bus = np.zeros((n, 2))
air = np.zeros_like(bus)
sub = np.zeros_like(bus)
def timeline(t):
    return np.arange(round(sr*t))/sr
def smooth(x):
    u=np.clip(x,0,1)
    return u*u*(3-2*u)
def hz(key):
    return 440*2**((key-69)/12)
def center(x):
    return x/(np.sqrt(np.mean(x*x))+1e-12)
def band(t,lo,hi,order=2):
    sos=signal.butter(order,[lo,hi],'bandpass',fs=sr,output='sos')
    return center(signal.sosfilt(sos,rng.normal(size=len(t))))
def pan_add(track,at,x,pan=0):
    i=round(at*sr)
    y=x*(.5-.5*pan)**.5
    z=x*(.5+.5*pan)**.5
    j=max(0,-i)
    k=min(len(x),n-i)
    track[i+j:i+k,0]+=y[j:k]
    track[i+j:i+k,1]+=z[j:k]

def ensemble(at,length,key,loud,kind='strings',attack=.5,release=.6,seat=0,count=5):
    brass=kind=='brass'
    short=kind=='bow'
    t=timeline(length)
    f=hz(key)
    # Each player takes a separate breath/bow, with independently wandering pitch.
    for i in range(count):
        pos=seat+(.14 if brass else .31)*(2*(i+.5)/count-1)
        env=smooth(t/(attack*rng.uniform(.8,1.17)))*smooth((length-t)/(release*rng.uniform(.82,1.14)))
        mod=rng.uniform(0,tau)
        vib=np.sin(tau*t*rng.uniform(4.42,5.56)+mod+.24*np.cos(6.3*t))
        dev=.0014 if brass else .0032
        pitch=1+rng.normal()*dev+dev*(.36*band(t,.45,3.2)+vib*smooth(t/.39))
        pitch-=np.exp(-t*(14 if brass else 27))*rng.uniform(.005,.024)
        theta=tau*f*np.cumsum(pitch)/sr+rng.uniform(0,tau)
        if brass:
            breath=.74+.19*np.sin(pi*t/length)+.07*np.cos(4.75*t+mod)
            env*=breath
            # Low brass lip oscillator with a rising spectral peak in the bell.
            amps=[1,.86,.65,.48,.34,.28,.24,.185,.132,.12,.1,.082,.075,.052,.034,.031,.027,.02]
        else:
            env*=.85+.10*np.sin(4.1*t+mod)+.05*vib
            if short:env*=np.exp(-3.8*t)
            amps=[1,.53,.42,.26,.24,.21,.144,.155,.12,.088,.08,.05,.054,.044,.038,.029]
        voice=0
        for j,a in enumerate(amps,1):
            partial=f*j
            if partial>10500:break
            if brass:
                ring=.7+.48*np.exp(-((partial-515)/290)**2)
                gain=ring if j<3 else ring*(.04+.96*env**1.8)
            else:
                gain=.69+.35*np.exp(-((partial-590)/200)**2)+.39*np.exp(-((partial-2250)/670)**2)
                gain*=np.exp(-partial/6100)*rng.uniform(.8,1.18)
            voice+=a*gain*np.cos(j*theta+.21*rng.normal())
        voice+=band(t,430 if brass else 1500,3720 if brass else 8700)*(.018+.028*np.exp(-t*10))
        pan_add(bus,at+rng.uniform(-.013,.02),voice*env*loud/np.sqrt(count),pos)
def pedal(at,length,key,amp):
    t=timeline(length)
    ph=tau*t*hz(key)
    env=smooth(t/.25)*smooth((length-t)/.75)
    x=np.cos(ph)+.32*np.sin(ph*2+.22*np.sin(t*4))+.156*np.sin(ph*3)
    pan_add(sub,at,x*env*amp)

# An open fifth becomes the first full chord as the arc ignites.
for a,d,k,g in [(-.5,6.95,26,.27),(5.9,3.5,34,.21),(8.88,3.38,31,.205),
                (12,2.55,33,.19),(14.14,4.25,34,.27),(18,5.72,26,.29)]:
    pedal(a,d,k,g)
ensemble(-.4,3.48,38,.14,'brass',1.85,.72,.21,3)
ensemble(.08,3.42,57,.047,attack=1.76,seat=-.5)
ensemble(.36,2.41,64,.032,attack=1.8,seat=.3)
for start,dur,notes,amp in [
    (2.3,3.98,[38,45,53,57,64],.11),
    (5.89,3.58,[34,41,50,57,62],.097),
    (8.93,3.44,[31,43,50,58,65],.10),
    (11.93,2.56,[33,45,52,55,62],.085),
    (14.13,4.31,[34,41,50,57,65],.14),
    (17.85,5.57,[38,45,50,57,64],.116)]:
    for i,key in enumerate(notes):
        seat=[.23,-.16,.32,-.43,-.21][i]
        if i<2:ensemble(start,dur,key,amp*[1.5,.94][i],'brass',.36 if i==0 else .58,1.01,seat,3)
        else:ensemble(start+.085*(i-2),dur-.12,key,amp*(.79-.12*(i-2)),attack=dur*.29,release=.95,seat=seat)
# Answering cello/horn phrase, then high violins expanding over the polar jets.
for a,d,k,g in [(3.01,1.65,50,.115),(4.46,.93,52,.099),(5.2,1.33,53,.117),
                 (7.42,1.88,50,.09),(9,1.7,48,.097),(10.42,1.89,46,.103),
                 (11.98,2.45,45,.14),(14.2,1.32,50,.126),(15.1,1.64,53,.118),
                 (16.48,1.78,57,.117),(17.96,4.63,50,.115)]:
    ensemble(a,d,k,g,'brass',min(.5,d*.29),min(.85,d*.38),.04,3)
for a,d,k,g in [(4.06,2.2,69,.056),(6,2.52,65,.058),(8.25,1.21,64,.05),
                (9.05,2.23,62,.064),(11.18,1.39,60,.055),(12.04,2.36,64,.059),
                (13.87,1.76,65,.084),(15.45,1.35,69,.086),(16.42,1.85,72,.082),
                (17.86,3.24,74,.085),(20.71,2.76,69,.046)]:
    ensemble(a,d,k,g,attack=d*.28,release=d*.38,seat=-.37,count=7)
# Alternating bowed ostinato, sixteenths accelerating in the approach.
for beat,notes in enumerate(([46,53,58,53,50,53,58,60],[43,50,55,50,46,50,55,58],
                             [45,52,57,52,55,52],[46,53,58,62,60,58,53,50,45,48])):
    for j,key in enumerate(notes):
        a=[6.,9.,12.,14.25][beat]+j*.375
        if j in [0,3,6]:ensemble(a,.62,key-12,.105,'bow',.042,.31,.33,3)
        ensemble(a,.47,key,.075 if j%2 else .096,'bow',.046,.235,-.14,4)
        if beat==1 or beat==3:ensemble(a+.1875,.253,key+12,.039,'bow',.024,.117,-.46,3)

def impact(at,g,pitch=38):
    t=timeline(3.6)
    ph=tau*(pitch*t+4.56*(1-np.exp(-t*14))+1.3*(1-np.exp(-t*48)))
    low=(np.sin(ph)+.39*np.sin(1.496*ph)+.32*np.sin(2.15*ph))*np.exp(-t*2.55)
    strike=band(t,55,180)*.35*np.exp(-5.4*t)+.17*band(t,260,1670)*np.exp(-24*t)
    pan_add(sub,at,g*(low+strike)*smooth(t/.016)*smooth((3.6-t)/.32))
for a,g,f in [(2.32,.76,36.7),(3.8,.27,55),(6,.49,48),(7.13,.22,58),(8.23,.32,49),
               (9,.53,49),(10.49,.34,54),(11.25,.26,74),(12.12,.65,36.7),
               (14.27,.82,42),(15.77,.35,55),(17.25,.36,48),(18,.72,36.7)]:
    impact(a,g,f)

# Diffuse dust, ignition pressure, moving stone transits and the two jets.
t=timeline(24)
for side in [-1,1]:
    bed=.027*band(t,28,89)+.013*band(t,140,410)+.003*band(t,1200,5400)
    env=.42+.22*np.sin(t*1.6+side)+.71*np.exp(-((t-9.8)/3.4)**2)
    pan_add(air,0,bed*env,side)
    x=band(t,61,161)*.053+band(t,510,1330)*.022+band(t,2900,7900)*.009
    pan_add(air,0,x*smooth((t-13.69)/.66)*np.exp(-np.maximum(0,t-14.4)*.32),side)
for a,w,g,side in [(2.37,1.3,.14,1),(5.93,.99,.11,-1),(6.89,.41,.09,1),(7.68,.38,.078,1),
                   (8.66,.34,.118,1),(9.87,.49,.09,1),(10.68,.25,.10,-1),(11.77,.4,.088,-1),
                   (12.14,.69,.152,1),(14.31,.82,.189,-1),(18.05,1.42,.097,1)]:
    u=timeline(4*w)
    x=(u-2*w)/w
    glide=np.tanh(x*2.6)
    env=np.exp(-x*x*2.72)
    tone=tau*np.cumsum((150-81*glide)*(1+.035*band(u,3,13)))/sr
    noise=band(u,62,290)*.68+band(u,520,2100)*.23+band(u,4900,9100)*.065
    pan_add(air,a-2*w,g*env*(noise+.51*np.cos(tone)+.14*np.sin(tone*3.1)),side*(-.88)*glide)
for a,g in [(2.37,.056),(12.16,.031),(14.24,.071),(18,.036)]:
    for j in range(12):
        u=timeline(3.9)
        bell=hz(rng.choice([74,81,86,88,93,98]))*(1+.005*rng.normal())
        pan_add(air,a+rng.uniform(-.06,.33),g*.24*np.sin(tau*bell*u)*smooth(u/.025)*np.exp(-u*1.9)*smooth((3.9-u)/.3),rng.uniform(-1,1))

# A stereo hall built from early reflections and independently damped late tails.
wet=np.zeros_like(bus)
for ch in range(2):
    u=timeline(4.6)
    ir=(band(u,128,3670)*np.exp(-u*2.65)+.65*band(u,84,1270)*np.exp(-u*1.95)
        +.39*band(u,2350,6700)*np.exp(-u*4.9))*smooth((u-.03)/.067)
    ir/=np.linalg.norm(ir)
    for j in range(9):
        ir[round(rng.uniform(.032,.155)*sr)]+=rng.choice([-1,1])*.10
    src=bus[:,ch]*.73+bus[:,1-ch]*.27+air[:,ch]*.51
    wet[:,ch]=signal.fftconvolve(src,ir)[:n]
mix=bus+.28*wet+air+sub
mix=signal.sosfilt(signal.butter(2,24,'highpass',fs=sr,output='sos'),mix,axis=0)
mix*= (smooth(t/.38)*smooth((24-t)/1.47))[:,None]
mix=.86*np.tanh(.235*center(mix))
mix*=.83/np.max(np.abs(mix))
assert mix.shape==(1058400,2)
print('Score:',mix.shape,'peak/RMS dBFS',20*np.log10([np.max(abs(mix)),np.sqrt(np.mean(mix**2))]))
wavfile.write(sys.argv[1],sr,mix.astype('float32'))
