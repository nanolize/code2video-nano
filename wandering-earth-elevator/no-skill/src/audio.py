"""One take, three stems. All oscillators, noise fields and spaces are generated
locally, with no sampled audio. Run python3 src/audio.py from the project root.
The delivery mix uses 48 kHz stereo, 24-bit integer PCM."""
import json
from pathlib import Path
import shutil
import subprocess
import wave
import numpy as np
from timing import CUES, FPS, FRAME_END, DURATION, SEED, JETS, atmosphere

SR=48000
N=round(SR*DURATION)
assert N*FPS==SR*FRAME_END
OUT=Path(__file__).resolve().parent.parent/'out'/'audio'
OUT.mkdir(exist_ok=True,parents=True)
ffmpeg=shutil.which("ffmpeg")
TAU=2*np.pi
rng=np.random.default_rng(SEED+334)
def time(d=DURATION):
    return np.arange(round(SR*d),dtype=np.float64)*(1/SR)
T=time()
def bus():return np.zeros((N,2),dtype=np.float64)
def rms(x):return max(1.e-12,np.sqrt(np.mean(x*x)))
def unit(x):return x/rms(x)
def db(a):return 20*np.log10(max(1e-9,a))
def smooth(t,a,b):
    x=np.clip((t-a)/(b-a),0,1)
    return x*x*(3-2*x)
def env(t,attack,release):
    return smooth(t,0,attack)*(1-smooth(t,t[-1]-release,t[-1]))
def shape(t,*coords):
    return np.interp(t,coords[::2],coords[1::2])
def osc(f,t,p=0):
    return np.sin(TAU*f*t+p)
def phase(f):
    return np.cumsum(f,dtype=np.float64)*(TAU/SR)
def drift(t,period=.25):
    # Smooth variations at the indicated correlation time.
    w=np.arange(t.size,dtype=np.float64)/(period*SR)
    grid=rng.standard_normal(int(w[-1])+2)
    i=w.astype('int')
    w-=i
    return grid[i]+(grid[i+1]-grid[i])*(w*w*(3-2*w))
def noise(t,lo,hi,slope=0,sharp=3):
    # Soft-sided bandpass random field, with optional power-law coloration.
    n=t.size; nf=1<<(n-1).bit_length()
    f=np.fft.rfftfreq(nf,1/SR).astype('float32')
    f[0]=.25
    z=(rng.standard_normal(f.size,dtype='float32')+1j*rng.standard_normal(f.size,dtype='float32'))
    z *= (f/hi)**slope/np.sqrt((1+(lo/f)**(2*sharp))*(1+(f/hi)**(2*sharp)))
    z[0]=0
    return unit(np.fft.irfft(z,n=nf)[:n].astype('float64'))
def emit(dst,start,mono,pan=0,reflection=0):
    ofs=round(start*SR)
    end=min(dst.shape[0],ofs+mono.size);beg=max(0,ofs)
    if beg>=end:return
    w=mono[beg-ofs:end-ofs]
    if isinstance(pan,np.ndarray):pan=pan[beg-ofs:end-ofs]
    dst[beg:end,0]+=w*np.sqrt(1-pan)
    dst[beg:end,1]+=w*np.sqrt(1+pan)
    if reflection>0:
        for delay,gain,position in ((.083,.45,-.55),(.118,.26,.79),(.23,.19,.21),(.344,.13,-.41)):
            emit(dst,start+delay,mono*gain*reflection,position)
def space(dry,rt60,level,pre,brightness):
    # A dense, diffuse stereo decay whose high frequencies dissipate first.
    # The dry image remains intact. IR energy normalized across different rooms.
    t=time(rt60*1.3)
    nfft=1<<(dry.shape[0]+len(t)-1).bit_length()
    src=np.fft.rfft(dry.mean(axis=1).astype('float32'),nfft)
    wet=np.zeros_like(dry)
    s=smooth(t,pre,pre+.038)
    for ch in (0,1):
        ir=0
        for lo,hi,g,k in [(100,650,1.,1.2),(550,2300,.85,1.),(2200,brightness,.66,.65)]:
            ir=ir+noise(t,lo,hi)*np.exp(-6.91*t/(k*rt60))*g
        ir*=s
        wet[:,ch]=np.fft.irfft(np.fft.rfft(ir.astype('float32'),nfft)*src,nfft)[:dry.shape[0]]
        wet[:,ch]=unit(wet[:,ch])*level*rms(dry)
    return dry+wet

