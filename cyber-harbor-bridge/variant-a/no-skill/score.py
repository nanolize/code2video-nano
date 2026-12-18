"""Twelve seconds in F sharp minor. The beat grid is locked to twelve video frames."""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
R = 44100
N = R * 12
tau = 2*np.pi
rng = np.random.default_rng(382133)
time = np.arange(N)/R
mix = np.zeros((N,2))
send = np.zeros_like(mix)
def curve(t):
    x = np.clip(t,0,1)
    return x*x*(3-2*x)
def filt(y, freq, kind='lowpass', order=2):
    return sosfilt(butter(order,freq,kind,fs=R,output='sos'),y,axis=0)
def noise(t):
    return rng.standard_normal(len(t))
def hz(n):
    return 440*2**((n-69)/12)
def span(duration):
    return np.arange(round(duration*R))/R
def add(start,sound,pan=0,space=0):
    b = round(R*start)
    end = min(b+len(sound),N)
    if end<=b:return
    s = sound[:end-b,None]*np.sqrt([1-pan,1+pan])
    mix[b:end] += s
    send[b:end] += space*s

# Stereo downpour and the much lower sound of the wind across the harbor.
for side in [-1,1]:
    hiss = filt(noise(time),[1350,12800],'bandpass')
    wash = filt(noise(time),[185,930],'bandpass')
    wind = filt(noise(time),[42,105],'bandpass')
    env = (1-.62*curve((time-3.2)/1.3)+.15*curve((time-8)/2))*(1+.09*np.sin(3*time+side))
    add(0,(hiss*.032+wash*.095+wind*.22)*env,side)
for i in range(450):
    t = span(.03)
    f = rng.uniform(800,6400)
    add(rng.uniform(0,12),.038*noise(t)*np.exp(-t*rng.uniform(170,550))*np.sin(t*tau*f),rng.uniform(-1,1))
# Shape a slow attack with a resonant, detuned stack of saw and triangle waves.
def pad(start,dur,chord,amount,bright):
    t = span(dur+.75)
    env = curve(t/(.18 if bright else .38))*curve((dur+.75-t)/.83)
    for side in [-1,1]:
        y = np.zeros_like(t)
        for i,n in enumerate(chord):
            phase = hz(n)*t*(1+.0024*side*(1-i%3))+rng.random()+.002*np.sin(tau*(.28+.04*i)*t)
            saw = 2*(phase%1)-1
            tri = 2*np.abs(saw)-1
            y += (.56*saw+.44*tri+.32*np.sin(tau*(phase*1.004)))/(1+.13*i)
        y=filt(y,3900 if bright else 1260)
        add(start,y*env*amount,side*.8,.45)
pad(0,2,[45,49,56,64,68],.061,False)
pad(2,2,[38,45,54,61,64],.065,False)
changes = [30,30,26,26,30,26,33,28,26,28,30,30]
chords = [[49,54,57,64,68],[45,50,54,61,64],[45,52,57,61,68],[47,52,56,59,66]]
for j,chord in enumerate(chords):
    pad(4+j,1,chord,.052,False)
for start,dur,notes in [(8,1,[45,50,54,61,64,69,76]),(9,1,[47,52,56,59,66,71,78]),(10,1.9,[42,49,57,61,64,68,73,81])]:
    pad(start,dur,notes,.115,True)
# Pulsed analog bass, with a short pitch dip on each attack.
for i in range(48):
    start=i*.25
    act=int(start)//4
    root=changes[i//4]
    if i%8==7 and act<2:root+=7
    if act==1 and i%4==2:root+=12
    t=span(.29)
    f=hz(root)
    phase=tau*(t*f-.11*np.exp(-t*52))
    y=np.sin(phase)+.33*np.sin(2*phase)+.19*np.sin(phase*3.003)+.095*np.sin(phase*5)
    env=curve(t/.008)*curve((.28-t)/.09)*np.exp(-t*[5.4,6.5,3][act])
    add(start,.31*env*np.tanh(1.55*y)*(1-.22*(i%2)))
# Toms, kick, gated snare and open / closed hats.
def kick(at,vol):
    t=span(.43)
    y=np.sin(tau*(48*t-2.3*np.exp(-32*t)-.16*np.exp(-165*t)))
    add(at,vol*curve(t/.002)*np.exp(-11*t)*np.tanh(1.7*y)+vol*.19*noise(t)*np.exp(-240*t))
def snare(at,vol):
    t=span(.33)
    shell=np.sin(tau*(183*t-.63*np.exp(-27*t)))*np.exp(-19*t)
    air=filt(noise(t),[1100,10400],'bandpass')
    y=air*(.66*np.exp(-16*t)+.19*curve((.2-t)/.04))+.58*shell
    add(at,y*vol,.07,.46)
for k in range(24):
    at=k*.5
    if k%2==0 or 8<=k<16:kick(at,.42 if k>=8 else .24)
    if k%2 and k>=7:snare(at,.29 if k<16 else .2)
for at in [4.75,5.875,6.75,7.625]:kick(at,.29)
for at in [7.6875,7.8125,7.875]:snare(at,.12)
for i in range(48):
    t=span(.175)
    y=filt(noise(t),7650,'highpass')
    add(4+i*.125,(.092 if i%2==0 else .048)*y*np.exp(-t*(24 if i%4==2 else 67)),(-1)**i*.48,.17)
# Sixteenth-note plucks, followed by an octave of bell partials.
for i in range(32):
    at=4+i*.125
    n=chords[i//8][[1,2,3,4,3,2,0,3][i%8]]+12
    t=span(.34)
    phase=tau*hz(n)*t
    y=np.sin(phase)+.53*np.sin(phase*1.003)+.34*np.sin(2*phase)*np.exp(-18*t)+.19*np.sin(3*phase)*np.exp(-29*t)
    add(at,.111*curve(t/.004)*np.exp(-t*13)*y,.33*np.sin(3.4*i),.57)
for i,n in enumerate([78,81,85,88,83,80,78,76,81,85,88,92,97,92,88,85]):
    t=span(1.55)
    ph=tau*hz(n)*t
    y=np.sin(ph)+.38*np.sin(ph*2.007)*np.exp(-t*3)+.13*np.sin(ph*3.98)*np.exp(-t*9)
    add(8+i*.25,.108*curve(t/.004)*np.exp(-4.2*t)*y,.69*np.cos(i*2.3),.81)
for edge in [4,8]:
    t=span(1.85)
    env=curve(t/1.14)*np.exp(-np.maximum(0,t-1.14)*6)
    add(edge-1.14,filt(noise(t),[520,7560],'bandpass')*env*.135,0,.44)
# Dotted eighth ping-pong delay and decorrelated stereo room tails.
for i in range(1,4):
    d=round(i*.375*R)
    mix[d:]+=send[:-d,::(-1 if i%2 else 1)]*.48**i
for i in range(2):
    t=span(1.58)
    impulse=filt(noise(t),[300,7900],'bandpass')*np.exp(-t*4.1)*curve(t/.035)
    impulse/=np.linalg.norm(impulse)
    mix[:,i]+=.63*fftconvolve(send[:,i],impulse)[:N]
mix=filt(mix,26,'highpass')
mix=np.tanh(1.42*mix)*curve(time[:,None]/.06)*curve((11.995-time[:,None])/.61)
pcm=np.rint(mix*29400).astype('<i2')
with wave.open(sys.argv[1],'wb') as wav:
    wav.setparams((2,2,R,N,'NONE','PCM'))
    wav.writeframes(pcm.tobytes())
