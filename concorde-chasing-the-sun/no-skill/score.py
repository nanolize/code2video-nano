"""No samples. All phases, impulse responses and envelopes are constructed here."""
import numpy as np,os,wave,subprocess,re,json
from timing import *
N=TOTAL_SAMPLES;sr=SAMPLE_RATE
rng=np.random.default_rng(SEED)
def sec(d):return np.arange(round(sr*d))/sr
def sine(phase):return np.sin(tau*phase)
def hz(n):return 440*2**((n-69)/12)
def fade(t,start,end):
 a=np.clip((t-start)/(end-start),0,1);return a*a*(3-2*a)
def env(t,a=.009,r=.04):
 return fade(t,0,a)*fade(t,t[-1],t[-1]-r)
def decay(t,k):return np.exp(-t/k)
def noise(n,a,b):
 f=np.fft.rfftfreq(n,1/sr)
 y=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*fade(f,a*.52,a)*fade(f,b*1.22,b),n)
 return y/max(.00001,y.std())
def stereo():return np.zeros((N,2),'f')
def add(track,i,v,pan=0):
 n=min(len(v),N-i)
 if n>0:
  a=v[:n]
  if a.ndim==1:a=a[:,None]*np.array([sqrt(1-pan),sqrt(1+pan)])
  track[i:i+n]+=a
def hit(tr,b,v,pan=0):add(tr,beat_sample(b),v,pan)
def bell(n,d=2.7,piano=False):
 t=sec(d)
 v=sum(sine(t*hz(n)*k)*decay(t,1.54/k**.63)*w for k,w in ([(1,1),(2.002,.48),(3.004,.21),(4.006,.18),(5.018,.095),(7,.024)] if piano else [(1,1),(2.001,.33),(2.73,.104),(4.08,.086),(6.7,.039)]))
 return (v+.026*noise(len(t),807,5500)*decay(t,.034))*env(t,.003,.37)
def drum(kind,a=1):
 t=sec(.68)
 if kind=='kick':
  y=sine(44*t+101*.014*(1-decay(t,.014)))*decay(t,.128)+.165*noise(len(t),900,6800)*decay(t,.008)
 elif kind=='snare':
  y=.64*sine(190*t+.42*(1-decay(t,.018)))*decay(t,.082)
  for start in (0,.011,.022):
   u=np.maximum(t-start,0)
   y+=noise(len(t),1200,6500)*.25*decay(u,.084)*fade(u,0,.001)
 else:
  y=(noise(len(t),6410,13680)+.25*sine(t*9741)+.28*sine(t*7953))*decay(t,.038*a)
 return y*env(t,.0006,.05)
def delayadd(v,dt,g,source=None):
 w=v if source is None else source
 j=round(sr*dt);v[j:]+=w[:-j,::-1]*g
def reverb(v):
 # diffuse stereo velvet-noise response, overlap-add
 size=131072;M=size//2;time=np.arange(M)/sr;res=stereo()
 for i in (0,1):
  ir=rng.normal(size=M)*decay(time,.32)*fade(time,.021,.056)
  ir=np.fft.rfft(ir/np.linalg.norm(ir),size)*fade(np.fft.rfftfreq(size,1/sr),7810,2664)
  for k in range(0,N,M):
   n=min(N-k,size)
   res[k:k+n,i]+=np.fft.irfft(np.fft.rfft(v[k:k+M,i],size)*ir,size)[:n]
 return res
def voice(freq,t,bright,detune):
 # additive wavetable, interpolated at continuous phase
 count=min(int(16900/freq),bright);u=np.arange(8192)/8192
 w=sum(sine(u*h)*((1-h/(count+1))**.7/h) for h in range(1,count+1))
 ph=(t*freq*2**(detune/1200)+rng.random()+.021*sine(t*1.47))*8192
 i=ph.astype(int);return w[i%8192]+(ph-i)*(w[(i+1)%8192]-w[i%8192])
