import sys,struct,moderngl as gl,numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from functools import lru_cache

W,H,FPS,DUR,SR=1280,720,24,12,44100
N_FRAMES=int(round(DUR*FPS))
N_SAMPLES=int(round(DUR*SR))
SHOTS=[
 ('Redstone Canyon',(1,.73,.42),(38,45,54,57,64),[(1,69),(2.41,66)]),
 ('Glacier Spire',(.69,.89,1),(31,43,50,59,66),[(.05,81),(.56,86),(1.24,78),(2.12,74),(2.8,81)]),
 ('Obsidian Shoals',(.31,1,.94),(35,42,50,57,61),[(.16,73),(.91,66),(1.85,69),(2.27,78)])]
L=DUR/len(SHOTS)
def ease(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def score():
    mix=np.zeros((2,N_SAMPLES))
    rng=np.random.default_rng(18)
    def put(x,start,pan):
        k=round(start*SR)
        a,b=max(0,-k),min(len(x),N_SAMPLES-k)
        if b>a:
            mix[:,k+a:k+b]+=np.sqrt([[1-pan],[pan]])*x[a:b]
    def phase(m,t):
        return 2*np.pi*440*2**((m-69)/12)*t
    t=np.arange(round((L+2)*SR))/SR
    for j,(_,_,chord,cues) in enumerate(SHOTS):
        start=L*j
        env=ease(t/1.65)*ease((L+2-t)/1.9)
        for i,m in enumerate(chord):
            for side in [-1,1]:
                p=phase(m,t)*(1+side*(.001 if i else .00035))+rng.uniform(0,6)
                p+=.053*np.sin(t*4+i)
                b=[.62,.16,.28][j]*env
                sound=np.sin(p)+b*(np.sin(2*p)+.51*np.sin(3*p)+.34*np.sin(4*p)+.22*np.sin(5*p))
                put(sound*env*(.55+.45*ease((t-.22*i)/1.9))*[.45,.28,.23,.15,.1][i],start-1,.5+side*.32)
        for k,(s,m) in enumerate(cues):
            p=phase(m,t)
            if j:
                bell=sum(np.sin(p*r)*np.exp(-t*d)*g for r,d,g in [(1,1,1),(2.004,1.7,.42),(3.01,2.7,.22),(5.14,6,.095)])
                x=.19*ease(t/.024)*bell
            else:
                x=.14*ease(t/.65)*np.exp(-.92*t)*np.sin(p+.56*np.sin(p*2))
            for n in range(5):
                put(x*.41**n,start+s+.347*n,.5+(-1)**(k+n)*.26)
        for side in [0,1]:
            def wind(lo,hi):
                x=sosfilt(butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),rng.standard_normal(len(t)))
                return x/x.std()
            swell=.52+.31*np.cos(t*(1.16+j*.4)-3.7+side*.45)+.15*np.cos(t*3)
            hiss=wind(460,3100)*[.006,.026,.032][j]+wind(120,600)*[.014,.056,.041][j]
            put((hiss*swell**2+wind(35,108)*[.033,.037,.105][j]*swell)*env,start-1,side)
    for side in [0,1]:
        for delay in [.073,.119,.173,.219,.293]:
            d=round((delay+side*.009)*SR)
            mix[side,d:]+=.19*mix[1-side,:-d]
    t=np.arange(N_SAMPLES)/SR
    mix*=ease(t/.54)*ease((DUR-t)/.83)
    peak=np.abs(mix).max()
    assert np.isfinite(peak) and peak>.01 and mix.shape==(2,N_SAMPLES)
    wavfile.write('build/audio.wav',SR,(mix.T*(.88*32767/peak)).astype('int16'))

ctx=gl.create_standalone_context(backend='egl')
src=open('scene.frag').read()
vs='#version 330\nin vec2 p;void main(){gl_Position=vec4(p,0,1);}'
quad=ctx.buffer(np.array([-1,-1,1,-1,-1,1,1,1],'f4'))
def fsq(scene):
    p=ctx.program(vertex_shader=vs,fragment_shader=f'#version 330\n#define SCENE {scene}\n'+src)
    v=ctx.simple_vertex_array(p,quad,'p')
    def draw(dest,**kw):
        dest.use()
        for k,x in kw.items(): p[k].value=x
        v.render(gl.TRIANGLE_STRIP)
    return draw
def target(size,n=4,dtype='f2'):
    tex=ctx.texture(size,n,dtype=dtype)
    tex.repeat_x=tex.repeat_y=False
    return ctx.framebuffer([tex]),tex