def metal(dst,start,gain,pan,key=148,decay=1,room=.28):
    # Multiple lightly coupled resonant masses, and a brittle contact transient.
    t=time(1.25*decay)
    x=np.zeros_like(t)
    for ratio,weight,r in [(1,.65,10),(1.36,.56,8),(2.27,.32,9),(3.79,.48,13),(5.16,.13,12),(9.4,.19,10),(14.73,.3,21),(17.6,.21,17),(23.08,.11,15),(31.7,.18,24)]:
        x+=osc(key*ratio*rng.uniform(.989,1.011),t,rng.random()*TAU)*np.exp(-r*t/decay)*weight
    x+=noise(t,175,4800,-.2)*np.exp(-t*72)*1.9
    x+=noise(t,42,187)*np.exp(-t*18/decay)*1.3
    emit(dst,start,.51*gain*x*smooth(t,0,.0014),pan,room)
def hiss(dst,start,dur,gain,pan,mid=1460,room=.3):
    t=time(dur)
    a=noise(t,mid*.19,mid*1.4,-.17)
    b=noise(t,mid,mid*3.3,-.42)
    x=(a+.7*b*np.exp(-t*3/dur))*(1+.12*drift(t,.019))*np.exp(-.81*t/dur)
    x+=noise(t,135,400)*.65*np.exp(-t*9/dur)
    emit(dst,start,gain*x*env(t,min(.039,dur*.06),.68*dur),pan,room)
def impact(dst,start,gain,f=51,pan=0,length=1.7):
    t=time(length)
    p=phase(f*(1+1.08*np.exp(-t*17)+.38*np.exp(-t*5)))
    x=np.sin(p)*np.exp(-5*t/length)+.43*np.sin(1.59*p)*np.exp(-10*t/length)
    x+=noise(t,f,160)*np.exp(-10*t/length)*.55
    emit(dst,start,gain*x*env(t,.005,.2),pan)

def berth():
    dry=bus()
    t=time(14.5)
    nearby=env(t,.12,4.6)
    # Sea wash under the high platform. Long waves rise from different bearings.
    emit(dry,0,.018*nearby*noise(t,35,145,-.5)*(1+.23*drift(t,.8)))
    for i,pan in enumerate((-.8,.7)):
        wind=noise(t,110,740,-.7)
        spray=noise(t,500,5000,-.42)
        tide=.51+.45*osc(.18,t,1.2+i*2.2)+.14*drift(t,.54)
        w=.012*wind*(1+.43*tide)+.013*spray*(.26+tide**2+.09*drift(t,.07))
        emit(dry,0,w*nearby,pan)
    for t0,d,pan in [(-.15,3.4,-.3),(1.75,3.1,.75),(4.05,4.4,-.64),(8.,3.,.75)]:
        u=time(d)
        w=noise(u,155,700,-.38)+.85*noise(u,720,4300,-.54)
        emit(dry,t0,w*.014*env(u,.28*d,.69*d)*(1+.19*drift(u,.052)),pan)
    # Cold cycling of the pumps and bearing hum on the guideway.
    f=73.37+.42*drift(t,.65)+.18*osc(3.2,t)
    h=phase(f)
    hum=np.sin(h)+.52*np.sin(2*h)+.25*np.sin(6*h)+.148*np.sin(h*8.009)
    emit(dry,0,.018*nearby*hum,.21)
    emit(dry,0,.009*noise(t,201,265)*nearby,-.38)
    hiss(dry,1.21,2.4,.021,.35,820)
    metal(dry,2.63,.049,.37,103,1.67)
    hiss(dry,3.57,1.18,.018,-.4,2110)
    # A distant pair of alternating electrical horns in the gantry.
    for i in range(4):
        u=time(.61)
        h=phase(582.6*(1-.018*np.exp(-u*46)+.0022*osc(11.2,u)))
        tone=np.sin(h)+.31*np.sin(2*h)+.15*np.sin(3*h)+.09*np.sin(5*h)
        tone+=.36*np.sin(1.499*h+.1)+.11*np.sin(1.499*h*2)
        emit(dry,CUES['warn']+1.33*i,.023*tone*env(u,.045,.18),.31,.81)
    # Servo banks with different gear ratios and asynchronous starts.
    for a,b,pan,gain,f0 in ((CUES['bridge'],8.85,-.60,.023,114),(CUES['release'],9.55,.63,.026,136)):
        u=time(b-a)
        speed=smooth(u,0,.49)*(1-smooth(u,b-a-.51,b-a))
        h=phase(f0*(.32+.71*speed+.028*drift(u,.21)))
        tone=np.sin(h)+.65*np.sin(h*2)+.31*np.sin(h*4.05)+.15*np.sin(h*7)
        x=unit(tone)*(.56+.11*osc(19,u))+.84*noise(u,52,365)
        x+=noise(u,811,3120)*(.32+.12*np.sin(.075*h))
        emit(dry,a,x*gain*env(u,.105,.16),pan,.45)
        for offset,lev in [(0,1),(.079,.59),(b-a,.99),(b-a+.152,.34)]:
            metal(dry,a+offset,lev*.124,pan,f0*1.25)
        hiss(dry,a+.049,.93,.042,pan)
        hiss(dry,b-.38,.81,.032,pan,2200)
        impact(dry,b-.035,.091,47,pan)
    hiss(dry,9.74,1.17,.04,-.29,850)
    return space(dry,.92,.19,.024,5300)

