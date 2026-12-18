import sys, moderngl as gl, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
W,H,FPS,DUR,SR=2560,1440,60,60,44100
N_FRAMES=int(round(DUR*FPS)); N_SAMPLES=int(round(DUR*SR))
TAU=2*np.pi
# eye, angles and focal length, flight arc, sun, zenith, horizon, direct, sky fill, cloud deck, haze and snow, harmony, wind and water
SHOTS=[
 ((-.72,1.02,-.6),(.64,1.37,1.05),(-.32,.012,.015,1.32),(.10,-.125,-.025,1.18),(-.09,.03,.06),
  (-.115,.094),(.035,.122,.268),(1.42,.426,.13),(2.2,.86,.32),(.18,.24,.41),(.27,.735,.556),(.12,1.4), (50,45,47),(.94,.03)),
 ((-.44,.061,-1.02),(.16,.024,.64),(.18,.025,-.021,1.05),(-.086,.1,.015,1.09),(.142,-.028,.0),
  (1.26,.38),(.018,.115,.335),(.51,.757,1.04),(1.84,1.51,1.15),(.32,.49,.72),(2.61,2.02,.627),(.061,.94), (43,50,45),(.42,.96)),
 ((.45,.69,-1.02),(.27,.27,2.15),(-.59,-.75,-.138,1.11),(.81,-.21,.108,1.05),(-1.23,.016,.05),
  (-1.26,.65),(.027,.195,.432),(.75,.99,1.19),(1.78,1.59,1.19),(.34,.52,.78),(2.9,1.5,.54),(.10,1.5), (47,43,50),(.79,.55)),
 ((-1.87,1.825,-.72),(.84,2.41,1.08),(.726,-.137,.066,1.08),(-.398,-.034,-.065,1.21),(.04,.14,-.16),
  (-1.27,.19),(.01,.055,.18),(.74,.66,.651),(2.58,1.19,.477),(.185,.305,.542),(.58,1.02,.557),(.112,1.385), (40,47,45),(.99,.05)),
 ((-.65,.18,-.9),(.34,.027,.92),(.32,-.054,-.035,1.14),(-.12,.082,.021,1.25),(.05,-.045,.04),
  (.143,.101),(.045,.052,.174),(1.382,.29,.053),(2.87,.83,.209),(.155,.218,.338),(1.504,1.34,.59),(.092,1.52), (43,50,45),(.7,1.15)),
 ((.35,.016,-.75),(-.26,.085,.36),(-.21,.049,.01,1.13),(.047,.334,0,1.06),(.01,-.009,0),
  (-.232,.398),(.00095,.0041,.022),(.273,.124,.182),(.088,.157,.301),(.028,.057,.143),(1.84,.52,.734),(.043,.837), (47,43,50),(.35,.65))]
beat=DUR/(12*len(SHOTS))
span=lambda d:np.arange(round(SR*d))/SR
def filt(x,f):return lfilter(*butter(2,np.array(f)*2/SR,btype='band'),x)
mix=np.zeros((2,N_SAMPLES))
def put(x,t,g,pan=.5):
    i=max(0,round(t*SR)); n=max(0,min(len(x),N_SAMPLES-i))
    if n: mix[:,i:i+n]+=x[:n]*g*np.sqrt([[1-pan],[pan]])
def fade(x):return np.sin(np.clip(x,0,1)*TAU/4)**2
def noise(r,t,lo,hi):
    x=filt(r.standard_normal(len(t)),[lo,hi])
    return x/x.std()
