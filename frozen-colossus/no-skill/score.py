"""The rift, the vigil, the thaw. Procedural stereo orchestration and foley."""
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d, maximum_filter1d

rate=44100
length=rate*24
rng=np.random.default_rng(49471)
R=rng.uniform
pi=np.pi
tau=pi*2
def clock(seconds):return np.arange(round(seconds*rate))/rate
def hz(m):return 440*2**((m-69)/12)
def noise(n):return rng.standard_normal(n)
def band(x,lo,hi,order=2):
    f=signal.butter(order,[lo,hi],btype='bandpass',fs=rate,output='sos')
    return signal.sosfilt(f,x)
def air(n,lo,hi):
    x=band(noise(n),lo,hi,3)
    return x/np.sqrt(np.mean(x*x))
def drift(t,speed):
    from scipy.interpolate import CubicSpline
    at=np.arange(-2,t[-1]*speed+3)
    return CubicSpline(at,noise(len(at)))(t*speed)
def rise(t,a):return np.sin(np.clip(t/a,0,1)*pi*.5)**2
def env(t,attack,release):return rise(t,attack)*rise(t[-1]-t,release)
def osc(f):return np.sin((tau/rate)*np.cumsum(f))
def bellcurve(t,center,width):return np.exp(-((t-center)/width)**2)
dry=np.zeros((length,2))
send=np.zeros_like(dry)
def lay(at,y,pan,room):
    n=round(at*rate)
    if n>=length:return
    if n<0:
        if np.ndim(pan)>0:pan=pan[-n:]
        y=y[-n:]
        n=0
    k=min(len(y),length-n)
    pan=(pan+1)*pi/4
    for j,w in enumerate((np.cos(pan),np.sin(pan))):
        part=(y*w)[:k]
        dry[n:n+k,j]+=part
        send[n:n+k,j]+=part*room

# One broad, central gust plus independent turbulent side bands.
t=clock(24)
windcurve=np.interp(t,[0,1,3,4.8,6.7,8.4,10,11.8,14,17.5,19,21,24],[.77,1.28,.8,.53,1.1,.72,.49,.58,.35,.72,.75,.6,.48])
for pan,level in [(-.98,.77),(.98,.77),(0.,.87)]:
    low=air(length,41,205)
    mid=air(length,310,1400)
    frost=air(length,2700,8600)
    freq=242+22*drift(t,.54)+68*windcurve+16*np.sin(t*.91+pan*1.72)
    whistle=osc(freq+drift(t,25)*4)
    howl=osc(.517*freq+drift(t,19)*1.6)
    gust=np.clip(1.+.29*drift(t,1.8),.44,1.7)
    layer=low*.046+mid*.016+frost*.0068+.011*howl+.0065*whistle
    lay(0,level*layer*gust*windcurve,pan,.23)
for peak,span,amp,side in [(1.28,.59,.06,1),(2.63,.4,.062,-1),(5.97,.71,.064,-1),(7.16,.6,.076,1),(8.56,.45,.039,1),(10.96,.63,.064,-1),(13.69,.68,.038,-1),(15.97,.35,.042,1),(17.89,1.02,.071,-1),(20.86,1.51,.032,1)]:
    x=clock(span*4.6)
    f=bellcurve(x,span*2.3,span)
    y=air(len(x),70,375)+.46*air(len(x),720,3800)+.27*osc(400+125*f+22*drift(x,6))
    lay(peak-span*2.3,y*f*amp,side*np.tanh((x-span*2.3)*2.41/span),.27)

# An irregular attack on every partial and a rising brass formant.
def horn(at,note,dur,amp,pan=0,attack=.35):
    for detune,p in [(-.042,-.32),(.033,.31),(0,.015)]:
        x=clock(dur)
        f=hz(note+detune)
        life=env(x,attack, min(.96,dur*.41))
        pressure=(.77+.23*rise(x,.64)+.049*drift(x,3))*life
        lip=.0017*drift(x,4.65)+.00067*drift(x,29)+.0022*np.sin(tau*(4.5+detune)*x)*rise(x,1.3)
        phase=tau/rate*np.cumsum(f*(1.+lip-R(.026,.072)*np.exp(-x/.119)))
        tone=np.zeros(len(x))
        for h in range(1,17):
            bloom=rise(x,attack*(.7+h*.065))
            form=(.94+1.13*np.exp(-((f*h-430)/220)**2)+.58*np.exp(-((f*h-780)/193)**2))
            strength=form*np.exp(-h*.125)*h**(-.84)
            tone+=strength*bloom*np.sin(h*phase+R(-.24,.24)+.018*h*np.sin(7*x))*np.maximum(0,pressure)**(.081*h)
        tone+=.026*air(len(x),300,1850)
        y=np.tanh(tone*.85)*amp*.67*life*(.84+.13*pressure)
        lay(at+R(0,.057),y,pan+p,.69)