def transit():
    dst=bus()
    ignition=CUES["ignition"];launch=CUES["launch"];cut=CUES["cut"]
    # Four firing circuits and adjacent discharge valves.
    for i,pan in enumerate((-.49,.41,.29,-.23)):
        a=ignition+.092*i
        u=time(2.5)
        flare=noise(u,120,1730,-.32)+.74*noise(u,2000,6700,-.44)
        emit(dst,a,.029*flare*np.exp(-3.2*u)*env(u,.02,.19),pan,.66)
        impact(dst,a,.086,45+6*i,pan,1.05)
    # Smoothly compress time in the altitude record as in the camera script.
    t0=ignition-.4
    u=time(cut-t0+.24);t=t0+u
    stamps=np.arange(t0,cut+.5,.025)
    rho=np.interp(t,stamps,[atmosphere(ti)[0] for ti in stamps])
    throttle=np.mean([smooth(t,ignition+i*.092,ignition+i*.092+.42)*
        (1-.22*smooth(t,29,31.5)-.78*smooth(t,31.5+.04*i,32.1+.04*i)) for i in range(4)],axis=0)
    close=shape(t,10.3,0,11,1.07,12.,1.26,12.8,1.,14,1.,17,.78,19,.68,24,.53,26,.5,29,.41,30,.26,32,.2)
    rumble=throttle*close*env(u,.17,.15)
    # A loose resonating plenum and two slow beats. Low end mostly in phase.
    p=phase(40.1+9.5*smooth(t,10.51,12.05)-11*smooth(t,12.11,15.23)+1.17*drift(t,.11))
    low=noise(u,27,113,-.34)*(1+.148*drift(u,.064))
    low+=.54*np.sin(p)+.21*np.sin(2*p)+.21*np.sin(3*p)
    low+=.21*np.sin(1.628*p+.15*osc(13,u))
    emit(dst,t0,.101*rumble*np.tanh(low*.91))
    for j,pan in enumerate((-.79,.88)):
        # Saturated eddies and shock-like crackling with a moving image.
        turns=.78+.2*drift(u,.147)+.086*drift(u,.024)
        pressure=noise(u,46,291,-.65)+.67*noise(u,225,790,-.44)
        grit=noise(u,815,4420,-.52)*(.66+.22*drift(u,.013))
        x=np.tanh(.82*pressure)*1.18+.39*grit+.078*noise(u,4440,8300,-.63)
        x*=.060*(.64+.36*rho**.29)*rumble*turns
        emit(dst,t0,x,pan)
    # High harmonics of the rotating machinery drop away with the gas.
    p=phase(216+410*smooth(t,10.11,12.41)-323*smooth(t,12.41,17.8)+3.5*drift(u,.14))
    emit(dst,t0,.009*(np.sin(p)+.33*np.sin(3.07*p))*smooth(u,0,1.0)*env(u,.16,1.35),-.22)
    # Reflections off the sea and deck.
    impact(dst,launch-.02,.135,33,length=2.16)
    impact(dst,launch+.27,.086,41,.33,length=2.65)
    for pan,a in [(-.66,launch+.165),(.46,launch+.29)]:
        w=time(4.5)
        wave=noise(w,44,315,-.84)+.34*noise(w,300,4000,-.36)
        emit(dst,a,.038*wave*env(w,.21,3.72),pan)
    # Air displaced around the body. Buffeting increases in the cloud layer.
    cloud=CUES['cloud'];brk=CUES['breakout']
    rush=smooth(t,12.28,17.84)*(1-smooth(t,23.6,30.8))*env(u,.4,.5)
    for pan in (-.82,.82):
        buff=env(u,.1,.1)*smooth(t,cloud-1.25,cloud+.24)*(1-smooth(t,brk-.72,brk+.08))
        whoosh=.035*noise(u,115,545,-.49)+.018*noise(u,540,2890,-.37)
        whoosh*=1+.21*drift(u,.09)+.23*drift(u,.64)
        fine=noise(u,304,3643,-.41)
        x=(.026*fine+.019*noise(u,51,322))*(1+.26*drift(u,.043))
        emit(dst,t0,rush*(whoosh+buff*x),pan)
    for a,pan,dur in [(18.7,.55,.9),(20.47,-.8,1.41),(21.32,.46,1.62),(22.36,-.27,1.26),(23.28,.36,1.18)]:
        w=time(dur)
        emit(dst,a,.036*noise(w,57,619,-.68)*env(w,dur*.22,dur*.67),pan)
    # Beyond the atmosphere these noises are heard inside the machine.
    metal(dst,cut-.057,.045,.18,88,.65,.05)
    impact(dst,cut-.095,.069,46,length=.69)
    for i,a in enumerate(JETS):
        pan=(-1)**i*.56
        h=.76 if i==2 else 1.
        metal(dst,a,.031*h,pan,109+i*6,.49,.048)
        hiss(dst,a+.011,.40,.022*h,pan,780,.067)
        impact(dst,a+.008,.041*h,88,pan,.49)
    dock=CUES['dock']
    metal(dst,dock-.081,.052,-.35,168,.53,.16)
    impact(dst,dock,.175,38,length=2.6)
    metal(dst,dock,.168,.29,107,1.54,.34)
    metal(dst,dock+.123,.103,-.22,135,1.21,.21)
    hiss(dst,dock+.185,1.02,.016,.19,1265)
    return dst