# TrueType quadratic contours, accumulated as signed triangle fans on the GPU
@lru_cache(None)
def font(path):
    data=open('/usr/share/fonts/truetype/'+path+'.ttf','rb').read()
    def read(i,f='H'): return struct.unpack_from('>'+f,data,i)
    tabs={k.decode():o for k,_,o,_ in (read(12+16*i,'4sIII') for i in range(read(4)[0]))}
    long=read(tabs['head']+50)[0]
    def glyph(c):
        n=ord(c)-29
        pos=tabs['glyf']+(read(tabs['loca']+4*n,'I')[0] if long else 2*read(tabs['loca']+2*n)[0])
        ends=read(pos+10,'H'*read(pos,'h')[0])
        pos+=10+len(ends)*2
        pos+=2+read(pos)[0]
        flags=[]
        while len(flags)<=ends[-1]:
            f=data[pos]; pos+=1
            flags+=[f]*(1+(data[pos] if f&8 else 0))
            pos+=bool(f&8)
        xy=[]
        for b in (2,4):
            ds=[]
            for f in flags:
                same=f&(b*8)
                ds.append(data[pos]*(1 if same else -1) if f&b else 0 if same else read(pos,'h')[0])
                pos+=1 if f&b else 0 if same else 2
            xy.append(np.cumsum(ds))
        pts=np.array(xy).T
        a=0
        for end in ends:
            path=[]
            for i in range(a,end+1):
                q=pts[i]
                if flags[i]&1: path.append(q)
                else:
                    def edge(k): return pts[k] if flags[k]&1 else (q+pts[k])*.5
                    u,v=edge(i-1 if i>a else end),edge(i+1 if i<end else a)
                    path.extend((1-t)**2*u+2*t*(1-t)*q+t*t*v for t in np.arange(9)/9)
            yield path
            a=end+1
    return glyph,lambda c:read(tabs['hmtx']+4*(ord(c)-29))[0]
letters=ctx.program(vertex_shader=vs,fragment_shader='#version 330\nout float x;void main(){x=gl_FrontFacing?1.:-1.;}')
def label(j,name):
    tris=[]
    def line(s,x,y,size,gap,face='dejavu/DejaVuSans-Bold'):
        glyph,width=font(face)
        for c in s:
            if c!=' ':
                for path in glyph(c):
                    p=np.array(path)*size/2048+[x,y]
                    tris.extend([p[0],a,b] for a,b in zip(p[1:-1],p[2:]))
            x+=width(c)*size/2048+gap
    line(f'0{j+1}',4,89,16,2)
    line('THREE HORIZONS',107,89,15,4)
    line(name,2,20,62,1,'liberation/LiberationSerif-Regular')
    f,t=target((2400,480),1)
    f.use(); f.clear()
    ctx.enable(gl.BLEND); ctx.blend_func=gl.ONE,gl.ONE
    v=ctx.buffer((np.array(tris)/[300,60]-1).astype('f4'))
    ctx.simple_vertex_array(letters,v,'p').render()
    ctx.disable(gl.BLEND)
    t.build_mipmaps()
    return t
noise,nt=target((1024,1024),2,'f1')
fsq(-1)(noise)
nt.repeat_x=nt.repeat_y=True
nt.filter=(gl.LINEAR,gl.LINEAR)
nt.use(0)
maps=[target((4096,4096)) for _ in range(2)]
field=fsq(0)
shots=[(fsq(j+1),label(j,s),color) for j,(s,color,*_) in enumerate(SHOTS)]
post=fsq(4)
main,hdr=target((W*2,H*2))
out=ctx.simple_framebuffer((W,H))
last=[-1,-1]
def frame(i):
    t=i/FPS
    j=max(0,int((t-.4)/L))
    for k in range(j,min(3,int((t+.4)/L)+1)):
        if k!=last[k%2]:
            field(maps[k%2][0],id=k)
            last[k%2]=k
        maps[k%2][1].use(1)
        draw,txt,color=shots[k]
        if k>j:
            ctx.enable(gl.BLEND)
            ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
        draw(main,land=1,time=t-L*k,alpha=ease((t-L*k+.4)/.8) if k>j else 1.)
        ctx.disable(gl.BLEND)
    hdr.build_mipmaps(0,7)
    hdr.use(2); txt.use(3)
    post(out,screen=2,caption=3,accent=color,time=t)
    return out.read(components=3)
score()
for i in range(N_FRAMES):
    if i%180==0: print(i,'/',N_FRAMES,file=sys.stderr)
    sys.stdout.buffer.write(frame(i))
