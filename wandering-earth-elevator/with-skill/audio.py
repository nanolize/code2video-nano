FPS=24; DUR=45; SR=48000
WARN=5; BRIDGE=5.7; CLAMP=7.5; CLEAR=9.5; IGN=10.5; LIFT=12; BREAK=24.5; CUT=32
JETS=(32.45,33.4,34.3,36.8,38.5,39.3); DOCK=39.8; FADE=44.4

if __name__=='__main__':
 import numpy as np,wave
 from numpy import exp,sin,pi
 N_SAMPLES=int(round(DUR*SR)); tau=2*pi
 air,fx,music=np.zeros((3,2,N_SAMPLES))
 def span(d):return np.arange(round(SR*d))/SR
 def ramp(x):return .5-.5*np.cos(pi*np.clip(x,0,1))
 def env(t,a,r):return ramp(t/a)*ramp((t[-1]-t)/r)
 def shape(t,*keys):return np.interp(t,*np.reshape(keys,(-1,2)).T)
 def noise(t,l,h):
    n=len(t); k=min(n//2,round(2.5*h*n/SR))
    f=np.arange(1,k+1)*SR/n
    z=(rng.normal(size=k)+1j*rng.normal(size=k))/np.sqrt((1+(l/f)**6)*(1+(f/h)**6))
    x=np.fft.irfft(np.r_[0,z],n)
    return x/x.std()
 def put(bus,x,s,g,p=0):
    i=round(s*SR); a=max(0,-i); b=min(len(x),N_SAMPLES-i)
    if b>a:
        for u,m in zip(bus,(-1,1)):u[i+a:i+b]+=x[a:b]*(g*np.sqrt(1+p*m))
 rng=np.random.default_rng(29)
 t=span(DUR)
 for p in (-.85,.85):
    sea=.6+.35*sin(t*1.8+p)+.15*sin(t*3.7)
    put(air,(noise(t,90,720)*.18+noise(t,580,5100)*sea*.085)*shape(t,0,1,7,.94,13,.4,18,0),0,1,p)
    gust=(1+.42*np.tanh(noise(t,.4,5)))*shape(t,0,0,10,.08,14,.65,19,.83,20,.52,22,1,23.9,.77,BREAK,.25,30,0)
    put(air,noise(t,30,215)*gust+noise(t,170,1250)*gust**2*.54,0,.48,p)
    put(air,noise(t,1300,6500)*shape(t,0,0,18,0,21,.85,23.8,1,BREAK,.06,27,0),0,.12,p)
    put(air,noise(t,55,180)*(.8+.17*sin(5*t+p)),0,.05,p)
    hum=sum(sin(t*tau*f+.6*sin(3*t+p)+p*f)/i for i,f in enumerate([54.6,109,219.6,382],1))
    put(air,hum*shape(t,0,1,8,1,14,.3,CUT,.15,33,.6,DOCK,.85,41,1.25),0,.092,p)
 air[:,:480]-=air[:,:1]*exp(-span(.01)*1300)
 rng=np.random.default_rng(41)
 def burst(s,d,l,h,g,p=0,a=.006,r=.7):
    t=span(d); put(fx,noise(t,l,h)*env(t,a,r*d),s,g,p)
 def hit(s,g,p=0,k=1):
    t=span(2)
    x=sum(sin(tau*f*k*t)*exp(-b*t)*v for f,b,v in ((72,8,1),(169,10,.65),(410,5,.32),(703,11,.28),(1553,6,.11),(2841,22,.13)))
    put(fx,(x+noise(t,250,6800)*exp(-48*t))*env(t,.001,.3),s,g,p)
 for s in np.arange(WARN,IGN,.8):
    t=span(.37); q=tau*(690*t-1.3*(1-exp(-45*t)))
    put(fx,(sin(q)+.38*sin(2*q)+.13*sin(3*q))*env(t,.023,.082),s,.24,-.3)
 for s,end,p in ((BRIDGE,8,-.65),(CLAMP,CLEAR,.64)):
    hit(s,.72,p); burst(s,.46,1300,4900,.29,p)
    t=span(end-s); v=env(t,.25,.41)
    q=tau*np.cumsum(56+45*v+sin(15*t))/SR
    put(fx,(sin(q)+.38*sin(5*q)+.23*sin(10*q)+.59*noise(t,110,890))*v,s,.29,p)
 hit(8,.51,-.65,.78)
 for s in (CLEAR,DOCK):
    hit(s,1.39,-.54,.85); hit(s+.16,1.24,.54,1.08)
    burst(s+.11,1.32,770,5600,.27,.23,.08)
 burst(CLEAR-.44,2.06,270,2000,.39,-.45,.22)
 for i,p in enumerate((-.68,.58,-.17,.26)):
    s=IGN+i*.09; t=span(CUT-s+.04*i)
    q=tau*((41.5+i*.66)*t-8*(1-exp(-1.8*t)))+.2*sin(23*t)
    power=shape(t+s,s,.15,s+.72,.85,LIFT,1,14,.97,21,.72,BREAK,.53,29,.36,30.95,.34,CUT+.04*i,.05)*env(t,.034,.065)
    x=.69*sin(q)+.3*sin(q*2)+noise(t,28,155)+noise(t,120,670)*.44+noise(t,620,4250)*.17
    put(fx,x*power*(1+.29*np.tanh(noise(t,3,19))),s,.39,p)
    burst(s,.39,36,560,1.17,p,.012,.9); burst(s,.105,430,3300,.53,p)
    for dt in (.31,.78,1.28):put(fx,x[:SR*4]*env(t[:SR*4],.14,2.7),s+dt,.19/(1+dt),-p)
 for p in (-.83,.83):
    burst(IGN+.23,5.7,450,6000,.31,p,1.4)
    burst(LIFT,3.8,30,105,.38,p,.24)
 hit(CUT,.62,0,.65);burst(CUT,.63,300,3200,.19)
 for i,s in enumerate(JETS):
    p=.61*(-1)**i
    hit(s,.21,p,1.4);burst(s,.27,820,6700,.29,p);burst(s,.38,145,890,.25,p)
 t=span(5.2)
 put(fx,env(t,.23,.17)*sum(sin(tau*f*t+sin(t*4)) for f in (63,126.3,252.7,379.2)),DOCK,.122)
 rng=np.random.default_rng(7)
 def note(s,d,m,g,kind=0,a=.26,r=.53):
    t=span(d+r); f=440*2**((m-69)/12)
    v=env(t,a,r)
    h=np.arange(1,min(25,int(8800/f)))
    amp=h**(-(.96,.8,1.75,1.42)[kind])
    if kind==0:amp*=.61+.74*exp(-((h*f-1260)/880)**2)
    if kind==1:amp*=.45+exp(-((h*f-670)/470)**2)
    if kind==2:amp[3::4]*=3
    if kind==1:v*=.87+.26*exp(-((t-a)/.23)**2)
    amp/=np.linalg.norm(amp)
    z=np.zeros(513,complex)
    z[h]=amp*np.exp(1j*(rng.uniform(-pi,pi,len(h)) if kind!=1 else h*.17))
    wavelet=np.fft.irfft(z)*512
    n=(6,4,4,1)[kind]
    for p in np.linspace(-.85,.85,n) if n>1 else (0,):
        j,w,b=rng.uniform(size=3)
        q=(1+(p+.4*j-.2)*.005)*t+(.00029,.00008,.00017,.00003)[kind]*sin((29+5*w)*t+b*tau)+.00036*sin(4*t+j*tau)
        if kind==1:q+=.002*exp(-t*16)
        u=(q*f+b)*1024; i=u.astype(int)
        x=wavelet[i%1024]*(1-u+i)+wavelet[(i+1)%1024]*(u-i)
        put(music,x*v*(.91+.09*sin(t*4+tau*w)),s,g/n**.5,p)
 chords=[(0,38,[45,53,60,64],.34),(6,34,[41,50,57,65],.45),(9,36,[43,50,55,64],.56),
    (LIFT,38,[45,53,60,64],.8),(15,34,[41,50,57,65],.81),(18,29,[41,48,57,64],.87),
    (21,36,[43,52,55,62],.93),(BREAK,34,[41,50,57,65,72],1.03),(28.5,36,[43,50,55,64,72],.87),
    (CUT,38,[45,57,64,69],.21),(36.8,36,[43,52,55,62],.34),(DOCK,38,[45,54,57,64,69],1.18)]
 for (s,m,vo,g),end in zip(chords,[c[0] for c in chords[1:]]+[DUR]):
    d=end-s; a=.13 if s==LIFT else .26 if s==DOCK else .63
    note(s,d,m-12,.41*g,3,a); note(s,d,m,.39*g,3,a)
    for j,h in enumerate(vo):
        note(s,d,h,.265*g,0,a)
        note(s,d,h+12,.157*g,2,.83,1.34)
        if g>.5 and j<3:note(s,d,h,.32*g,1,a)
    if 6<=s<BREAK:
        for i,b in enumerate(np.arange(0,d,.375)):
            note(s+b,.105,vo[(0,1,0,2)[i%4]],g*(.48 if i%4==0 else .3),0,.033,.21)
 for s,dt,g in ((.52,1.12,.28),(LIFT,.75,.49),(18,.75,.55),(BREAK,1,.64),(DOCK,1.16,.81)):
    for j,m in enumerate((57,62,64,69)):
        note(s+j*dt,dt*(1.44 if j==3 else 1),m,g,1,.18,.54)
        note(s+j*dt,dt,m+12,g*.42,0,.23,.76)
 for s in (6,9,IGN,LIFT,13.5,15,18,19.5,21,22.5,BREAK,28.5,DOCK):
    t=span(2.4); u=43*t+3*(1-exp(-24*t))
    x=(sin(tau*u)+.53*sin(2.04*tau*u)+.43*noise(t,150,900)*exp(-12*t))*exp(-4*t)
    put(music,env(t,.004,.36)*x,s,.76 if s<LIFT else 1.39)
 for s in (LIFT,BREAK,DOCK):
    for p in (-.84,.84):
        t=span(4.3);put(music,noise(t,2900,11800)*env(t,1.36,3),s-1.34,.117,p)
 for bus,d,g in ((music,4,.43),(fx,1.6,.18)):
    t=span(d); n=2**(N_SAMPLES+len(t)).bit_length()
    for ch in bus:
        ir=noise(t,180,4900)*exp(-6.9*t/d)*env(t,.08,.27)
        ch+=np.fft.irfft(np.fft.rfft(ch,n)*np.fft.rfft(ir,n),n)[:N_SAMPLES]*g/np.linalg.norm(ir)
 t=span(DUR)
 mix=.86*np.tanh((air+fx+music)*.145)*ramp((DUR-t)/(DUR-FADE))
 assert mix.shape==(2,N_SAMPLES) and .01<np.max(abs(mix))<.87
 with wave.open('build/audio.wav','wb') as w:
    w.setparams((2,2,SR,N_SAMPLES,'NONE',''))
    w.writeframes((mix.T*32767).astype('<i2').tobytes())