def pitch(n):
    return 440.*2.**((n-69)/12.)
def peal(dst,at,n,gain,pan,dur=3.1):
    """Struck, slightly stretched piano strings and a soft hammer noise."""
    f=pitch(n)
    t=time(dur)
    x=np.zeros_like(t)
    for ratio,amp,drop in [(1.,1.,1.5),(1.002,.44,1.8),(.998,.28,2.1),
                           (2.001,.39,2.7),(3.003,.28,3.8),(4.009,.13,4.7),
                           (5.022,.09,5.8),(6.037,.06,6.6),(7.08,.036,7.8),
                           (9.15,.017,8.3)]:
        x+=osc(f*ratio,t,.31*ratio)*amp*np.exp(-drop*t)
    m=time(.13)
    x[:len(m)]+=.47*noise(m,f,2600)*np.exp(-m*66)
    emit(dst,at,gain*x*env(t,.008,.42),pan)
def ensemble(dst,at,n,dur,gain,pan,kind,attack=.25,release=.34,swell=.17):
    """Individually bowed or blown notes, each with a fresh attack, vibrato,
    tuning drift and harmonic balance. The added partials follow the dynamic."""
    f=pitch(n)
    low=kind=='bass';brass=kind=='horn'
    voices=2 if low else 3 if brass else 5
    at+=rng.uniform(-.018,.018)
    t=time(dur)
    if low:
        spectrum=[1,.69,.42,.19,.22,.14,.11,.07,.05]
        accents=[.44,.25]
    elif brass:
        spectrum=[.88,.94,.75,.58,.49,.36,.31,.29,.24,.17,.14,.11,.094,.072,.065,.05]
        accents=[.21,.15]
    else:
        spectrum=[.84,.61,.44,.43,.29,.32,.24,.19,.15,.145,.16,.143,.114,.098,.115,.091]
        accents=[.27,.32]
    f_hz=np.arange(1,len(spectrum)+1)*f
    spectrum=np.asarray(spectrum)*np.exp(-(f_hz/(3580 if brass else 5290))**2)
    if brass:
        # Horn bell.
        spectrum*=.53+1.34*np.exp(-((f_hz-570)/350)**2)
    elif not low:
        spectrum*=.61+.68*np.exp(-((f_hz-490)/155)**2)+.65*np.exp(-((f_hz-2240)/670)**2)
    swell_env=1.-swell+swell*smooth(t,0,t[-1]*.69)
    dynamic=env(t,min(attack,dur*.6),min(release,dur*.48))*swell_env
    sign=(-1)**rng.integers(0,2)
    for vi in range(voices):
        vibrato=osc(rng.uniform(4.3,6.3),t,rng.random()*TAU)*smooth(t,.08,.63)
        cents=vibrato*rng.uniform(2,6)+drift(t,.27)*1.89+rng.normal(0,2.95)
        cents+=rng.uniform(-29,8)*np.exp(-t*21)
        if low:cents*=.48
        elif not brass:cents*=1.34
        p=phase(f*np.exp2(cents/1200))+rng.random()*TAU
        fundamental=np.zeros_like(t);upper=np.zeros_like(t)
        for k,weight in enumerate(spectrum):
            if weight<.011:continue
            wave=np.sin((k+1)*p+rng.uniform(-.2,.2)*k)*weight*rng.uniform(.78,1.19)
            if k<=2:fundamental+=wave
            else:upper+=wave
        x=unit(fundamental+upper*(.36+.64*dynamic))
        mod=1+accents[0]*.38*drift(t,.142)+accents[1]*.38*drift(t,.35)
        spread=(vi/(voices-1)-.5)*(.11 if low else .57)*sign
        emit(dst,at+rng.uniform(0,.032),gain*x*dynamic*mod/np.sqrt(voices),pan+spread)
