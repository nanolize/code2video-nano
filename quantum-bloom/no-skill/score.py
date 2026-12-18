"""Quantum Bloom | 8 bars in D at 80 bpm. Stereo synthesis at the delivery clock."""
import math
import sys
import numpy as np
from scipy import signal, ndimage

sr = 44100
length = 24 * sr
tau = 2 * np.pi
rng = np.random.default_rng(87314)
rand = rng.uniform
mix = np.zeros((length, 2))
room = np.zeros_like(mix)
echo = np.zeros_like(mix)
clock = np.arange(length) / sr

def times(d):
    return np.arange(round(d * sr)) / sr

def frequency(m):
    return 440 * 2 ** ((m-69)/12)

def rise(t, a, b):
    s = np.clip((t-a)/(b-a), 0, 1)
    return s*s*(3-2*s)

def play(start, x, pan=0., wet=.25, delay=0.):
    n = round(start*sr)
    end = min(n+len(x), length)
    if end <= 0 or n >= length:
        return
    p = (np.clip(pan, -1, 1)+1)*np.pi/4
    lr = np.column_stack((x*np.cos(p), x*np.sin(p)))
    y = lr[max(-n,0):end-n]
    a = slice(max(0,n),end)
    mix[a] += y
    room[a] += y*wet
    echo[a] += y*delay

def noise(t, low, high):
    sos = signal.butter(2, [low, high], btype='bandpass', fs=sr, output='sos')
    y = signal.sosfilt(sos, rng.standard_normal(len(t)))
    return y/max(np.std(y),1e-7)

# Sympathetically ringing celesta with a slightly inharmonic glass attack.
def drop(at, m, gain, pan=0, ring=1., send=.28):
    t = times(2.7*ring)
    f = frequency(m)
    a = tau*f*t
    touch = np.exp(-t/(ring*.083))
    x = np.sin(a+.6*touch*np.sin(2.002*a)+.115*np.sin(a*.501))
    x += .41*np.sin(a*1.0031)*np.exp(-t*.93/ring)
    x += .27*np.sin(a*2.002+.16)*np.exp(-t*3.7/ring)
    x += .16*np.sin(a*3.011+.42)*np.exp(-t*6/ring)
    x += .086*np.sin(a*5.18+.23)*touch
    x += .019*noise(t,2250,7700)*np.exp(-t*65)
    x *= rise(t,0,.004)*np.exp(-t*3.2/ring)*rise(t,t[-1],t[-1]-.08)
    play(at,x*gain,pan,.48,send)

# Each pitch is played by three independent bowed voices. The strong
# resonances move with register. Pitch drifts are measured in cents.
def bow(at, dur, note, gain, pan, attack=.61, singing=False):
    for j in (-1,0,1):
        t = times(dur+1.16)
        f = frequency(note+rand(-.038,.038)+.041*j)
        vib = np.sin(tau*rand(4.5,5.4)*t+rand(0,tau))
        cents = vib*rise(t,0,.41)*(7.5 if singing else 4.3)
        cents += 3.6*np.sin(rand(2.5,4.8)*t+rand(0,tau))-rand(1,7)*np.exp(-t*14)
        phase = np.cumsum((tau*f/sr)*(1.+cents*.0005776))+rand(0,tau)
        # A mellow stopped-string spectrum plus bright rosin at bow change.
        swell = .81+.13*np.sin(t*rand(1.4,2.8)+rand(0,tau))+.06*vib
        pressure = rise(t,0,attack+.16)*(.78+.22*np.sin(3.13*(t+at)+.3))
        tone = np.zeros_like(t)
        for h in range(1,13):
            form = 1+.43*math.exp(-((h*f-580)/190)**2)+.35*math.exp(-((h*f-1350)/410)**2)
            amp = form*math.exp(-h*f/(2300 if singing else 1750))/h**1.14
            val = np.sin(h*phase+rand(-.34,.34)+.09*vib)
            if h>2:
                val *= .39+.61*pressure
            tone += amp*val
        if j==0:
            tone += noise(t,1300,4200)*(.021+.056*np.exp(-t*8))
        env = rise(t,0,attack)*rise(t,dur+1.12,dur-.19)
        env *= .83+.17*rise(t,attack,dur*.85)
        play(at+rand(-.015,.025),gain*tone*env*swell*.56,pan+.25*j,.53,.04)

def floor_note(at,dur,note,gain,attack=.17):
    t = times(dur+.73)
    a = tau*frequency(note)*t
    tone = np.sin(a+.05*np.sin(a*2.))+.32*np.sin(2.001*a+.11)+.095*np.sin(3*a+.19)
    amp = rise(t,0,attack)*rise(t,dur+.71,dur-.29)
    play(at,gain*tone*amp*(.87+.13*np.sin((at+t)*np.pi)),0,.075)