for phrase in [
    (.31,38,4.75,.16,-.08,.83),(1.79,45,2.87,.085,.19,.81),
    (4.64,36,1.93,.14,-.21,.3),(5.99,34,3.04,.218,-.11,.29),
    (6.09,41,2.9,.11,.21,.66),(8.53,36,1.89,.141,.03,.28),
    (9.92,38,2.66,.234,0,.23),(10.12,45,2.27,.107,.23,.42),
    (13.37,33,2.64,.108,-.23,.81),(15.38,34,2.27,.152,-.1,.37),
    (16.91,36,1.91,.183,.15,.32),(18.24,38,5.07,.256,-.03,.37),
    (18.54,45,4.66,.155,.21,.55),(19.84,50,3.09,.112,-.27,.66)]:
    horn(*phrase)
# Bowed string clouds
def section(at,notes,dur,level):
    for j,key in enumerate(notes):
        for div in (-1,1):
            x=clock(dur)
            f=hz(key+div*.054+R(-.028,.028))
            vibrato=(.0027*np.sin(tau*R(4.53,5.73)*x)+.0022*drift(x,4.4))
            phase=tau/rate*np.cumsum(f*(1.+vibrato))+.012*drift(x,64)
            wave=sum(np.sin(phase*h+R(-pi,pi))*(h**-1.39) for h in range(1,9))
            wave+=.048*air(len(x),620,3800)
            gain=env(x,min(1.53,dur*.45),min(1.21,dur*.5))*(.76+.14*drift(x,1.3))
            lay(at,wave*level*gain,div*.59+.14*np.sin(j),.91)
for score in [
    (-1,[38,45,57,64],7.8,.026),(3.97,[48,55,62],3,.022),
    (5.58,[34,41,53,62,69],3.96,.033),(7.91,[36,43,55,64],2.6,.033),
    (9.62,[38,50,57,65,69],3.83,.032),(11.75,[57,64,74,81],4.89,.016),
    (14.65,[46,53,62,69],3.55,.038),(16.45,[48,55,64,67],2.8,.036),
    (17.92,[38,45,57,62,65,69],5.96,.041),(20.9,[50,57,64,69,74],3.38,.019)]:
    section(*score)
for at,m,dur,amp in [(-.4,26,6.8,.11),(5.87,22,3.45,.158),(8.57,24,1.98,.141),(9.92,26,3.4,.18),(12.51,33,3.38,.052),(15.39,22,1.97,.133),(16.96,24,1.65,.134),(18.16,26,5.83,.192)]:
    x=clock(dur);phase=tau*x*hz(m)
    lay(at,amp*env(x,.24,.96)*(np.sin(phase)+.31*np.sin(2*phase+.08*np.cos(7*x))+.16*np.sin(3*phase)),0,.087)

# Mallets against a huge membrane and the metallic chest resonator
def thump(at,amp,key=46,pan=0):
    x=clock(3.7)
    ph=tau*(key*x+6.4*(1-np.exp(-x/.076))+2.3*(1-np.exp(-x/.48)))
    body=np.sin(ph)*np.exp(-x*2.74)+.34*np.sin(1.57*ph)*np.exp(-x*4.1)+.21*np.sin(2.18*ph)*np.exp(-x*7.9)
    tail=air(len(x),34,124)*np.exp(-x*1.65)*.197+air(len(x),144,436)*np.exp(-x*4.1)*.25
    strike=air(len(x),740,2700)*np.exp(-x*21)*.169
    lay(at,amp*(body+tail+strike)*rise(x,.005),pan,.62)
for beat in [(2.65,.28,49,-.08),(5.91,.35,43),(6.45,.146,61,-.41),(7.42,.194,55,.23),(8.55,.23,66),(9.26,.2,63),(9.96,.49,39),(10.78,.18,53),(12.26,.22,46), (13.6,.334,44),(15.4,.285,48),(16.16,.2,62,-.39),(16.98,.3,45),(17.66,.195,48,.26),(18.31,.53,37),(19.82,.24,55),(21.35,.215,37)]: thump(*beat)

