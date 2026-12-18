"""Deterministic score, instruments and stereo field synthesis for the four shots."""
import sys, wave
import numpy as np
from scipy import signal
from numpy import sin, cos, exp, pi, sqrt

SR=44100
N=24*SR
rng=np.random.default_rng(77618)
tau=2*pi
t=np.arange(N)/SR
dry=np.zeros((N,2))
space=np.zeros_like(dry)
def clock(d): return np.arange(round(SR*d))/SR
def ramp(v): return np.clip(v,0,1)
def note(m): return 440.*2**((m-69)/12.)
def db(v): return 20*np.log10(np.maximum(v,1e-12))
def rms(v): return np.sqrt(np.mean(v**2))
def filt(y,low=0,high=0,order=2):
    if low and high: band,mode=[low,high],'bandpass'
    elif low: band,mode=low,'highpass'
    else: band,mode=high,'lowpass'
    return signal.sosfilt(signal.butter(order,band,btype=mode,fs=SR,output='sos'),y)
def noise(x,lo,hi):
    y=filt(rng.normal(size=len(x)),lo,hi)
    return y/(rms(y)+1e-9)
def wob(x,rate):
    xp=np.arange(0,x[-1]+2/rate,1/rate)
    return np.interp(x,xp,rng.normal(size=len(xp)))
def send(at,y,g=1,pan=0,room=.2):
    i=round(at*SR)
    if i>=N:return
    n=min(N-i,len(y))
    if np.ndim(pan):pan=pan[:n]
    pan=np.clip(pan,-1,1)
    for ch,amp in enumerate((sqrt(.5-.5*pan),sqrt(.5+.5*pan))):
        z=y[:n]*(g*amp)
        dry[i:i+n,ch]+=z
        if room:space[i:i+n,ch]+=z*room

# Drum heads. A soft descending pitch envelope connects the impact to the drum shell.
def drum(at,g,voice=0,pan=0):
    base=[54.7,87.,134.,201.][voice]*rng.uniform(.969,1.025)
    dur=[2.45,1.37,.78,.44][voice]
    x=clock(dur)
    ph=tau*base*(x+.024*(1-exp(-39*x))+.012*(1-exp(-7*x)))
    y=0
    for r,b,s in [(1,1,4.1),(1.523,.51,7.6),(1.985,.29,9.4),(2.433,.23,11.3),(2.88,.18,16),(3.67,.14,19),(4.56,.12,34),(5.43,.095,38)]:
        y+=b*sin(ph*r+.075*cos(tau*1.46*x)+rng.uniform(-.82,.82))*exp(-s*x/dur)
    hit=.33*noise(x,120,880)*exp(-x*35)+.149*noise(x,1120,4100)*exp(-x*105)
    y=(y*.87+hit)*ramp(x/.002)*ramp((dur-x)*8)
    send(at,np.tanh(y*1.08),g,pan,.46)
def rim(at,g,pan):
    x=clock(.19)
    y=(sin(tau*839*x)+.61*sin(tau*1464*x)+.32*sin(tau*2630*x)+noise(x,900,3200)*.55)*exp(-x*49)
    send(at,y*ramp(x*1560),g,pan,.44)

# Plucked strings with a stiff bridge, percussive bachi attack and buzzing open string.
def shamisen(at,key,g,pan,slide=0,hold=.9):
    x=clock(hold)
    f=note(key)*rng.uniform(.997,1.003)
    glide=slide*exp(-x*28)+.2*exp(-x*65)+.077*sin(tau*6*x)*ramp(x*6-1)
    ph=tau*np.cumsum(f*2**(glide/12))/SR
    y=np.zeros_like(x)
    for j in range(1,min(39,int(14900/f))):
        k=f*j
        gain=(.57+.5*exp(-((k-610)/320)**2)+.79*exp(-((k-1560)/700)**2))
        y+=gain*sin(.54*j)*j**(-.64)*sin(j*ph*(1+.000023*j*j)+.24*j)*exp(-x*(3.7+j*.47))
    y+=.14*sin(2*ph+.38*sin(ph*3))*exp(-x*4)
    buzz=noise(x,1800,6100)*np.maximum(0,sin(ph*2))**4*exp(-x*11)
    y+=.17*buzz+.16*noise(x,1040,5300)*exp(-x*115)
    y+=.15*noise(x,200,990)*exp(-x*75)
    send(at,np.tanh(1.3*y)*ramp(x/.0014)*ramp((hold-x)*31),g,pan,.38)

