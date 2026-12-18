import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve, lfilter, butter
DUR=12; SR=44100; N=round(SR*DUR); TAU=2*np.pi
rng=np.random.default_rng(78)
mix=np.zeros((2,N))
span=lambda d:np.arange(round(d*SR))/SR
hz=lambda m:440*2**((m-69)/12)
def put(t,x,g,p):
    i=round(t*SR); n=min(len(x),N-i)
    if n>0: mix[:,i:i+n]+=np.sqrt([[1-p],[p]])*g*x[:n]
def bell(t,m,g,p):
    u=span(4); w=TAU*hz(m)*u
    a=sum(v*np.exp(-d*u)*np.sin(r*w) for r,v,d in [(1,1,2),(2.004,.36,3),(3.993,.21,4),(5.42,.13,9),(8.92,.09,27)])
    put(t,a*(1-np.exp(-410*u)),g,p)
for start,base,notes,melody in [
 (0,38,[50,57,64,66],[62,69,76,73,69,66,64,57]),
 (4,35,[50,54,61,69],[59,66,73,76,78,73,69,64]),
 (8,38,[45,50,57,62,66,69,76],[50,57,62,66,69,76,81])]:
    u=span(6)
    env=(1-np.exp(-2.6*u))*np.exp(-1.7*np.maximum(u-3.55,0))
    for i,m in enumerate([base]+notes):
        for j in [-1,1]:
            w=TAU*(hz(m)+j*.18)*u+j*.16*np.sin(3*u+i)
            put(start,env*(np.sin(w)+.19*np.sin(2*w)+.07*np.sin(3*w)),.055 if i else .14,.5+.35*j)
    for i,m in enumerate(melody):
        t=start+i*(.25 if start==8 else .5)
        p=.5-.34*np.cos(.5*TAU*t)
        bell(t,m,.44 if i%4==0 else .27,p)
        if start==4: bell(t+.25,m+7,.11,1-p)
for i,m in enumerate([38,50,57,66,74,81]): bell(10,m,.32-i*.03,.25+.1*i)
dry=mix.mean(axis=0)
for c in mix:
    u=span(3.6)
    ir=lfilter(*butter(2,4700,fs=SR),rng.normal(size=len(u)))*np.exp(-2*u)*(u>.03)
    c+=fftconvolve(dry,ir)[:N]*.012
u=span(DUR)
mix*=np.minimum(1,u*40)*np.minimum(1,(DUR-u)/1.35)**1.5
peak=np.max(abs(mix))
assert np.isfinite(peak) and peak>.01
wavfile.write('build/audio.wav',SR,(mix.T*(28500/peak)).astype(np.int16))