def spiccato(dst,at,n,gain,pan,length):
    t=time(length)
    f=pitch(n)
    p=phase(f*(1+.005*osc(5,t)-.018*np.exp(-27*t)))
    x=.9*np.sin(p)+.76*np.sin(2*p)+.42*np.sin(3*p)+.28*np.sin(4*p)+.19*np.sin(7*p)
    x+=.42*np.sin(2.011*p+1.32)+.18*np.sin(3.013*p+1.17)
    x+=.35*noise(t,f,2890,-.57)*np.exp(-t*14)
    emit(dst,at,gain*x*env(t,.024,length*.47)*np.exp(-2.77*t/length),pan)
def drum(dst,at,gain,root):
    impact(dst,at,gain,max(35,pitch(root)),0,1.96)
    t=time(1.39)
    p=phase(pitch(root)*(1.21+1.15*np.exp(-t*31)+.3*np.exp(-t*9)))
    x=.31*np.sin(2.14*p)+.23*np.sin(3.08*p)+.16*np.sin(4.44*p)
    x*=np.exp(-t*7)
    x+=.36*noise(t,113,871,-.41)*np.exp(-t*17)+.28*noise(t,870,3980)*np.exp(-t*64)
    emit(dst,at+.018,x*gain*env(t,.003,.26),-.2)
def roll(dst,at,length,gain,reverse=False):
    t=time(length)
    for pan in (-.79,.79):
        x=noise(t,1334,6600,-.41)
        for _ in range(6):x+=.17*osc(rng.uniform(1770,5300),t,rng.random()*TAU)
        x=x*env(t,.024,length*.32)*np.exp(-3.6*t/length)
        emit(dst,at-length if reverse else at,gain*(x[::-1] if reverse else x),pan)