# Breath, overblow and finger slides of the bamboo flute
def flute(at,key,length,g,pan,curve):
    x=clock(length)
    f=note(key)
    vib=ramp((x-.12)*2.9)*(.115+.042*sin(9*x))*sin(tau*4.92*x+.52*sin(8.1*x))
    bend=np.interp(x/length,*zip(*curve))
    frequency=f*2**((vib+bend+.024*wob(x,31))/12)
    phase=tau*np.cumsum(frequency)/SR
    env=ramp(x/.092)**.72*ramp((length-x)/min(.32,length*.43))**1.16
    air=.86+.076*wob(x,13)+.048*sin(tau*4.92*x+.63)
    air+=.116*noise(x,350,4910)
    body=sin(phase+.064*sin(phase*2))+.332*sin(phase*2+.36)+.135*sin(phase*3+.81)+.046*sin(phase*4)
    chiff=(.14*noise(x,770,2280)+.072*noise(x,2770,7530))*(.48+1.82*exp(-x*9.4))
    y=body*env*air+chiff*ramp(x*37)*ramp((length-x)*6)
    send(at,y,g,pan,.67)

# Resonance of the mountain and the low strings underneath the solo
def drone(at,key,duration,g):
    x=clock(duration)
    for n in range(5):
        f=note(key)*2**(rng.uniform(-.116,.116)/12)
        ph=tau*np.cumsum(f*(1+.00195*wob(x,3)))/SR
        body=sum(sin(ph*i+2.1*i+n)*i**(-1.28) for i in range(1,12))
        env=(.83+.078*wob(x,3))*ramp(x/.78)*ramp((duration-x)*.97)
        send(at,env*body,g*.26,.41*(n-2),.46)
def gong(at,g):
    x=clock(5)
    y=0.
    for j,ratio in enumerate([1.,1.02,1.48,1.524,2.32,2.97,4.14,5.83,6.18,7.53,9.61,13.2,17.94]):
        y+=ratio**(-.69)*exp(-x*(.69+ratio*.092))*sin(tau*ratio*97.99*(x+.0065*exp(-5*x))+.87*sin(tau*4.3*x+j))
    send(at,y*ramp(x*14),g,.09,.85)
for a,k,l,g in [(0,38,6.65,.098),(.42,45,5.7,.06),(5.46,26,6.9,.169),(5.74,50,6.25,.056),(8.8,46,3.6,.085),(11,33,7.75,.127),(14.05,38,4.79,.086),(17.59,26,7.86,.186),(17.72,45,6.82,.121),(19.4,50,5.5,.078),(21.85,38,3.86,.12)]:
    drone(a,k,l,g)
for a,g in [(6.048,.109),(11.92,.055),(18.042,.129),(22.53,.074)]:gong(a,g)
for a,key,l,g,p,cv in [
    (.37,62,2.14,.147,-.26,[(0,-1.81),(.075,-.33),(.26,0),(.54,-.13),(.68,1),(.76,.84),(.83,0),(1,-1.54)]),
    (2.58,57,1.21,.135,-.19,[(0,-.8),(.2,0),(.58,.12),(.66,-2),(1,-2.23)]),
    (3.84,62,1.81,.162,-.24,[(0,-2),(.17,0),(.55,.18),(.64,5),(.85,5),(1,4.27)]),
    (6.75,69,2.06,.176,.25,[(0,-2),(.09,0),(.54,0),(.59,1),(.72,1),(.76,0),(1,-.29)]),
    (8.98,67,1.34,.147,.23,[(0,-1),(.14,0),(.74,-.14),(1,-1.43)]),
    (10.31,63,1.48,.137,.18,[(0,.16),(.39,0),(.44,-1),(.77,-1),(1,-1.76)]),
    (15.28,69,2.14,.113,-.31,[(0,-2),(.19,0),(.39,-.08),(.43,1),(.61,1),(.64,0),(.87,5),(1,5.08)]),
    (18.35,74,1.96,.161,-.22,[(0,-1.12),(.09,0),(.49,.1),(.56,-.91),(.63,0),(.92,0),(1,-.97)]),
    (20.43,69,1.42,.163,-.18,[(0,-2),(.11,0),(.46,0),(.54,-2),(.79,-2),(1,-2.25)]),
    (21.94,62,2.01,.174,-.16,[(0,1),(.14,1),(.19,0),(.75,0),(1,-.43)])]:
    flute(a,key,l,g,p,cv)
