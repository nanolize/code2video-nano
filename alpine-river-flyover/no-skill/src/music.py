"""FJORD / original score in 18 bars. Note values are MIDI pitches, all voices start at zero."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
S=48000
N=60*S
twopi=np.pi*2
rng=np.random.default_rng(36903)
U=rng.uniform
def freq(n):return 440*2**((n-69)/12)
def shape(t,x,y):return np.interp(t,x,y)
def ease(u):
    x=np.clip(u,0.,1.)
    return x*x*(3.-2.*x)
def env(t,d,a,r):return ease(t/a)*ease((d-t)/r)
def wave(d):return np.arange(round(S*d))/S
def filt(x,lo,hi):
    return sosfilt(butter(2,[lo,hi],btype='band',fs=S,output='sos'),x)
def air(n,lo,hi):
    x=filt(rng.standard_normal(n),lo,hi)
    return x/np.std(x)
def sin(u):return np.sin(u*twopi)
def scatter(track,x,start,pan):
    a=int(round(start*S)); d=max(0,-a)
    b=min(N,a+len(x));a=max(0,a)
    if b<=a:return
    pan=min(.996,max(-.996,pan))
    track[a:b,0]+=x[d:d+b-a]*np.sqrt(.5-.5*pan)
    track[a:b,1]+=x[d:d+b-a]*np.sqrt(.5+.5*pan)
def layer():return np.zeros((N,2))
strings=layer()
keys=layer()
surf=layer()
def felt(n,v,when,pan=0.,cut=7.5):
    # A stretched harmonic series, three slightly detuned strings and a felt impact
    f=freq(n)
    decay=1.68*(392/f)**.235
    t=wave(cut)
    tone=np.zeros_like(t)
    for j,gain in enumerate((1,.40,.191,.105,.058,.035,.027,.014,.012,.008)):
        j+=1
        h=j*f*(1+.000054*j*j)
        if h>15400:break
        phi=U(0,1)
        life=decay/(1+.28*(j-1))
        sound=sin(h*t+phi)+.37*sin(h*1.0014*t+phi)+.29*sin(h*.9989*t+phi)
        tone+=gain*sound*(.32*np.exp(-t*8.2)+.68*np.exp(-t/life))
    tap=air(len(t),340,1650)*np.exp(-t*44)
    body=sin(148*t)*np.exp(-t*11)
    x=v*env(t,cut,.006,.61)*(tone+.12*tap+.094*body)
    scatter(keys,x,when,pan)
def bow(n,v,when,d,bass=False,harmonic=False):
    f=freq(n)
    t=wave(d)
    for side in (-1,1):
        p=U(0.,1.)
        f0=f*2**((side*U(.018,.058)+U(-.02,.02))/12.)
        phase=t*f0+.006*f0*sin(t*U(.13,.26)+p)*.075+.021*sin(t*U(4.1,5.3)+p)*ease(t/1.2)
        phase+=.061*sin(t*U(.23,.37)+p)
        x=0.
        for k,g in enumerate((1.,.41,.19,.076,.071,.04,.021,.014),1):
            x+=sin(phase*k+U(0,1))*g*(.75+.22*sin(t*U(.104,.331)+U(0,1)))
        if harmonic:x=.28*x+sin(2*phase)+.14*sin(4*phase)
        x+=.011*air(len(t),f*1.8,f*7.)
        x*=env(t,d,1.02 if bass else 1.67,1.58)*v
        scatter(strings,x,when+U(-.08,.09),side*(.11 if bass else U(.25,.93)))
def chime(n,v,when):
    t=wave(8.)
    f=freq(n)
    x=sum(vol*sin(t*f*k)*np.exp(-t/tau) for k,vol,tau in
          [(1.,.85,2.53),(1.0022,.36,2.79),(2.003,.18,1.37),(3.012,.126,.87),(5.406,.035,.5)])
    scatter(keys,v*x*env(t,8,.052,1.),when,U(-.7,.7))
score=[
(38,[50,57,64,66]), (37,[52,57,61,64]), (35,[50,54,57,61]),
(31,[50,54,59,62]), (30,[50,57,62,66]), (33,[52,57,59,62]),
(35,[50,54,61,64]), (40,[52,55,59,66]), (31,[50,57,59,62]),
(30,[50,57,62,66]), (33,[52,57,61,64]), (35,[50,54,61,66]),
(31,[50,57,59,66]), (33,[50,54,57,62]), (33,[52,57,61,64]),
(28,[52,55,59,66]), (31,[50,57,59,62]), (38,[50,54,57,64])]
# Main phrase returns over the cloud sea a fifth above its opening.
theme=[
[(.68,69,.68),(2.,76,.59),(3.,74,.77)],[(1.,73,.5),(2.5,69,.52)],[(0.,66,.66),(1.50,64,.39),(2.,62,.52)],
[(0.,69,.73),(1.50,71,.59),(2.5,74,.81)],[(.5,76,.72),(2.,78,.65),(3.,76,.42)],[(0.,74,.74),(2.,71,.77),(3.,69,.54)],
[(.0,66,.72),(1.5,69,.53),(2.,73,.73)],[(0.,71,.82),(1.,76,.55),(2.5,78,.61)],[(0.,74,.83),(2.,69,.46),(3.,71,.57)],
[(0.,74,.98),(1.,81,.77),(2.,78,.91),(3.,76,.4)],[(0.,76,.73),(1.5,73,.4),(2.,69,.83)],[(0.,71,.94),(1.5,73,.61),(2.,78,.77)],
[(0.,81,1.),(1.5,78,.63),(2.,76,.75)],[(0.,74,.91),(2.,69,.56)],[(0.,73,.73),(1.,71,.47),(2.,69,.66)],
[(.25,66,.58),(1.5,64,.57)],[(0.,62,.60),(2.,69,.53)],[(0.,62,.68),(.19,69,.45),(.42,76,.35)]]
beat=60/72.
gain=[.57,.59,.61,.74,.73,.69,.78,.79,.83,1.,.97,1.03,1.02,.86,.76,.54,.48,.37]
for bar,((root,chord),events) in enumerate(zip(score,theme)):
    sec=bar*4*beat; v=gain[bar]
    end=bar==17
    bow(root,.185*v,sec-.93,5.8,True)
    bow(root+12,.084*v,sec-.66,5.46,True)
    for k,n in enumerate(chord):
        bow(n,.094*v,sec-.95+U(-.16,.16),5.93)
    if 6<=bar<=14:
        bow(chord[-1]+12,.039*v,sec-.88,5.62)
    if 2<=bar<=15:
        # Soft rhythmic pulse, increasingly open as the camera climbs
        for b in range(8):
            n=(chord+[chord[1]+12])[ [0,1,3,2,4,1,3,2][b] ]
            vel=.049*(1 if b in [0,4] else .57)*v**2
            felt(n,vel,sec+b*beat*.5+U(.0,.02),.43*sin(.167*b),2.9)
    for k,(at,n,vel) in enumerate(events):
        when=sec+at*beat+U(0.,.018)
        felt(n,.217*vel,when,(n-70)*.026+U(-.17,.17))
        if k==0 and bar in [0,3,6,9,12,15,16,17]:chime(n+12,.042*v,when+.036)
    if bar in [0,3,6,9,12,15,17]:
        felt(root+12,.147*v,sec+.02,-.4)
        t=wave(4.)
        sub=sin(freq(root)*(t-.033*np.exp(-t*19)))+.23*sin(freq(root)*2*t)
        scatter(keys,.157*v*v*sub*np.exp(-t*1.26)*env(t,4,.107,.83),sec,0)
    print('bar',bar+1)
# A diffuse tail with a short pre-delay and distinct left / right early arrivals.
def hall(x,decay):
    wet=layer()
    for side in (0,1):
        t=wave(5.8)
        ir=(.47*air(len(t),120,3650)*np.exp(-t*3.6)+air(len(t),125,1610)*np.exp(-t*decay))
        ir*=ease((t-.034)/.16)*ease((5.8-t)/.7)
        ir/=np.linalg.norm(ir)
        for when,mag in [(U(.079,.104),.48),(U(.172,.215),.34),(U(.291,.322),.28)]:
            ir[int(when*S)]+=mag
        wet[:,side]=fftconvolve(x[:,side]*.70+x[:,1-side]*.30,ir)[:N]
    return wet*(np.std(x)/np.std(wet))
strings+=hall(strings,1.41)*.37
keys+=hall(keys,1.03)*.47
t=wave(60)
# Wind follows altitude. Ripples are made of overlapping, filtered noise envelopes.
wind=shape(t,[0,6,11,18,22,27,30,33,39,45,50,56,60],[.7,.43,.61,.47,.87,.73,1.12,.84,.75,.57,.36,.35,.25])
water=shape(t,[0,3,9,11,15,19,22,38,47,51,54,58,60],[.66,1.,.43,.61,.86,.77,.08,.04,.1,.57,.69,.25,.2])
for k in (0,1):
    breath=.52+.12*sin(.12*t+k*.047)+.11*sin(.272*t+k*.11)+.13*sin(.040*t+.15)+.05*sin(.47*t+.3)
    gusts=air(N,65,288)+.57*air(N,175,722)+.27*air(N,308,1826)
    surf[:,k]+=wind*(.037*gusts)*breath
    surf[:,k]+=.012*air(N,462,5537)*water*(.66+.27*sin(.312*t+.1*k))
for a in np.arange(-1.,59.,.39):
    d=U(.74,3.21);local=wave(d); i=int(max(0,a)*S)
    channel=U(-1.,1.)
    surflet=air(len(local),332,U(771,2635))+.38*air(len(local),835,U(2743,8514))
    x=surflet*env(local,d,d*.31,d*.69)**2
    scatter(surf,water[i]*U(.006,.021)*x,a+U(-.31,.21),channel)
for a in [10.,20.,30.,40.,50.]:
    # Swells lift into the beginning of each flight.
    u=wave(5.1)
    swell=env(u,5.1,3.46,1.64)**2
    for k in (0,1):
        wavelet=air(len(u),91,454)+.36*air(len(u),350,2630)
        scatter(surf,wavelet*swell*.019,a-3.55,(-1.)**k*.67)
mix=keys*1.035+strings*.545+surf*1.32
mix*=env(t,60,1.22,3.91)[:,None]
for i in (0,1):mix[:,i]=filt(mix[:,i],32.,15600.)
print('RMS KEYS / STRINGS / AIR',*[round(np.std(a),4) for a in (keys,strings,surf)])
# Slow peak-riding on the stereo pair, preserving the attack shape and bass.
groups=np.max(np.abs(mix).reshape(-1,480,2),axis=(1,2))
limit=maximum_filter1d(groups,43)
gain=gaussian_filter1d(np.minimum(1.,(.401/np.maximum(.001,limit))**.45),13)
mix*=np.interp(t,np.arange(len(gain))*.01,gain)[:,None]
mix*=.735/np.max(np.abs(mix))
print('mix peak & rms (dBFS)',20*np.log10(np.max(np.abs(mix))),20*np.log10(np.std(mix)))
wavfile.write('work/score.wav',S,mix.astype(np.float32))