def bloom(at, note, gain):
    t = times(3.9)
    f = frequency(note)
    phase = tau*(f*t + 3.24*(1.-np.exp(-t*27)) + 1.1*(1.-np.exp(-t*4.)))
    x = np.sin(phase)+.32*np.sin(2.003*phase)*np.exp(-t*4.6)
    amp = rise(t,0,.006)*np.exp(-t*2.22)
    air = noise(t,49,173)*.32*np.exp(-t*3.7)+noise(t,3400,9700)*.069*np.exp(-t*7.7)
    play(at,gain*(x*amp+air*rise(t,0,.004)),0,.32)
    for p in (-.83,.83):
        y = (.065*noise(t,460,1560)+.084*noise(t,2200,10500))*np.exp(-t*1.93)
        play(at,y*gain*rise(t,0,.009),p,.63)

def flight(at,dur,gain,hi,side=1):
    t = times(dur)
    u = t/dur
    edge = np.sin(u*np.pi)**2
    x = noise(t,105,512)*.6+noise(t,570,1580)*.38
    x += noise(t,2690,8400)*(.18+hi*edge)
    x += np.sin(tau*(82*t+280*dur*(u**2-u**3*.66)))*.24
    play(at,gain*x*edge**1.71,side*np.cos(np.pi*u),.58)

# Stereo ion wind, deep drone, reversed harmonics and the collapse.
for side in (-1,1):
    wind = noise(clock,165,830)*.006+noise(clock,2600,7900)*.002
    wind *= .50+.37*np.sin(1.2*clock+side)+.13*np.sin(2.6*clock)
    play(0,wind,side,.4)
floor_note(-.14,1.24,26,.078,.56)
drop(.033,93,.070,.05,1.41,.16)
drop(.76,88,.044,-.47,.87,.21)
for m in [57,64,71,76,81,86,93]:
    t = times(1.38)
    a = tau*frequency(m)*(t-.012*t*t)
    x = np.sin(a+rand(0,tau))*rise(t,0,1.29)**3*rise(t,1.373,1.30)
    play(0,x*(.025 if m<80 else .014),rand(-.78,.78),.21)
flight(.11,1.71,.041,.46)
bloom(1.42,26,.365)
bloom(6.0,35,.173)
bloom(11.958,31,.33)
bloom(18,26,.285)
bloom(22,38,.096)
# Sustained strings and low pedal carry the harmony over the cuts.
chords = [
    (1.44,3.04,38,[50,57,61,64,66,69]),     # Dmaj9
    (3.,4.54,35,[47,54,57,62,66,73]),      # Bm9
    (4.5,6.,31,[43,50,59,62,66,69]),       # Gmaj9
    (6.,7.5,30,[42,52,57,61,64,69]),
    (7.5,9.,35,[47,54,62,66,69,73]),
    (9.,10.5,31,[43,55,59,62,66,69]),
    (10.5,11.95,33,[45,52,59,62,64,69]),
    (12.,13.5,31,[43,50,59,62,66,71]),
    (13.5,15.,30,[42,54,57,62,64,69]),
    (15.,16.5,28,[40,52,55,59,62,66]),
    (16.5,18.,33,[45,52,59,61,64,69]),
    (18.,20.,26,[50,54,57,61,64,69]),
    (20.,21.96,31,[43,50,59,62,66,69]),
    (21.96,23.75,26,[50,54,57,62,64,69])]
for i,(a,b,root,chord) in enumerate(chords):
    pad = .045 if a<6 else .038 if a<12 else .047 if a<18 else .059
    floor_note(a-.08,b-a,root,.136 if root>=31 else .155,.223)
    for j,m in enumerate(chord):
        bow(a-.25,b-a-.033,m,pad*[1.,.88,.93,.83,.68,.50][j],
            [.16,-.39,.43,-.17,.04,-.6][j],.54+rand(-.1,.15))
# A long high counter-line above the rising arpeggio.
for a,b,m in [(1.48,2.8,69),(2.77,3.69,73),(3.69,5.65,74),
              (5.91,7.21,76),(7.21,8.8,78),(8.85,10.36,74),(10.3,11.8,76),
              (11.91,13.52,83),(13.48,14.24,81),(14.16,15.4,78),
              (15.45,16.52,76),(16.52,17.9,73),(17.85,19.85,74),
              (19.85,21.78,71),(21.8,23.12,69)]:
    bow(a-.14,b-a,m,.048 if m<80 else .035,-.13,.41,True)

# Pluck sequencer. Panning accelerates with the camera's roll.
motifs = [[0,2,4,5,3,4,1,3],[0,3,2,4,5,2,4,3],[1,2,4,3,5,4,2,3]]
for i,(a,b,root,chord) in enumerate(chords[:11]):
    start = 1.5*(i+1)
    count = 4 if i<3 else 8 if i<7 else 6
    seq = motifs[i%3]
    voiced = [chord[0]+12,chord[2]+12,chord[3]+12,chord[4]+12,chord[5]+12,chord[3]+24]
    for k in range(count):
        at = start+1.5*k/count
        m = voiced[seq[k]]
        g = [.113,.059,.080,.071,.086,.054,.070,.053][k]*(.93 if count!=8 else .85)
        drop(at,m,g,.58*np.sin(at*(2.3 if count==8 else 1.8)),.84 if count==8 else 1.11,.34)
        if count==8 and k%2:
            drop(at+.09375,m+12,.021,-.67*np.sin(at*2.3),.44,.4)