def score():
    # Each cell holds the bass note and an open upper voicing. The second
    # exposition stretches over engine cutoff, with D major saved for capture.
    harmony=[
       # time    bass  inner voices             dynamic
        (0.,     26,  (38,45,50,57,64),            .37),
        (6.,     34,  (41,46,50,57,62,64),         .42),
        (9.,     36,  (43,48,55,60,64,69),         .51),
        (12.,    26,  (38,45,50,53,57,64,69),      .91),
        (15.,    34,  (41,46,50,53,57,62,69),      .91),
        (18.,    31,  (38,43,50,55,58,62,69),      .97),
        (21.,    33,  (40,45,52,57,62,64,69),      1.07),
        (24.33,  29,  (36,41,48,53,60,67,69),      1.22),
        (27.33,  28,  (36,43,48,55,60,64,67),      1.17),
        (30.33,  26,  (38,45,50,53,57,62,69),      .91),
        (32.1,   26,  (38,45,57,64),               .28),
        (35.75,  34,  (41,46,50,57,62,69),         .64),
        (37.82,  36,  (43,48,55,60,64,67),         .84),
        (39.95,  26,  (38,45,50,54,57,64,69),      1.41),
        (45.62,  26,  (),                           0.)]
    dst=bus()
    for idx,(a,root,h,level) in enumerate(harmony[:-1]):
        b=harmony[idx+1][0]
        intro=idx in (0,10)
        release=.62 if idx in (7,13) else .42
        attack=.89 if intro else .4 if idx in (1,2,11,12) else .19
        ensemble(dst,a-.11,root,b-a+.44,.029*level,0,'bass',attack,release,.07)
        for j,n in enumerate(h):
            pan=(.38,.25,-.28,-.07,.21,-.44,.6)[j]
            ensemble(dst,a-.15,n,b-a+.56,.017*level,pan,'str',attack+.21,release,.38 if idx<3 else .23)
            if idx in (3,4,5,6,7,8,9,12,13) and j in (0,1,2,4):
                ensemble(dst,a-.045,n,b-a+.26,.018*level,pan*.6,'horn',attack,release,.38)
        if idx in (3,4,5,6,7,8,9,11,12,13):
            drum(dst,a,.125*level,root if root>29 else root+5)
        if 1<=idx<=9:
            # Eight bowed strokes with a small unwritten hesitation. Ascent in
            # open fifths answered by a descending line in a second section.
            pattern=(h[1],h[2],h[4],h[1],h[2],h[4],h[5],h[4])
            for k,n in enumerate(pattern):
                u=a+k*.375
                if u>=min(b,31.97):break
                w=(1,.64,.75,.91,.49,.66,.89,.60)[k]
                spiccato(dst,u+rng.uniform(-.009,.009),n,.045*level*w,-.31,.35)
                spiccato(dst,u+rng.uniform(-.004,.014),n+12,.018*level*w,.56,.27)
                if level>.7 and k in (0,3,6):
                    spiccato(dst,u,h[0],.052*level,-.14,.56)
            if idx in (6,7,8):
                drum(dst,a+1.51,.069*level,root+5)
    # Leitmotif. A rising fifth followed by another fifth, then a step and
    # a fall onto the octave. The major third appears in the final answer.
    for t0,seq,pace,g in [(0.32,[62,69,76,77,74],1.05,.030),
                          (6.1,[58,65,72],.78,.019),
                          (32.34,[62,69,76,77,74],.79,.034),
                          (39.98,[74,81,88,90,86],.83,.025)]:
        for i,n in enumerate(seq):
            peal(dst,t0+(0,1.3,2.2,3.,4.05)[i]*pace,n,g*(1-i*.064),(-.33,.33,-.17,.4,.09)[i])
    melody=[
        (12,62,1.44),(13.5,69,1.42),(15.,76,.72),(15.75,77,.71),(16.5,74,1.41),
        (18.,70,1.48),(19.5,67,.69),(20.25,62,.66),(21.,64,1.42),(22.5,69,1.59),
        (24.33,65,1.41),(25.83,72,1.46),(27.33,79,.68),(28.08,81,.69),(28.83,76,1.39),
        (30.33,74,1.51),(35.75,65,1.93),(37.82,67,1.94),
        (39.95,62,.72),(40.7,69,.76),(41.45,76,.68),(42.2,78,.69),(42.95,74,2.48)]
    for a,n,d in melody:
        gain=.031 if a<24 else .036 if a<32 else .024 if a<39 else .041
        ensemble(dst,a-.064,n,d+.24,gain,-.22,'str',.115,.25,.17)
        ensemble(dst,a-.067,n-12,d+.25,gain*.99,.18,'horn',.114,.29,.24)
        if a>=24.3 and not 31<a<39.8:
            ensemble(dst,a-.014,n+12,d+.29,gain*.43,.49,'str',.219,.29,.39)
    for a,val in [(12.,.008),(24.33,.014),(39.95,.011)]:
        roll(dst,a,1.85,val,True)
        roll(dst,a,3.92,val*.78)
    # Stage reflections and the reverberant decay are intrinsic to this stem.
    echo=bus()
    echo[2481:,1]+=.13*dst[:-2481,0]
    echo[3433:,0]+=.19*dst[:-3433,1]
    return space(dst+echo,3.83,.51,.041,6900)