chords={50:[50,57,61,64,66],45:[45,52,57,59,64],47:[47,54,57,62,66],43:[43,50,57,59,62],40:[40,52,55,59,66]}
r=np.random.default_rng(56)
for a,s in enumerate(SHOTS):
    for j,b in enumerate(s[-2]):
        k=3*a+j; start=4*k*beat; chord=chords[b]
        strength=(.58+.47*np.sin(k/17*np.pi))*(1.17 if 9<=k<15 else 1)
        for l,m in enumerate([b-12]+chord):
            t=span(7); f=440*2**((m-69)/12); p=TAU*f*t
            env=fade(t/(.86+.19*l))*fade((7-t)/3.9)
            for detune,pan in [(-.0017,.21),(.0019,.79)]:
                q=p*(1+detune)+r.uniform(0,TAU)+.118*np.sin(TAU*(4.1+.07*l)*t)
                x=np.sin(q)+.24*np.sin(2*q)+.105*np.sin(3*q)+.054*np.sin(4*q)+.027*np.sin(6*q)
                put(x*env,start,.041*strength*(1.48 if not l else .71),pan)
        pattern=[(0,1,0),(.52,3,0),(1.5,4,0),(2.5,2,0),(3,3,0)]
        if k<3 or k>14:pattern=[(0,2,0),(1.5,4,0),(2.5,3,0)][:2+(k%2)]
        if 5<=k<=14:pattern+=[(2,1,12),(3.5,2,12)]
        if k==17:pattern=[(0,0,0),(.07,1,0),(.14,3,0)]
        for u,l,octave in pattern:
            t=span(5); f=440*2**((chord[l]+octave-69)/12); p=TAU*f*t
            x=sum(g*np.cos(p*h*(1+h*h*.000056))*np.exp(-t*(.84+h*.42)) for h,g in enumerate([0,1,.52,.18,.088,.042,.025]) if g)
            x=(x+.05*noise(r,t,410,1800)*np.exp(-48*t))*fade(t/.009)*fade(5-t)
            put(x,start+u*beat,.134*(1 if u==0 else .68)*strength,r.uniform(.27,.73))
t=span(DUR)
dry=mix.copy()
for c in range(2):
    d=span(3.8)
    ir=noise(r,d,165,5400)*np.exp(-1.77*d)*fade(d/.09)
    mix[c]+=fftconvolve(dry[1-c],ir/np.linalg.norm(ir)*.39)[:N_SAMPLES]
    wind,water=[np.interp(t,np.ravel([(a*10+1,a*10+8) for a in range(6)]),np.repeat([s[-1][l] for s in SHOTS],2)) for l in range(2)]
    gust=.72+.17*np.sin(t*1.37+c*.5)+.10*np.sin(3.21*t)
    wash=.63+.21*np.sin(1.92*t)+.14*np.sin(3.4*t+c)+.06*np.sin(10.4*t)
    mix[c]+=wind*gust*(.021*noise(r,t,40,222)+.006*noise(r,t,280,1050))
    mix[c]+=water*wash*(.021*noise(r,t,130,700)+.013*noise(r,t,680,5600))
for start,pan in [(7.6,.23),(12.5,.76),(16.3,.17),(22.1,.81),(51.3,.29)]:
    for j in range(3):
        d=span(.32); f=1700+280*j+510*np.sin(14*d+j)+70*np.sin(87*d)
        put(np.sin(TAU/SR*np.cumsum(f))*fade(d/.065)*fade((.32-d)/.17),start+j*.39,.009,pan)
mix*=fade(t/2)*fade((DUR-t)/3.2)
peak=np.max(np.abs(mix))
assert np.isfinite(peak) and peak>.001 and mix.shape==(2,N_SAMPLES)
wavfile.write('build/audio.wav',SR,(mix.T*(.775*32767/peak)).astype('i2'))

ctx=gl.create_standalone_context(backend='egl',require=430)
quad=ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1],'f4'))
vs='#version 430\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0,1);}'
src=open('scene.frag').read()
def fsq(i):
    code=f'#version 430\n#define SCENE {i}\n'+src
    if i<0:return ctx.compute_shader(code),None
    pr=ctx.program(vertex_shader=vs,fragment_shader=code)
    return pr,ctx.simple_vertex_array(pr,quad,'p')
def U(pr,**kw):
    for k,v in kw.items():
        if k in pr:pr[k].value=v