def anthem():
 harm=stereo();kit=stereo();lead=stereo();duck=np.ones(N,'f')
 chords=[(29,[41,48,53,55,56,63]),(37,[44,53,56,60,65]),(32,[39,44,48,51,56,60]),(39,[46,51,55,58,65])]
 for bar in range(46):
  b=bar*4
  chord=([0,0,1,0,1,2,0,1,2,3,1,3][bar] if bar<12 else (bar-12)%4)
  if 20<=bar<=25:chord=[0,1,2,1,3,0][bar-20]
  if bar>=36:chord=[1,3,1,3,0,0,1,3,0,0][bar-36]
  bass,notes=chords[chord]
  if bar==25:bass,notes=36,[43,48,53,55,58,63]
  drop=12<=bar<20 or 26<=bar<36
  first=bar<26
  t=sec(BAR_S+1.14)
  pad=np.zeros((len(t),2))
  for i,n in enumerate(notes):
   f=hz(n)
   for d in [-6,6]:
    ph=t*f*2**(d/1200)+rng.random()+.03*sine(t*.68)
    v=sine(ph)+.31*sine(ph*2)+.13*sine(3*ph)+.068*sine(5*ph)
    if 20<=bar<=37:v+=.118*sine(ph*4)+.24*sine(2*ph+.081*sine(t*4))
    pan=.076*d*(-1)**i;pad+=v[:,None]*[1+pan,1-pan]
  level=.024 if drop else .045 if 20<=bar<26 or bar>=36 else .031
  hit(harm,b,pad*(level*env(t,.24 if b else .035,1.16))[:,None])
  if drop:
   t=sec(BAR_S+.13);wide=np.zeros((len(t),2))
   for n in notes[1:]+[notes[-2]+12]:
    for d in [-18,-11,-5,0,5,11,18]:
     y=voice(hz(n),t,26 if first else 37,d)
     pan=d/21;wide+=y[:,None]*[1-pan,1+pan]
   groove=(.44+.56*fade((t/BEAT_S)%1,.99,.39))*(.79+.21*sine(t/BEAT_S*2-.26))
   hit(harm,b,wide*(env(t,.023,.156)*groove*(.022 if first else .025))[:,None])
   hit(harm,b,.058*(voice(2*hz(bass),t,6,12)+voice(2*hz(bass),t,6,-12))*env(t,.038,.17))
  for j in range(4):
   ts=b+j
   if ts>=182:break
   if drop or 3<=bar<12 or 20<=bar<26 or bar in [36,37]:
    t=sec(BEAT_S+.01);y=np.tanh(1.25*sine(hz(bass)*t)+.13*sine(hz(bass)*2*t))
    hit(harm,ts,y*env(t,.042,.117)*(.28 if drop else .139))
   kicks=[0,1.5,2.75] if drop and bar%2 else [0,1.75,2.5] if drop else [0] if bar<6 else [0,2] if bar<24 or bar>=36 else [0,1,2,3]
   for k in kicks if j==0 and bar<38 else []:
    i=beat_sample(b+k)
    power=.65 if drop else .42 if 6<=bar<12 or bar==36 else .16
    add(kit,i,drum('kick')*power)
    if drop:
     t=sec(.28);duck[i:i+len(t)]=1-.627*decay(t,.135)*fade(t,.28,.15)
   if j in (1,3) and (drop or 6<=bar<9) or (bar in [36,37] and j==2):
    hit(kit,ts,drum('snare')*(.47 if drop else .34))
   if 9<=bar<12:
    r=2**(bar-9)
    for k in range(r):hit(kit,ts+Fraction(k,r),drum('snare')*(.17+.087*j/4))
   if 3<=bar<20 or 26<=bar<38:
    for k in ([0,2,3] if drop else [0,2]):
     hit(kit,ts+Fraction(k,4),drum('hat',1.4 if k==2 else .53)*(.059 if k==2 else .031),.36*(-1)**(j+k))
   if 3<=bar<20 or 23<=bar<36:
    for k in range(4 if bar>=6 else 1):
     n=notes[[1,3,2,4,2,4,3,1][(j*4+k)%8]]+(12 if b+j>=32 else 0)
     t=sec(.54);ph=t*hz(n)
     v=(sine(ph)+.31*sine(2*ph)+.12*sine(ph*4))*decay(t,.085)*env(t,.003)
     hit(harm,ts+Fraction(k,4),v*(.124 if bar<12 else .079),.56*(-1)**k)
  if bar in (0,2,5,20,21,22,23,24) or bar>=41:
   for j,n in enumerate([68,67,65,63,65] if bar%2==0 else [72,70,68,67]):
    hit(lead,b+Fraction(j*3,4),bell(n-(12 if bar>=41 else 0),piano=True)*(.113 if bar>=41 else .067),.25*(-1)**j)
  if drop:
   seq=[68,67,65,63,65] if bar%2==0 else [72,70,68,67]
   for j,n in enumerate(seq):
    if first and j%2:continue
    t=sec((1.21 if j==len(seq)-1 else .777)*BEAT_S)
    ph=t*hz(n)-.004*hz(n)/(tau*5.5)*np.cos(tau*t*5.5)*fade(t,.09,.19)
    y=sine(ph)+.38*sine(2*ph)+.167*sine(3*ph)+.11*sine(4*ph)*decay(t,.28)
    y+=.225*sine(ph*2.006)+.218*sine(ph*.995)+.093*sine(ph*5.021)*decay(t,.13)
    if bar>=32:y+=.4*sine(ph*2.001)
    hit(lead,b+[0,.75,1.5,2.25,3][j],y*env(t,.014,.112)*(.087 if first else .144),.11*(-1)**j)
 for f in (998,1663):
  for j in range(6):add(kit,frame_sample(f)+round(j*sr*BEAT_S/6),drum('snare')*(.19+.034*j),.12*j-.34)
 t=sec(6.35)
 add(harm,round(20.77*sr),(.118*noise(len(t),530,9000)+.092*sine(173*t+30*t*t))*fade(t,0,6.3)*env(t,.1,.061))
 for j in range(1,5):delayadd(lead,.75*BEAT_S*j,.227**j)
 wet=reverb(harm+lead+.38*kit)
 sound=harm*duck[:,None]+kit+lead+.178*wet
 t=sec(105)
 sound*=(1-.964*fade(t,27,27.144)*fade(t,27.692,27.672))[:,None]
 add(sound,frame_sample(652),bell(84,.43)*.066)
 # overlap-add moving cutoff
 for start in range(0,N,8192):
  tm=start/sr
  if tm<20.78 or 41<tm<46.3:
   for ch in range(2):
    x=sound[start:start+8192,ch]
    cutoff=ramp(tm,(0,621),(13,986),(20.78,4800),(41,11700),(46.3,713))
    v=np.pad(x,1024,'reflect');f=np.fft.rfftfreq(len(v),1/sr)
    y=np.fft.irfft(np.fft.rfft(v)/np.sqrt(1+(f/cutoff)**4))
    x[:]=y[1024:-1024]
 return sound