for a,seq in [(0,[(0,50),(4,57),(6,62),(7,63),(10,62),(12,57),(16,50),(19,55),(20,57),(23,62),(24,63),(26,67),(28,69),(31,57)]),
              (6,[(0,38),(4,50),(7,57),(10,62),(12,63),(16,43),(18,50),(22,55),(24,57),(26,55),(28,51),(30,50)]),
              (12,[(j,k) for j,k in enumerate([50,50,57,62,63,62,57,55,50,57,62,63,67,63,62,57,50,55,57,62,67,69,70,69,67,63,62,57,55,51,50,45])]),
              (18,[(0,50),(2,57),(4,62),(8,69),(10,67),(12,62),(16,57),(20,55),(23,51),(24,50)])]:
    for j,k in seq:
        v=.219 if j%4==0 else .125 if j%2 else .159
        shamisen(a+j*.1875+rng.uniform(.001,.009),k,v,.32 if a!=6 else -.37,-1.55 if j in (6,12,19,28) else 0,.65 if a==12 else 1.43)
for a,g,dr in [(0,.54,0),(1.49,.31,1),(2.252,.18,2),(3,.57,0),(4.13,.194,2),(4.5,.37,1),(5.25,.31,1),(5.6,.35,2),(5.8,.28,1),
               (6.04,.76,0),(6.84,.38,1),(7.5,.47,0),(8.245,.254,2),(8.62,.31,1),(9,.61,0),(10.125,.33,1),(10.5,.41,0),(11.26,.29,1),(11.625,.24,2),(11.81,.32,2),
               (18,.83,0),(18.38,.288,1),(19.52,.51,0),(20.62,.26,1),(21,.66,0),(22.14,.32,1),(22.49,.72,0)]:
    drum(a,g,dr,rng.uniform(-.17,.17)*(dr+1))
for i in range(4):
    for j,voice,g in [(0,0,.67),(1,2,.245),(2,1,.408),(3,2,.21),(4,0,.46),(5.5,3,.19),(6,1,.378),(7,2,.32)]:
        drum(12+i*1.5+j*.1875+rng.uniform(-.004,.005),g,voice,(-1)**int(i+j)*(.041+.144*voice))
    for j in (1,3,7):rim(12+i*1.5+j*.1875,.074,.54*(-1)**i)
for j in range(12):drum(17.25+j*.0625,.09+j*.02,2+j%2,.34*(-1)**j)
# Scattered stereo reflections with frequency-dependent decay
for ch in range(2):
    x=clock(3.51)
    ir=(noise(x,125,6800)*exp(-x*3.95)+.87*noise(x,65,1430)*exp(-x*1.95))*ramp((x-.028)/.084)
    ir=ir/np.linalg.norm(ir)
    for k in range(12):ir[round(rng.uniform(.037,.195)*SR)]+=rng.uniform(-.21,.21)
    src=.73*space[:,ch]+.27*space[:,1-ch]
    dry[:,ch]+=signal.fftconvolve(src,ir)[:N]