for at,n in [(1.46,86),(4.48,83),(6,85),(7.5,81),(9.01,86),(10.49,88),
             (11.96,90),(12.75,86),(13.5,81),(15.0,83),(16.5,81),
             (18.,78),(18.5,81),(19.,86),(19.5,88),(20.,83),(20.5,81),
             (21.,78),(21.5,76),(22.,74),(22.22,81),(22.52,86)]:
    drop(at,n,.091 if at<18 else .083,.42*np.cos(at*2.1),1.7,.31)
for t in (18,20,22):
    for j,m in enumerate(([50,57,66] if t!=20 else [55,62,71])):
        drop(t+.047*j,m,.081,.32*j-.32,1.81)

# Close passes, tuned motes, and flutter in the wings.
for q in [(4.68,2.56,.039,.28),(6.95,1.94,.033,.07),(8.81,1.74,.047,.11),
          (10.21,2.97,.077,.5),(12.59,1.57,.038,.64),(14.23,2.11,.026,.61),
          (15.99,3.33,.044,.32),(18.9,2.8,.024,.21),(21.,2.4,.018,.22)]:
    flight(*q,side=rng.choice([-1,1]))
for t0 in [6.,6.75,7.5,8.25,9.,9.75,10.5,11.24]:
    t=times(.54)
    swish=np.sin(t*np.pi/.54)**4
    p = np.cos(t/.54*np.pi)*np.sin(t0*2.57)
    play(t0-.3,swish*(.020*noise(t,640,1840)+.026*noise(t,44,136)),p,.41)
for t0 in [12.27,12.9,13.41,14.29,15.1,16.23]:
    t=times(.93)
    flutter=(.5+.5*np.sin(tau*rand(5,9)*t))**3
    x = (.02*noise(t,880,2680)+.014*noise(t,4180,8300))*flutter
    play(t0,x*np.sin(t/.93*np.pi)**2,rand(-.86,.86),.38)
for a,b,num in [(1.43,3.01,33),(6.2,11.9,53),(12.,16.8,77),(17.92,22.2,38)]:
    for j in range(num):
        t=times(.33)
        f=frequency(rng.choice([90,93,95,98,100,102,105,107,110]))*rand(.996,1.004)
        x=np.sin(tau*f*t+.5*np.sin(1.98*tau*f*t)*np.exp(-t*23))*np.exp(-t*rand(14,32))
        play(rand(a,b),x*rise(t,0,.005)*rand(.003,.016),rand(-1,1),.64,.22)

# Crossed dotted-eighth reflections and two decorrelated, frequency-dependent
# synthetic impulse responses. No sample files are used.
for k in range(1,6):
    shift=round(sr*.28125*k)
    tap=echo[:-shift,::(-1 if k%2 else 1)]*.61**(k-1)
    mix[shift:]+=tap
    room[shift:]+=.47*tap
for ch in range(2):
    t=times(4.32)
    ir=(noise(t,176,3700)*np.exp(-t*1.68)+.5*noise(t,3500,9800)*np.exp(-t*3.7))
    ir*=rise(t,.023,.087)
    ir/=np.sqrt(np.sum(ir**2))
    for dt,g in [(.035,.26),(.056,-.19),(.084,.13),(.120,-.11)]:
        ir[round((dt+rand(-.004,.004))*sr)]+=g
    mix[:,ch]+=signal.fftconvolve(.73*room[:,ch]+.37*room[:,1-ch],ir)[:length]*.78

mix=signal.sosfilt(signal.butter(2,26,fs=sr,btype='highpass',output='sos'),mix,axis=0)
mix*= (rise(clock,0,.024)*rise(clock,23.98,22.61))[:,None]
# Linked stereo compressor and overshoot headroom.
rms=np.sqrt(np.maximum(0,ndimage.uniform_filter1d(np.mean(mix**2,axis=1),int(sr*.18))))
mix*=np.minimum(1.,(.16/np.maximum(.0001,rms))**.51)[:,None]
mix*=.166/np.sqrt(np.mean(mix**2))
mix=.858*np.tanh(mix/.858)
assert mix.shape==(1058400,2) and np.isfinite(mix).all()
print('PCM',len(mix),'stereo frames | peak %.2f dBFS | RMS %.2f dBFS' %
      (20*np.log10(np.max(np.abs(mix))),10*np.log10(np.mean(mix**2))))
mix.astype('<f4').tofile(sys.argv[1])