def glass(at,f,gain,pan,dur=2.61):
    x=clock(dur)
    s=np.zeros_like(x)
    for ratio,k in [(1,1),(2.013,.41),(2.723,.29),(4.07,.18),(6.14,.09)]:
        if f*ratio<16400:
            s+=k*np.sin(tau*(x*ratio*f+.22*(1.-np.exp(-x/.021))))*np.exp(-x*(3.86+.48*ratio)/dur)
    lay(at,gain*s*env(x,.003,.29),pan,.987)
for event in [(2.72,293.66,.072,-.39),(4.37,440,.066,.23),(8.48,880,.068,-.51),(8.59,1174.66,.064,.52),(9.87,146.83,.099,0),(10.2,293.66,.078,.12),(12.37,587.33,.059,.29),(13.2,880,.062,-.05),(14.32,1174.66,.036,.58),(18.39,440,.056,.27),(21.45,586.7,.039,-.34)]:glass(*event)
# Rapidly decaying ice impacts, spread in time and stereo
def fissure(at,span,number,level):
    for i in range(number):
        off=R(0,span)
        f=np.exp(R(np.log(320),np.log(3300)))
        width=R(.012,.119)
        x=clock(width*5)
        crack=air(len(x),f*.49,3.2*f)*np.exp(-x*4.64/width)
        chirp=np.sin(tau*(f*x*1.13+.97*(1.-np.exp(-x/.006))))*np.exp(-x/width)
        pan=np.sin(6.7*off)+R(-.25,.25)
        gain=R(.29,1)*level*(1.-.41*off/span)
        lay(at+off,(crack*.87+chirp*.8)*gain*rise(x,.0008),np.clip(pan,-1,1),.82)
fissure(1.17,2.3,19,.022)
fissure(5.94,1.4,15,.032)
fissure(9.91,.64,22,.039)
fissure(12.11,1.33,87,.096)
fissure(13.46,2.83,129,.057)
fissure(16.31,2.76,48,.034)
for i in range(28):
    glass(R(12.33,18.1),hz(rng.choice([74,81,86,88,93,98]))*R(.987,1.013),R(.007,.025),R(-1,1),R(.52,1.61))
# The rising current in the two power sources
for at,dur,f,amp in [(7.83,1.16,580,.041),(8.89,1.33,291,.051),(11.52,1.01,720,.035),(16.19,2.12,137,.04)]:
    x=clock(dur)
    q=(x/dur)**2.2
    y=osc(f*(.38+q*1.82)+3.*drift(x,8))+.42*osc(f*(1.+q*1.87))+.52*air(len(x),1400,5300)
    lay(at,y*amp*q*env(x,.24,.124),.66*np.sin(x*4),1.)
x=clock(14.45)
phase=tau*73.416*x+1.1*np.sin(8.2*x)
lay(9.44,(np.sin(phase)+.44*np.sin(3*phase))*.048*(1.+.22*np.cos(x*9.18))*env(x,.72,1.68),0,.31)

# Synthetic reflections from the ravine, then diffuse decorrelated late tails.
for i in range(2):
    x=clock(4.6)
    impulse=air(len(x),84,3650)*np.exp(-x*1.58)+.35*air(len(x),4200,8600)*np.exp(-x*3.9)
    impulse*=rise(x-.06,.14)
    impulse=impulse/np.sqrt(np.sum(impulse**2))*.59
    for s,v in [(.086,.22),(.164,-.167),(.257,.129),(.432,.08),(.731,-.06)]:
        impulse[round(rate*(s+R(-.016,.016)))]+=v
    ref=send[:,i]+.24*send[:,1-i]
    dry[:,i]+=signal.fftconvolve(ref,impulse)[:length]
    dry[:,i]=band(dry[:,i],25,17000)
rms=np.sqrt(np.maximum(1.e-9,uniform_filter1d(np.mean(dry**2,axis=1),round(.29*rate))))
mix=dry*(.161/(.046+rms)**.73)[:,None]
mix*=1.62
mix=.96*np.tanh(mix/.96)
peaks=maximum_filter1d(np.max(np.abs(mix),axis=1),round(.055*rate))
mix*=uniform_filter1d(np.minimum(1.,.874/(peaks+.0001)),round(.027*rate))[:,None]
mix*=env(t,.072,.96)[:,None]
mix*=.877/np.max(abs(mix))
assert len(mix)==1058400 and mix.shape[1]==2
print('Original PCM',mix.shape,'peak, RMS dBFS',20*np.log10(np.max(abs(mix))),20*np.log10(np.mean(mix**2)**.5),flush=True)
wavfile.write(sys.argv[1],rate,np.float32(mix))