def flight():
 fx=stereo()
 t=sec(105)
 def ctrl(fn):return np.interp(t,np.arange(2520)/24,[fn(i+1) for i in range(2520)])
 burn=ctrl(reheat)
 sp=np.interp(t,[0,6.9,13.85,18,25,32,105],[1150,1740,2230,2710,2230,1610,810])
 for k in range(4):
  phase=np.cumsum(sp*(.983+.012*k+.00096*sine(t*.11+k*.34)))/sr
  y=.52*sine(phase)+sine(.25*phase)+.27*sine(phase*1.245)
  y*=.006*(1+.5*burn)*fade(t,25,13.9)
  add(fx,0,y,k*.46-.68)
 for d in (-.74,.74):
  # two independently decorrelated layers
  def air(lo,hi):
   return np.concatenate([noise(sr*5,lo,hi)*env(sec(5),.005,.008) for i in range(21)])
  n=air(174,611)*.76+air(1360,6340)*.145+air(53,160)*.403
  y=n*(.027+.025*fade(t,12,17)-.029*fade(t,27,35)-.012*fade(t,90,105))
  y+=burn*(air(68,440)*.084+air(620,2800)*.031)*(.93+.13*sine(23*t)+.098*sine(31*t))
  add(fx,0,y,d)
 for f in [194,222,254,546,648,652]+list(range(1721,1828,13)):
  a=sec(.241);v=(noise(len(a),1460,8600)*decay(a,.008)+.45*sine(2184*a)*decay(a,.037)+.49*sine(527*a)*decay(a,.024))*env(a,.0002)
  add(fx,frame_sample(f),v*(.206 if f<300 else .117),.33*sin(f))
 for f in (334,667,1442):
  a=sec(2.3);crack=noise(len(a),152,3600)*decay(a,.122)*.213
  v=sine(35*a+11.25*(1-decay(a,.25)))*decay(a,.56)*.57+crack
  if f==667:
   u=sec(.058);imp=noise(len(u),48,113)*env(u,.002,.031)
   v[:len(u)]+=.31*imp;v[4800:4800+len(u)]-=.23*imp
  add(fx,frame_sample(f),v*env(a,.001)*(.75 if f==1442 else 1))
 return fx
