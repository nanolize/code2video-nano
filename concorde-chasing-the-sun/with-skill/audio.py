import wave,subprocess,re
from timing import *
from numpy import sin,exp,cos,pi
B=float(BEAT);T=2*pi;N=N_SAMPLES
rng=np.random.default_rng(SEED+9)
score,drums,air,light,lead=np.zeros((5,2,N),np.float32)
t0=np.arange(N)/SR;F=t0*FPS+1
def span(d):return np.arange(round(d*SR))/SR
def put(dst,i,x,g=1,p=0):
    l=max(0,-i);n=min(len(x),N-i)
    if n>l:
        for j,pan in enumerate((1-p,1+p)):dst[j,i+l:i+n]+=x[l:n]*g*pan**.5
def filt(x,lo,hi):
    f=np.fft.rfftfreq(len(x),1/SR)+.001
    return np.fft.irfft(np.fft.rfft(x)/np.sqrt(1+(f/hi)**6+(lo/f)**6),len(x))
def noise(t,lo,hi):
    x=filt(rng.normal(size=len(t)),lo,hi)
    return x/x.std()
def hz(n):return 440*2**((n-69)/12)
def env(t,a,r):return ease(0,a,t)*ease(t[-1],t[-1]-r,t)
def saw(phase,cut,f):
    z=np.arange(1,min(150,int(20900/f)))
    table=np.fft.irfft(np.r_[0,1j/z/(1+(z*f/cut)**4)],4096)*2048
    return table[(phase*4096).astype(int)%4096]
def note(i,n,d,g,p=0,mode=0):
    t=span(d);f=hz(n);q=T*f*t
    if mode==1:
        y=sum(sin(q*k)*exp(-t*(1+k*.93))/k for k in [1,2.005,3.03,4.17,6.83])
    elif mode==2:
        y=sum(sin(q*k)*exp(-t*(.5+k*.24))/k**1.61 for k in [1,2.001,3.007,4.02,5.067])+.12*noise(t,630,3550)*exp(-t*86)
    elif mode==3:
        ph=f*(t+.004*ease(.06,.23,t)*sin(T*5.5*t)/(5.5*T))
        y=(.65*sin(T*ph)+.36*sin(2*T*ph)*exp(-t*4)+.43*saw(ph,4900,f))*(1+.32*exp(-t*9))
        for a in [-1,1]:put(lead,i,saw(ph*(1+a*.004),3850,f)*env(t,.035,.11),g*.59,.83*a)
    else:y=(sin(q)+.26*sin(q*3)+.32*saw(f*t,3200,f))*exp(-t/.085)
    put(lead,i,y*env(t,.009 if mode==3 else .003,min(.145,d*.24)),g,p)
t=span(.51)
kick=(sin(T*(44*t+1.42*(1-exp(-t/.014))))*exp(-t*12)+.149*noise(t,1400,6100)*exp(-t*198))*env(t,.0008,.08)
sn=sin(T*190*t)*exp(-t*19)
for j in range(3):sn+=np.roll(noise(t,1230,6530)*exp(-t*(20-j*3))*.32,j*528)
hat=(noise(t,6600,14700)+.27*sin(T*8919*t)+.28*sin(T*7118*t))*env(t,.001,.05)
duck=np.ones(N)
def hit(b,v=1,side=.59):
    i=beat_sample(b);put(drums,i,kick,v)
    e=1-side*exp(-t/.106)*ease(0,.003,t);n=min(N-i,len(t))
    duck[i:i+n]=np.minimum(duck[i:i+n],e[:n])