def pcm24(path,x):
    assert x.shape==(N,2) and np.isfinite(x).all() and np.max(np.abs(x))<1.
    y=np.rint(x*8388607).astype('<i4')
    with wave.open(str(path),"wb") as wav:
        wav.setparams((2,3,SR,N,'NONE','not compressed'))
        wav.writeframes(y.view('uint8').reshape(-1,4)[:,:3].tobytes())
def measure(path):
    args=[ffmpeg,'-hide_banner','-nostats','-i',str(path),'-af','loudnorm=I=-16:TP=-1.5:LRA=15:print_format=json','-f','null','-']
    log=subprocess.run(args,check=True,capture_output=True,text=True).stderr
    m=json.loads(log[log.rindex('{'):log.rindex('}')+1])
    return {k:float(m['input_'+k]) for k in ['i','tp','lra','thresh']}
def limiter(x,target,ceiling=.71):
    # Linked stereo peak detector over 2 ms blocks. The gain curve reaches its
    # minimum early enough that short metal hits and drum attacks remain clean.
    m=96
    scale=10**(target/20)
    peak=np.max(np.abs(x.reshape(-1,m*2)),axis=1)*scale
    down=1-np.minimum(1.,ceiling/np.maximum(peak,1.e-9))
    d=down.copy()
    for j in range(1,81):
        d[j:]=np.maximum(d[j:],down[:-j]*np.exp(-max(0,j-4)/21))
        if j<10:d[:-j]=np.maximum(d[:-j],down[j:]*min(1,(10-j)/6))
    d=np.convolve(d,[.0625,.25,.375,.25,.0625],mode='same')
    return scale*(1-np.interp(np.arange(N)/m-.5,np.arange(len(d)),d))