def light():
 a=stereo();t=sec(3.5)
 v=.282*sine(43.65*t+69*(1-decay(t,1.04)))*np.exp(-((t-2.208)/.934)**2)
 add(a,44*sr,v*env(t,.13,.27))
 for j,f in enumerate([1110,1134,1187,1275,1330,1360,1390,1429,1441,1663,1830,1996,2010,2038,2056,2080]):
  add(a,frame_sample(f),bell([77,80,84,79][j%4])*.128,.49*sin(j*11))
 for j,n in enumerate([65,72,77,79,80,84]):
  t=sec(2.24);d=.19*j
  add(a,58*sr,(.083*sine(hz(n)*t)+.017*sine(hz(n)*2.002*t))*fade(t,d,2)*fade(t,2.23,2.001),(-1)**j*.63)
 for j,n in enumerate([68,72,75,79]):
  add(a,3990000, .09*bell(n,3.6),.43*cos(7*j))
 t=sec(27)
 for j,n in enumerate([72,80,87]):
  add(a,58*sr,.018*sine(hz(n)*t+.09*sine(t*.65))*env(t,2,2),(-1)**j*.68)
 return a+.362*reverb(a)
def meter(path):
 run=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',path,'-map','0:a:0','-af','ebur128=peak=true','-f','null','-'],stderr=subprocess.PIPE,text=True,check=True)
 q=run.stderr.split('Summary:')[-1];return [float(re.search(k+r'\s*(-?[\d.]+)',q).group(1)) for k in ('I:','Peak:')]
def master():
 os.makedirs('out/audio',exist_ok=True)
 y=stereo()
 for k,fn in enumerate([anthem,flight,light]):
  a=fn();np.save('out/audio/'+fn.__name__+'.npy',a)
  print(fn.__name__,np.std(a),np.max(abs(a)),flush=True)
  y+=a;del a
 cut=5001600
 x=np.linspace(0,1,N-cut)
 gain=(np.exp(-3.9*x)-exp(-3.9))/(1-exp(-3.9))
 dither=(rng.random(y.shape)-rng.random(y.shape))/32768
 path='out/audio/master.wav'
 gain0=.86
 for j in range(5):
  samples=.79*np.tanh(gain0*y/.79)
  samples+=dither
  samples[cut:]*=gain[:,None]
  with wave.open(path,'wb') as w:
   w.setparams((2,2,sr,N,'NONE','NONE'));w.writeframes(np.round(samples*32767).astype('<i2').tobytes())
  lufs,peak=meter(path);print('Pass',j,lufs,peak,flush=True)
  if abs(lufs+16)<.24 and peak<=-1.65:break
  gain0*=10**(min(-16-lufs,-1.78-peak)/20)
 assert -17<=lufs<=-15 and peak<=-1
if __name__=='__main__':master()