chords=[(29,48,53,55,56,63),(37,44,53,56,60,65),(32,48,51,56,60,63),(39,46,51,55,58,65),(36,43,48,53,55,58)]
for bar in range(46):
    b=bar*4;i=beat_sample(b)
    drop=12<=bar<20 or 26<=bar<36
    buildup=6<=bar<12
    big=26<=bar<36
    j=(bar%4 if bar<23 else [1,3,4][bar-23] if bar<26 else (bar-26)%4 if bar<36 else [1,3,1,3,0,0,1,2,0,0][bar-36])
    root,*keys=chords[j]
    cut=np.interp(bar,[0,5,10,12,17,19,20,25,26,35,40,45],[450,920,2870,8110,9200,1380,660,2120,8600,7900,1130,579])
    a=span(B*4+(.31 if drop else 1.49));env0=env(a,.061 if drop else .71,.31 if drop else 1.49)
    for idx,n in enumerate(keys):
        f=hz(n)
        for det in ([-18,-11,-5,0,5,11,18] if drop else [-7,0,7]):
            ph=a*f*2**(det/1200)+rng.random()+.015*sin(4*a+idx)
            x=saw(ph,cut,f)
            if not drop:x=.49*x+.585*sin(T*ph)+.18*sin(T*2*ph)
            put(score,i,x*env0,.037 if drop else (.049 if bar<3 else .059),det/21 if drop else det/9)
    f=hz(root)
    low=np.tanh(1.43*sin(T*f*a))
    if drop:
        for det in (-12,12):
            x=filt(saw(a*f*2**(det/1200),589,f),97,597)
            put(score,i,x*env0,.212,det/19)
    put(score,i,low*env0,.397 if drop else .188)
    if bar<3 or 20<=bar<26:
        for k in range(0,4,4 if bar<3 else 2 if bar<25 else 1):hit(b+k,.39,.19)
        note(i,keys[2]+12,2.81,.128,-.39,1)
        note(beat_sample(b+2.75),keys[-1]+12,1.71,.102,.38,1)
    if 3<=bar<20 or 26<=bar<38:
        for k in ([0,1.5,2.5,3.5] if drop and bar%2 else [0,1.5,2] if drop else [0,2.5] if bar<9 else [0]):
            hit(b+k,1.02 if drop else .59,.64 if drop else .32)
        for k in range(16):
            idx=beat_sample(b+k*.25)
            if k%2==0 or (k%4==3 and drop):
                put(drums,idx,hat*exp(-t*(16 if k%8==6 else 51)),(.086 if drop else .052)*(.59 if k%4==0 else 1),.41*(-1)**(k//2))
            if (6<=bar<9 or drop) and k in (4,12) or 9<=bar<12 and k%(4>>(bar-9))==0 or bar in (36,37) and k==8:
                put(drums,idx,sn,.597 if drop else .32+.12*k/16)
            if buildup or big and bar>=31 or (3<=bar<6 and k%2==0) or drop and k%4==2:
                m=keys[[0,1,3,4,2,4,3,1][k%8]]+(12 if b+k/4>=32 else 0)
                note(idx,m,.369,.134 if buildup else .094,.54*sin(k*4))
    if 12<=bar<=17 or big or bar>=41:
        notes=[68,67,65,63,65] if not bar%2 else [72,70,68,67]
        for k,(pitch,offset) in enumerate(zip(notes,[0,.75,1.48,2.5,3.22])):
            start=beat_sample(b+offset);d=(.76 if k<3 else 1.05)*B
            if bar>=41:note(start,pitch-12,2.83,.248,.25*sin(k),2)
            elif big:
                note(start,pitch,d+.088,.218,0,3)
                note(start,pitch+12,d+.09,.131 if bar>=31 else .086,.29,3)
            else:note(start,pitch,d,.169,.27*sin(k),0)
for f in (998,1663):
    for j in range(5):put(drums,frame_sample(f)+beat_sample(j/4),sn,.227+j*.067,-.6+j*.27)
for lag,g in [(.75,.245),(1.5,.129),(2.25,.073)]:
    d=beat_sample(lag);score[:,d:]+=lead[::-1,:-d]*g
score+=lead
for ch in range(2):
    t=span(2.374);ir=noise(t,271,6400)*exp(-t*2.67)*env(t,.081,.33)
    size=2**20;ir=np.fft.rfft(ir/np.linalg.norm(ir),size)
    for a in range(0,N,800000):
        x=score[ch,a:a+800000]+.29*drums[ch,a:a+800000]
        put(light,a,np.fft.irfft(ir*np.fft.rfft(x,size),size),.153,(-1)**ch)
score*=duck
score+=drums
for ch in range(2):
    t=span(5*B)
    put(score,beat_sample(27),sin(T*(211*t+69*t*t))*env(t,.61,.1),.055,(-1)**ch*.75)
    t=span(8*B)
    x=noise(t,500,9600)
    put(score,beat_sample(39),(.52*filt(x,330,1270)+x*(t/t[-1])**4)*env(t,3.721,.081),.137,(-1)**ch*.71)
    x=score[ch,beat_sample(72):beat_sample(80)]
    g=np.linspace(0,1,len(x))**1.6
    x[:]=x*(1-g)+g*filt(x,16,720)
score*=1-.94*(ease(648,652,F)-ease(664,665.55,F))
engine=heat(F)
for j in range(4):
    rpm=np.interp(F,[1,164,333,452,521,664,709,1000,2520],[1150,2010,2190,2710,1880,2690,2030,1650,1340])
    phase=T*np.cumsum(rpm*(1+j*.0039)+8*sin(t0*(1.48+j*.071)))/SR
    g=.0029+.007*(F<334)+.008*engine
    put(air,0,(sin(phase)+.43*sin(phase*.674)+.91*sin(phase*.094))*g,.78,(j-1.5)*.4)
for j in (-1,1):
    g=np.interp(F,[1,168,321,334,495,555,605,667,763,889,998,1110,1441,1719,1829,2130,2520],[.032,.016,.022,.085,.077,.036,.061,.094,.044,.022,.044,.025,.032,.017,.037,.036,.016])
    hiss=noise(t0,2600,8030);wind=noise(t0,181,653)
    air0=g*(wind+.226*hiss)+engine*(.105*noise(t0,74,421)+.035*hiss)*(1+.184*sin(T*27.55*t0))
    put(air,0,air0,.89,j*.92)
for f in (194,222,455,544,648,652,1727,1744,1761,1778,1795,1812):
    t=span(.196)
    x=noise(t,931,7213)*exp(-t*149)+.286*sin(T*1691*t)*exp(-t*34)+.41*sin(T*534*t)*exp(-t*41)
    put(air,frame_sample(f),x,.479 if f<300 else .218,.27*sin(f))
t=span(1.9)
put(air,frame_sample(180),noise(t,135,581)*env(t,.434,.27),.049)
for f in (334,667,1442):
    t=span(2.15)
    low=sin(T*(35*t+45*.29*(1-exp(-t/.29))))*exp(-t*2.3)
    hit0=(noise(t,60,441)+.637*noise(t,1131,9100)*exp(-t*12))*exp(-t*4.81)
    if f==667:hit0+=filt((1-2*(t%.064)/.064)*(t<.128),24,118)*1.83
    put(air,frame_sample(f),low*.937+hit0*.45,1 if f==667 else .78)
t=span(3.5)
put(light,44*SR,sin(T*(43.65*t+66.35*(1-exp(-t))))*env(t,2.2,1.3),.621)
for pos,notes in [(58,[65,72,77,79,80,84]),(83,[68,72,75,79])]:
    for k,m in enumerate(notes):
        i=round(SR*(pos+k*.245)) if pos==58 else frame_sample(1996)+round(k*.126*SR)
        t=span(2.38 if pos==58 else 3.49)
        x=sin(T*hz(m)*t)+.318*sin(T*hz(m)*2.009*t)
        e=ease(0,(60-i/SR) if pos==58 else .09,t)
        e*=exp(-np.maximum(0,t-(60-i/SR if pos==58 else .09))*(7.2 if pos==58 else 1.23))
        put(light,i,x*e,.153,(-1)**k*.68)
for f in (1429,1441,1996):
    t=span(1.72)
    put(light,frame_sample(f),(.42*noise(t,4211,12017)+sin(T*1046.5*t))*env(t,.005,.711)*exp(-t*3.2),.171)
t=span(23)
put(light,60*SR,(sin(T*523.25*t)+sin(T*830.61*t))*env(t,2,2)*(.013+.007*cos(.928*t)))
mix=score+light+air
x=np.clip((t0-104.2)/.8,0,1)
mix*=(exp(-3*x**1.4)-exp(-3))/(1-exp(-3))
def level(data):
    a=subprocess.run(['ffmpeg','-nostats','-hide_banner','-f','f32le','-ar','48000','-ac','2','-i','-','-af','ebur128=peak=true','-f','null','-'],input=data.T.astype('<f').tobytes(),stderr=subprocess.PIPE,check=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',a.stderr.decode())[-1])
gain=.44
for j in range(2):
    y=.809*np.tanh(mix*gain)
    gain*=10**((-16-level(y))/20)
y=.809*np.tanh(mix*gain)
rms=lambda x:10*np.log10(np.mean(x*x,axis=-1))
assert y.shape==(2,N) and np.isfinite(y).all() and .1<abs(y).max()<.85
print('Stereo dBFS',rms(y),'LUFS',level(y))
for n in (21,9):
    a=rms(y.reshape(2,n,-1))
    print(n,'windows',a.min(),a.max())
    assert a.min()>-54
with wave.open('build/audio.wav','wb') as f:
    f.setparams((2,2,SR,N,'NONE',''))
    f.writeframes(np.rint(y.T*32767+rng.triangular(-1,0,1,(N,2))).astype('<i2').tobytes())
