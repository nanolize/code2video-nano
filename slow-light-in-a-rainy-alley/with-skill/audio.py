import json,wave
import numpy as np
SR,DUR=44100,45
N=round(SR*DUR)
rng=np.random.default_rng(823)
rand=rng.uniform
sin=np.sin
tau=2*np.pi
span=lambda d: np.arange(round(SR*d))/SR
t=span(DUR)
mix=np.zeros((2,N))
s=open('scene.js').read().split('const shots=')[1].split('const lamps')[0]
shots=json.loads(s.replace(',.',',0.').replace('-.','-0.'))
def cam(t):
    i=min(len(shots)-2,sum(row[0]<t for row in shots[1:]))
    p,a,b,n=[np.array(shots[j][:4]) for j in [max(0,i-1),i,i+1,min(i+2,len(shots)-1)]]
    d=b[0]-a[0];f=(t-a[0])/d
    return (a+(b-a)*f*f*(3-2*f)+d*f*(1-f)*((1-f)*(b-p)/(b[0]-p[0])-f*(n-a)/(n[0]-a[0])))[1:]
def cue(start,x,c=343):
    a=start
    for i in range(13): a=start+np.linalg.norm(cam(a)-x)/c
    return a
lights=[(r[7][:3],r[0],r[7][3]) for r in shots if len(r)>7]
def put(x,a,g,p):
    i=round(a*SR);l=max(-i,0);h=min(len(x),N-i)
    if h>l: mix[:,i+l:i+h]+=x[l:h]*g*np.sqrt([[1-p],[p]])
def noise(t,lo,hi):
    n=len(t);f=np.fft.rfftfreq(n,1/SR)
    x=np.fft.irfft(np.fft.rfft(rng.normal(size=n))/np.sqrt((1+(lo/(f+.01))**4)*(1+(f/hi)**4)),n)
    return x/x.std()
smooth=lambda x: (np.clip(x,0,1)**2)*(3-2*np.clip(x,0,1))
def ring(m,a,g,p,decay=2.34):
    u=span(7.6)
    w=tau*440*2**((m-69)/12)*u
    z=sum(b*sin(w*k*(1+.00043*k*k))*np.exp(-u*(.61+.39*k)/decay) for k,b in enumerate([0,1,.42,.14,.052,.024]) if k)
    put((z+.18*sin(w*1.0019)*np.exp(-u/2.6))*(1-np.exp(-u*51))*smooth((7.6-u)/2),a,g,p)
for p in [.07,.93]:
    gust=noise(t,.03,.22)
    put(noise(t,56,354)*(.91+.12*gust),0,.101,p)
    put(noise(t,470,3500)*(1+.21*gust),0,.022,p)
    put(noise(t,3300,8800)*(.96+.11*gust),0,.008,p)
    for a in [1,6,11,16.3,25.4,31,39.9]:
        u=span(4)
        put(sin(tau*rand(79,102)*u+.38*sin(7*u))*sin(2.2*u)**2*sin(np.pi*u/4)**2,a,.038,p)
for i,(x,on,off) in enumerate(lights):
    a,b=[cue(q,x,5) for q in [on,off]]
    for j,o in enumerate([on,off]):
        u=span(.38)
        for k in [0,1]:
            h=(.74*noise(u,1300,5750)+sin(tau*(2200-620*k)*u))*np.exp(-u*317)+.47*sin(tau*(572-71*j)*u)*np.exp(-u*68)
            put(h,cue(o,x)+k*.021,(.48 if not i else .17)*(1-k*.48),[.38,.21,.8][i])
    if i:
        ring([0,74,81][i],a,.18,.2 if i==1 else .8,1.29)
        ring(62,a+.049,.119,.52)
    if i==2:
        env=smooth((t-cue(on,x))/.068)*smooth((cue(off,x)-t)/.14)
        put((.52*sin(tau*100*t)+.2*sin(tau*200*t)+.13*sin(tau*700*t)+.35*noise(t,492,1650))*env*(1+.37*sin(tau*50*t)),0,.047,.85)
    if i==0:
        light=smooth((t-a)/5.1)*(.22+.78*smooth((b+5.8-t)/6.7))*smooth((44.9-t)/2.7)
        ring(69,a,.146,.41)
        ring(76,a+.67,.089,.63)
for side in [-1,1]:
    for j in range(5):
        x=[side*2.58,0,6-4.66*j]
        for a in np.arange(np.sqrt(3.91/4.905)-j*.79-(side+1)*.24,DUR,4.23):
            u=span(.61);f=rand(580,1510)
            r=sin(tau*f*u*(1+1.76*u))*np.exp(-u*42)+.22*noise(u,2540,7450)*np.exp(-u*94)
            put(r*smooth(u*670),cue(a,x),rand(.09,.28)/(1+np.linalg.norm(cam(a)-x)*.084),.5+.32*side)
for a in [1.1,2.69,6.21,12.5,17,18.88,23.61,28.14,32,36.33,42.13]:
    u=span(1.22)
    put(noise(u,290,1240)*sin(91*u+2*sin(u*16))**6*sin(np.pi*u/1.22)**2,a,.033,rand(.1,.9))
for a,chord in [(0,[38,45,53,64,69]),(8,[34,41,50,57,65]),(14,[41,48,57,60,67]),(20,[36,43,52,62,67]),(26,[31,43,50,58,65]),(31.5,[34,41,50,57,64]),(36.5,[38,45,53,64,69])]:
    env=smooth((t-a+1)/3)*smooth((a+9.6-t)/3.7)*light
    for j,m in enumerate(chord):
        f=440*2**((m-69)/12)
        for p in [.23,.77]:
            w=tau*f*t*(1+rand(-.0015,.0015))+.32*sin(t*rand(2,4))
            put(env*(sin(w)+.194*sin(2*w+.73)+.076*sin(3*w))*(1+.13*sin(t*1.47+p)),0,.155/(1+.58*j),p)
    if a:
        for k,j in enumerate([2,4,3]):
            ring(chord[j]+12,a+[0,.75,2.98][k],(.117-.012*k)*(.41 if a>35 else 1),rand(.23,.77))
for i in range(2):
    u=span(2.9)
    impulse=noise(u,230,4400)*np.exp(-u*2.47)*smooth((u-.029)*27)
    impulse*=.226/np.linalg.norm(impulse)
    for a in [.056,.104,.167]: impulse[int((a+i*.005)*SR)]+=.131
    size=1<<22
    mix[i]+=np.fft.irfft(np.fft.rfft(mix[i],size)*np.fft.rfft(impulse,size),size)[:N]
mix=np.tanh(mix*.873)*.865*smooth((45-t)/.6)
peak=np.abs(mix).max()
assert .01<peak<.9 and mix.shape==(2,N)
with wave.open('build/audio.wav','w') as f:
    f.setparams((2,2,SR,N,'NONE',''))
    f.writeframes((mix.T*32767).astype('<i2').tobytes())