print('Music RMS',round(db(rms(dry)),2))
# Wind and rain. Independent diffuse fields, plus distinct drops on the roof.
for ch in range(2):
    pan=ch*2-1
    rain=.51*noise(t,350,6800)+.57*noise(t,3750,14500)+.55*noise(t,475,2050)
    density=np.interp(t,[0,4,6,11.89,12,15,17.95,19.8,24],[1.15,1,.7,.77,.97,1.1,1,.66,.47])
    dry[:,ch]+=.037*rain*density*(.86+.114*wob(t,4)+.077*wob(t,19))
    dry[:,ch]+=.032*noise(t,48,363)*(.76+.16*wob(t,1.85))
    for j in range(1450):
        a=rng.uniform(0,24)
        x=clock(.052)
        f=rng.uniform(1380,8700)
        y=(sin(tau*f*x*(1+7*x))*.75+rng.normal(size=len(x))*.7)*exp(-x*rng.uniform(175,770))
        send(a,y,rng.uniform(.009,.054)*density[int(a*SR)],pan,0)
def sweep(at,dur,g,lo,hi,side):
    x=clock(dur)
    y=(noise(x,lo,hi)*.8+.21*noise(x,hi,hi*3.1))*sin(pi*x/dur)**3
    send(at,y,g,side*cos(pi*x/dur),.07)
for a,d,g in [(.12,1.15,.036),(1.94,1.4,.038),(4.16,1.89,.086),(5.58,.58,.079),(11.48,1.19,.097),(12.25,2.63,.069),(16.73,1.55,.102),(18,3,.063),(21.04,2.8,.048)]:
    sweep(a,d,g,73,713,-1)
for j in range(12):
    sweep(13.15+j*.281,.316,.039+sin(pi*j/12)*.049,113,1740,.86)
for i in range(480):
    x=clock(.032)
    a=rng.uniform(12.2,17.8)
    z=sin(tau*x*rng.uniform(610,4389))+rng.normal(size=len(x))
    send(a,z*exp(-x*rng.uniform(161,838)),rng.uniform(.014,.079),rng.uniform(-.95,.21),0)
def thunder(a,g,pan):
    x=clock(4.39)
    start=ramp(x/.006)
    crack=(noise(x,156,2350)*.62+noise(x,1910,8751)*.34)*exp(-x*18)*start
    body=noise(x,31,171)*exp(-x*3.85)*.79
    low=sin(tau*39*(x+.081*(1-exp(-x*13))))*exp(-x*2.69)
    send(a,(crack+body+low)*start,g,pan,0)
    for ch in range(2):
        roll=(.45*noise(x,28,89)+.202*noise(x,71,418))
        env=(.82+.16*wob(x,5)+.13*wob(x,13))*ramp(x/.066)*exp(-x*1.03)
        send(a+rng.uniform(.035,.125),roll*env,g,2*ch-1,0)
        for j in range(4):
            delay=rng.uniform(.051,.34)
            send(a+delay,crack*.35+body*.23,g*.47,2*ch-1,0)
for a,g,p in [(2.68,.177,-.41),(5.8,.152,.3),(6.11,.624,-.46),(6.99,.32,-.28),(9.097,.442,.53),(10.83,.191,-.34),(12.71,.232,.29),(15.96,.17,-.24),(17.58,.287,.18),(18.21,.53,.42),(19.36,.211,-.46),(21.03,.327,-.31),(22.65,.48,.29),(23.86,.152,.49)]:
    thunder(a,g,p)

for ch in range(2):dry[:,ch]=filt(dry[:,ch],24,18300)
# Stereo-linked level management, followed by a soft saturation curve
energy=signal.fftconvolve(np.mean(dry**2,axis=1),np.hanning(17641)/8820,mode='same')
mix=dry*((.186/np.sqrt(np.maximum(energy,0)+.0027))**.59)[:,None]
mix=np.tanh(1.22*mix)*.881*(ramp(t/.033)*ramp((24-t)/.54)**1.31)[:,None]
print('PCM samples',len(mix),'per channel, dBFS peak and RMS',round(db(np.max(abs(mix))),2),round(db(rms(mix)),2))
with wave.open(sys.argv[1],'wb') as audio:
    audio.setnchannels(2)
    audio.setframerate(SR)
    audio.setsampwidth(2)
    audio.writeframes(np.round(mix*32767).astype('<i2').tobytes())