def plot(stems,master,metrics):
    from PIL import Image,ImageDraw
    w=1600;h=770;x0=128;x1=w-39
    im=Image.new('RGB',(w,h),(17,24,32));draw=ImageDraw.Draw(im)
    def xp(t):return x0+round((x1-x0)*t/DURATION)
    draw.text((19,14),'MERIDIAN / 07    |    MIX CHECK     48 kHz     STEREO     24 bit PCM',(192,204,218))
    draw.text((19,40),'MEASURED    %.2f LUFS     %.2f dBTP      %.2f LU LRA'%(metrics['i'],metrics['tp'],metrics['lra']),(222,229,235))
    for t in range(46):
        draw.line((xp(t),129,xp(t),736),fill=(47,63,76) if t%5==0 else (24,32,39))
        if t%5==0:draw.text((xp(t)-3,740),str(t)+'s',(170,197,213))
    for i,(s,t) in enumerate(CUES.items()):
        draw.text((xp(t)-6,71+18*(i%3)),s.upper(),(201,190,169))
        draw.line((xp(t),91+18*(i%3),xp(t),736),fill=(71,70,69))
    for i,(name,data) in enumerate(list(stems.items())+[('master',master)]):
        color=['#80c8e2','#e28e59','#99d3a2','#fbf0de'][i]
        y=138+i*150
        draw.text((18,y+5),name.upper(),color)
        for a in (0,-20,-40,-60):
            draw.line((x0,y-2*a,x1,y-2*a),(36,47,56))
            draw.text((87,y-2*a-6),str(a),(173,192,215))
        x=data.reshape(-1,SR//30,2)
        for v,c in [(np.max(np.abs(x),axis=(1,2)),(100,107,117)),(np.sqrt(np.mean(x**2,axis=(1,2))),color)]:
            points=[(xp(j/30),y+min(120,-db(g)*2)) for j,g in enumerate(v)]
            draw.line(points,c,2)
    im.save(OUT/'levels.png')
def orchestral_eq(score):
    # Attenuate the dense inner string voicings to clear the low horn attacks.
    nf=1<<(N-1).bit_length()
    freq=np.fft.rfftfreq(nf,1/SR)
    gain=10**(shape(np.log2(np.maximum(freq,.1)),
        0,-40,4,-16,5,1.9,6.1,1.7,7,.5,8,-.3,9,-2.55,9.9,-.21,
        10.3,.11,11,.1,12,2.39,13.4,3.3,14.5,-4)/20)
    out=np.empty_like(score)
    for k in (0,1):
        out[:,k]=np.fft.irfft(np.fft.rfft(score[:,k],nf)*gain,nf)[:N]
    return out

def render(berth_stem,transit_stem,score_stem):
    assert ffmpeg, 'FFmpeg is required for the level and codec checks'
    # Changes in perspective are in the stems themselves. This trim leaves room
    # for the structural sounds immediately after cutoff and at first contact.
    score_trim=shape(T,0,.89,6,.79,11,.81,13,.91,21,.91,24,.90,29,.96,31,.94,
                     32.1,.62,34.9,.76,36.8,.93,39.24,.94,39.81,.68,40.13,.69,
                     40.6,.97,44.8,.97)
    fade=(1-smooth(T,CUES['fade'],T[-1]))*smooth(T,0,.025)
    buses={'berth':berth_stem,'transit':transit_stem,'score':orchestral_eq(score_stem)*score_trim[:,None]}
    x=sum(buses.values())*fade[:,None]
    gain=0.;ceiling=.696
    master=OUT/'master.wav';aac=OUT/'aac_check.m4a'
    for i in range(5):
        g=limiter(x,gain,ceiling)
        y=x*g[:,None]
        pcm24(master,y)
        m=measure(master)
        print('PCM',m,flush=True)
        if abs(m['i']+16)>.1:
            gain+=-16.-m['i']
            continue
        subprocess.run([ffmpeg,'-v','error','-y','-i',str(master),'-c:a','aac','-b:a','256k',str(aac)],check=True)
        m2=measure(aac)
        print('AAC',m2,flush=True)
        if max(m2['tp'],m['tp'])> -1.62:
            ceiling*=10**((-1.95-max(m2['tp'],m['tp']))/20)
            continue
        break
    assert abs(m['i']+16)<.15 and max(m['tp'],m2['tp'])<=-1.5
    qa={'sample_rate':SR,'channels':2,'sample_frames':N,'pcm24':m,'aac_256k':m2,'stems':{}}
    for k,data in buses.items():
        data*=(g*fade)[:,None]
        pcm24(OUT/(k+'.wav'),data)
        qa['stems'][k]={'rms_db':round(float(db(rms(data))),3),'sample_peak_db':round(float(db(np.max(np.abs(data)))),3)}
    qa['mix_gain_db']=round(gain,2)
    qa['max_reduction_db']=round(float(gain-db(g.min())),2)
    qa['lr_correlation']=round(float(np.corrcoef(y.T)[0,1]),3)
    qa['cues']=CUES
    (OUT/'meter.json').write_text(json.dumps(qa,indent=2)+'\n')
    plot(buses,y,m)
    print(master,flush=True)
if __name__=='__main__':
    print('Building the terminal and gantry',flush=True)
    a=berth()
    print('Building liftoff and capture',flush=True)
    b=transit()
    print('Rendering the score',flush=True)
    # Different stems are independently reproducible when iterating the mix.
    rng=np.random.default_rng(SEED+334)
    c=score()
    render(a,b,c)