passes={i:fsq(i) for i in range(-2,4)}
def run(i,fbo=None,**kw):
    p,vao=passes[i];U(p,**kw)
    if vao:
        fbo.use();vao.render(gl.TRIANGLE_STRIP)
    else:
        p.run(C//8,C//8,D//4);ctx.memory_barrier();ctx.finish()
rng=np.random.default_rng(137)
for u,vol,n in [(0,False,1024),(1,True,128)]:
    size=(n,)*(2+vol)
    tex=(ctx.texture3d if vol else ctx.texture)(size,4,rng.integers(256,size=size+(4,),dtype='u1'))
    tex.use(u)
logo=Image.new('L',(W,H))
draw=ImageDraw.Draw(logo)
font=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',round(H*.093))
word='ALPENGLOW'
widths=np.array([font.getlength(c)+H*.043 for c in word])
for i,c in enumerate(word):
    draw.text((W/2-widths.sum()/2+widths[:i].sum()+widths[i]/2,H*.615),c,255,font,anchor='mm')
for side in [-1,1]:
    draw.line([(W/2+side*H*x,H*y) for x,y in [(0,.498),(.021,.52),(.124,.52)]],215,max(1,H//650))
tex=ctx.texture((W,H),1,logo.tobytes());tex.use(7)
M,C,D,SS=10240,768,128,2
def target(size,ch=4,dtype='f2'):
    x=ctx.texture(size,ch,dtype=dtype)
    x.repeat_x=x.repeat_y=False
    return x,ctx.framebuffer([x])
def volume(n):
    v=ctx.texture3d((C,C,D),n,dtype='f2'); v.repeat_z=False
    return v
cloud=volume(1)
cache={}
films=[target((W*SS,H*SS)) for _ in range(2)]
out,fb=target((W,H),3,'f1')
def scene(a,t,idx):
    eye,end,rot,last,arc,(az,el),sky,hz,light,fill,deck,(fog,snow),_,_=SHOTS[a]
    sun=np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)
    args=dict(act=a,sun=sun,sky=sky,hz=hz,light=light,fill=fill,deck=deck,fog=fog,snow=snow)
    if a not in cache:
        h,hf=target((M,M),2,'f4'); al,af=target((M,M)); v=volume(2)
        run(0,hf,**args);h.build_mipmaps();h.use(2)
        run(1,af,**args);al.build_mipmaps()
        hf.release();af.release()
        cloud.bind_to_image(0);run(-1,**args)
        cloud.use(4);v.bind_to_image(1);run(-2,**args)
        cache[a]=(h,al,v)
        assert np.frombuffer(v.read(),dtype='f2')[::3478].max()>.1, 'Empty cloud volume'
    for x,j in zip(cache[a],(2,3,5)):x.use(j)
    u=(t-10*a+1)/12
    L=lambda x,y:np.array(x)*(1-u)+np.array(y)*u
    x,f=films[idx]
    pos=L(eye,end)+np.sin(np.pi*u)*np.array(arc)
    angles=L(rot,last)
    if a==2:
        river=lambda z:-.77*np.sin(z*1.73-.42)-.088*np.sin(z*4.7+.32)
        z=pos[2]
        pos[0]=.36*pos[0]+.64*river(z)
        angles[0]=.28*angles[0]+.72*np.arctan2(river(z+.81)-pos[0],.81)
    run(2,f,**args,eye=tuple(pos),cam=tuple(angles),tm=t,pix=1/(H*SS))
    x.build_mipmaps(max_level=7);x.use(8+idx)
def frame(t):
    a=int((t+1)//10); a=min(a,5)
    b=max(0,a-1) if t<10*a+1 else a
    for j in list(cache):
        if j not in (a,b):
            for x in cache.pop(j):x.release()
    scene(b,t,0)
    if b!=a:scene(a,t,1)
    else:films[0][0].use(9)
    run(3,fb,blend=float(fade((t-10*a+1)/2)) if b!=a else 0.,title=float(fade((t-.8)/1.6)*fade((6.7-t)/1.8)),opacity=float(fade((t+.15)/1.4)*fade((60-t)/2.15)))
    return fb.read(components=3)
for i in range(N_FRAMES):
    sys.stdout.buffer.write(frame(i/FPS))
    if (i+1)%180==0:print(f'frame {i+1}/{N_FRAMES}',file=sys.stderr,flush=True)
