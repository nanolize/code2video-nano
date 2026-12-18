import sys, moderngl as gl,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
from PIL import Image,ImageFont,ImageDraw
W,H,FPS,DUR,SR=1280,720,24,12,44100
N_FRAMES,N_SAMPLES=round(DUR*FPS),round(DUR*SR)
SHOTS=[
 (0,'Sunlit Coral Canyon',[38,45,54,61,64,69,76],[81,88,85,90,83]),
 (4,'Jellyfish Bloom',[35,47,54,57,62,66],[78,85,81,74,83,90,85,78]),
 (8,'Abyssal Cathedral',[31,43,50,59,62,69],[76,81,78])]
TAU=2*np.pi
mix=np.zeros((2,N_SAMPLES))
def span(d): return np.arange(round(d*SR))/SR
def ease(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def put(x,start,g,pan):
    i=round(start*SR); n=min(len(x),N_SAMPLES-i)
    if n>0: mix[:,i:i+n]+=g*x[:n]*np.sqrt([[1-pan],[pan]])
def filt(x,f): return sosfilt(butter(2,f,fs=SR,btype='band',output='sos'),x)
def hz(m): return 440*2**((m-69)/12)
def score():
    rng=np.random.default_rng(26)
    t=span(DUR)
    for p in (0,1):
        x=rng.standard_normal(N_SAMPLES)
        put((filt(x,[38,310])+filt(x,[350,1800])*.045)*(.8+.3*np.sin(1.6*t+p)+.18*np.cos(3*t))*(1-.54*ease((t-3)/2)),0,.72,p)
    for s,_,chord,notes in SHOTS:
        u=t-s
        env=ease((u+1)/1.8)*ease((5-u)/1.8)
        if s==8: env*=1-ease((u-1)/2.8)
        for j,m in enumerate(chord):
            for k in (-1,1):
                a=TAU*hz(m)*(1+k*.0016)*t+.34*np.sin(1.7*t+j)+k*j
                put(env*(np.sin(a)+.15*np.sin(a*2+.7*np.sin(3*t)))*(.75+.24*np.cos(j+2*u)),0,.13/(1+.22*j),.5+k*.36)
        x=span(3)
        for j,m in enumerate(notes):
            a=TAU*hz(m)*x+.45*np.sin(4*x)
            y=sum(np.sin(a*f)*g*np.exp(-x*f*1.7) for f,g in [(1,1),(2.003,.36),(3.98,.12)])
            put(y*ease(x/(.016 if s==4 else .16)),s+.23+j*3.55/len(notes),.14 if s==4 else .049,rng.uniform(.1,.9))
    x=span(4.2)
    a=TAU*np.cumsum(190+104*ease(x/1.55)-78*ease((x-1.7)/2)+2*np.sin(15*x))/SR
    put(np.sin(np.pi*x/4.2)**2*(np.sin(a)+.37*np.sin(2*a)+.19*np.sin(3*a)),3.69,.092,.62)
    for j,m in enumerate([26,38,45,54,64,69]):
        put(ease((t-8.4)/1.95)*np.sin(TAU*hz(m)*t+.21*np.cos(j+t)),0,.23/(1+.45*j),.4+.2*(j%2))
    for channel in mix:
        h=span(3)
        ir=filt(rng.normal(size=len(h)),[130,4800])*np.exp(-2.1*h)
        channel+=fftconvolve(channel,ir)[:N_SAMPLES]*.017
        channel*=ease(t/.4)*ease((DUR-t)/1.35)
    peak=np.abs(mix).max()
    assert np.isfinite(peak) and peak>.001 and mix.shape==(2,N_SAMPLES)
    wavfile.write('build/audio.wav',SR,(mix.T*(28400/peak)).astype('int16'))
ctx=gl.create_standalone_context(backend='egl')
ctx.enable(gl.PROGRAM_POINT_SIZE)
src=open('scene.frag').read()
def program(i,k):
    head=f'#version 330\n#define SCENE {i}\n#define PASS {k}\n'
    pr=ctx.program(vertex_shader=head+'#define VS\n'+src,fragment_shader=head+src)
    for name,v in dict(randTex=0,first=1,second=2,letters=3).items():
        if name in pr: pr[name].value=v
    return ctx.vertex_array(pr,[])
def draw(vao,n=3,count=1,mode=gl.TRIANGLES,**values):
    for k,v in values.items():
        if k in vao.program: vao.program[k].value=v
    vao.render(mode,n,instances=count)
def target(w=W,h=H,dtype='f2'):
    tex=ctx.texture((w,h),4,dtype=dtype)
    return tex,ctx.framebuffer(tex)
noise,nf=target(512,512,'f1')
nf.use()
draw(program(0,0))
labels=Image.new('L',(640,336))
pen=ImageDraw.Draw(labels)
path='/usr/share/fonts/opentype/urw-base35/'
large=ImageFont.truetype(path+'P052-Roman.otf',51)
small=ImageFont.truetype(path+'NimbusSans-Bold.otf',14)
for j,(_,title,*_) in enumerate(SHOTS):
    pen.text((3,90+112*j),title,255,large,anchor='ls')
    x=6
    for ch in f'ABYSSAL BLOOM    /    0{j+1}':
        pen.text((x,29+112*j),ch,255,small,anchor='ls')
        x+=small.getlength(ch)+4
atlas=ctx.texture(labels.size,1,labels.tobytes())
layers=[target(),target()]
fb=ctx.simple_framebuffer((W,H),samples=4,dtype='f2')
screen=ctx.simple_framebuffer((W,H))
post=program(0,7)
passes={i:{k:program(i,k) for k in range(1,7) if not (i==1 and k in (3,4) or i==2 and k in (2,6))} for i in range(1,4)}
def scene(i,t,layer):
    tex,dst=layers[layer]
    fb.use()
    fb.clear()
    noise.use(0)
    ctx.enable(gl.DEPTH_TEST)
    def run(k,n=3,m=1,mode=gl.TRIANGLES):
        draw(passes[i][k],n,m,mode,T=t)
    run(1)
    if i!=2:
        run(2,22 if i==1 else 72,48*640 if i==1 else 48*26,gl.TRIANGLE_STRIP)
        run(6,24,112,gl.TRIANGLE_STRIP)
    ctx.disable(gl.DEPTH_TEST)
    ctx.enable(gl.BLEND)
    ctx.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA
    if i!=1:
        m=26 if i==2 else 14
        run(3,146,44*m,gl.TRIANGLE_STRIP)
        run(4,6,m)
    run(5,1,4400,gl.POINTS)
    ctx.disable(gl.BLEND)
    ctx.copy_framebuffer(dst,fb)
    tex.repeat_x=tex.repeat_y=False
    tex.build_mipmaps(0,6)
def frame(t):
    j=int(t//4)
    a,b=int(max(0,t-.4)//4),min(2,int((t+.4)//4))
    scene(a+1,t-4*a,0)
    if a!=b: scene(b+1,t-4*b,1)
    screen.use()
    atlas.use(3)
    for i in range(2): layers[i][0].use(i+1)
    draw(post,T=t,blend=float(ease((t-4*b+.4)/.8)) if a!=b else 0.,chapter=j)
    return screen.read(components=3)
score()
for i in range(N_FRAMES):
    if i%180==0: print(i,file=sys.stderr)
    sys.stdout.buffer.write(frame(i/FPS))
