"""Abyssal Bloom • deterministic EGL renderer."""
from pathlib import Path
import sys, time, subprocess
from math import sin, cos
import moderngl as gl
import numpy as np
from garden import garden
from bloom import swarm
from typography import letters

W,H=1280,720
start=time.perf_counter()
ctx=gl.create_standalone_context(backend='egl',require=430)
shaders=Path('shaders')
def program(v,f,defines=''):
    head='#version 430\n'+defines+'\n'+(shaders/'common.glsl').read_text()
    return ctx.program(vertex_shader=head+(shaders/(v+'.vert')).read_text(),
                       fragment_shader=head+(shaders/(f+'.frag')).read_text())
def setvars(prog,**kwargs):
    for k,v in kwargs.items():
        if k in prog:prog[k].value=v
def screen(f):
    p=program('full',f)
    return ctx.vertex_array(p,[])
def target(size=(W,H),depth=False,fmt='f2',components=4):
    tex=ctx.texture(size,components,dtype=fmt)
    tex.repeat_x=tex.repeat_y=False
    db=ctx.depth_texture(size) if depth else None
    if db:
        db.compare_func=''
        db.repeat_x=db.repeat_y=False
    return ctx.framebuffer([tex],db)
noise=target((512,512),fmt='f1')
noise.use()
screen('noise').render(vertices=3)
noise.color_attachments[0].repeat_x=noise.color_attachments[0].repeat_y=True
noise.color_attachments[0].use(0)
stage=target((W*2,H*2),depth=True)
result=target(fmt='f1',components=3)
shots=[target(),target()]
sea=screen('sea')
box=[]
for i in range(3):
    for side in [-1,1]:
        for j,k in [(0,0),(1,0),(1,1),(1,1),(0,1),(0,0)]:
            box.append(np.roll([side,(2*j-1)*side,2*k-1],i))
cube=ctx.buffer(np.array(box,'f4'))
reef=program('volume','reef')
plant=program('garden','garden')
def volume(prog,data):
    return ctx.vertex_array(prog,[(cube,'3f','cube'),(ctx.buffer(data),'4f 4f 4f /i','origin','shape','tint')])
def flora(data):
    return ctx.vertex_array(plant,[(ctx.buffer(data),'4f 4f 4f 4f /i','base','tip','pigment','info')])
gardens={}
def landscape(act):
    if act not in gardens:
        rocks,branches,blades=garden(act)
        gardens[act]=volume(reef,rocks),flora(branches),flora(blades)
        for vao,data in zip(gardens[act],(rocks,branches,blades)):vao.instances=len(data)
    return gardens[act]
def unit(a):
    return a/np.linalg.norm(a)
def camera(act,t):
    f=t*.25
    if act==0:
        pos=np.array([.31*sin(t*1.03-.61),3.77-1.64*f+.064*sin(2*t),-6.4+3.93*f])
        aim=[-.054*sin(t*1.1),-.046+.124*f,1.]
        lens=1.84
    elif act==1:
        pos=np.array([.57*sin(t*1.03-1.74),.13*sin(t*1.43)+f*.42,-5.8+f*2.43])
        aim=[-.055*sin(t*1.04-1.41),.106+.034*cos(t*1.3),1.]
        lens=1.95
    else:
        a=-.39+.75*f
        pos=np.array([sin(a)*(12.5+f*6.5),2.99+3.9*f,-cos(a)*(12.5+f*6.5)])
        aim=np.array([0,5.04+1.28*f,0])-pos
        lens=1.82
    fw=unit(np.array(aim))
    rt=unit(np.cross([0,1,0],fw))
    up=np.cross(fw,rt)
    roll=.022*sin(t*1.17+.4)
    return dict(eye=tuple(pos),forwardV=tuple(fw),rightV=tuple(rt*cos(roll)+up*sin(roll)),
                upV=tuple(up*cos(roll)-rt*sin(roll)),lens=lens,act=act,t=t,res=stage.size,noiseTex=0)

bell=program('volume','bell','#define MEDUSA')
thread=program('tendril','tendril')
groups={}
def medusae(act,values):
    if act not in groups:
        data=swarm(act)
        n=30
        shells=volume(bell,data)
        shells.instances=len(data)
        arms=ctx.vertex_array(thread,[])
        # A divisor of n advances to the next medusa after n strips
        buf=ctx.buffer(data)
        for loc in range(3): arms.bind(loc,'f',buf,'4f',offset=loc*16,stride=48,divisor=n)
        arms.instances=n*len(data)
        groups[act]=shells,arms,n,buf
    shells,arms,n,buf=groups[act]
    ctx.enable(gl.BLEND)
    ctx.blend_func=gl.ONE,gl.ONE_MINUS_SRC_ALPHA
    stage.depth_mask=False
    setvars(thread,**values,strands=n)
    arms.render(gl.TRIANGLE_STRIP,vertices=210)
    ctx.enable(gl.CULL_FACE)
    stage.depth_mask=act==2
    setvars(bell,**values)
    shells.render()
    stage.depth_mask=True
    ctx.disable(gl.BLEND|gl.CULL_FACE)

shoal=ctx.vertex_array(program("shoal","shoal"),[])
motes=ctx.vertex_array(program('mote','mote'),[])
scatter=screen('scatter')
blur=screen('blur')
lit=target()
pyramid=[(target((W>>i,H>>i)),target((W>>i,H>>i))) for i in range(1,6)]
def sample(act,t):
    values=camera(act,t)
    stage.use()
    stage.clear(depth=1.)
    ctx.enable_only(gl.DEPTH_TEST)
    setvars(sea.program,**values)
    sea.render(vertices=3)
    if act!=1:
        rocks,branches,blades=landscape(act)
        ctx.enable(gl.CULL_FACE)
        ctx.cull_face='back'
        setvars(reef,**values)
        rocks.render()
        ctx.disable(gl.CULL_FACE)
        setvars(plant,**values,steps=3)
        branches.render(gl.TRIANGLE_STRIP,vertices=8)
        setvars(plant,steps=20)
        blades.render(gl.TRIANGLE_STRIP,vertices=42)
    if act==0:
        setvars(shoal.program,**values)
        shoal.render(gl.TRIANGLE_STRIP,vertices=4,instances=49)
    if act>0: medusae(act,values)
    ctx.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
    ctx.blend_func=gl.ONE,gl.ONE
    stage.depth_mask=False
    setvars(motes.program,**values)
    motes.render(gl.POINTS,vertices=8400 if act==1 else 5850)
    stage.depth_mask=True
    ctx.enable_only(0)
    lit.use()
    stage.color_attachments[0].use(1)
    stage.depth_attachment.use(2)
    values['res']=lit.size
    setvars(scatter.program,source=1,depthMap=2,**values)
    ctx.enable(gl.BLEND)
    ctx.blend_func=gl.ONE,gl.ONE
    scatter.render(vertices=3)
    ctx.enable_only(0)

def draw(act,t,slot):
    # Three shutter samples accumulated in scene-linear HDR before bloom.
    lit.use()
    lit.clear()
    for dt in (-.14,0,.14):
        sample(act,t+dt/24.)
    src=lit
    for tmp,dst in pyramid:
        for fb,offset in [(tmp,(1/tmp.width,0)),(dst,(0,1/tmp.height))]:
            fb.use()
            src.color_attachments[0].use(1)
            setvars(blur.program,source=1,delta=offset)
            blur.render(vertices=3)
            src=fb
    shots[slot].use()
    lit.color_attachments[0].use(1)
    for j,(_,fb) in enumerate(pyramid):fb.color_attachments[0].use(2+j)
    setvars(final.program,source=1,glow1=2,glow2=3,glow3=4,glow4=5,glow5=6,act=act)
    final.render(vertices=3)
final=screen('final')

finish=screen('finish')
ink=program('ink','ink')
titles=[]
ctx.enable_only(gl.BLEND)
ctx.blend_func=gl.ONE,gl.ONE
for act in range(3):
    mask=target((2240,440),components=1)
    mask.use()
    mask.clear()
    glyphs=ctx.simple_vertex_array(ink,ctx.buffer(letters(act)),'xy')
    glyphs.render()
    titles.append(mask)
ctx.enable_only(0)

def frame(index):
    act=index//96
    seconds=index/24
    clock=seconds-act*4
    cut=round(seconds/4)*4
    delta=seconds-cut
    x=0.
    if cut in (4,8) and abs(delta)<.34:
        draw(cut//4-1,delta+4,0)
        draw(cut//4,delta,1)
        x=delta/.68+.5
        x=x*x*(3.-2.*x)
    else:
        draw(act,clock,0)
    result.use()
    for k,fb in enumerate([shots[0],shots[int(x>0)],titles[act]]):
        fb.color_attachments[0].use(1+k)
    setvars(finish.program,frameA=1,frameB=2,lettering=3,t=clock,seconds=seconds,blend=x)
    finish.render(vertices=3)
    return result.read(alignment=1)

def preview(indices):
    from PIL import Image
    for i in indices:
        Image.frombytes('RGB',(W,H),frame(i)).save(f'out/{i}.png')
        print(i,time.perf_counter()-start)


def render():
    from tempfile import TemporaryDirectory
    from sound import score
    with TemporaryDirectory() as tmp:
        wav=Path(tmp)/'soundtrack.wav'
        score(wav)
        print(f'Synthesized stereo soundtrack at {time.perf_counter()-start:.2f}s',flush=True)
        command=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24',
                 '-s','1280x720','-framerate','24','-i','pipe:0','-i',str(wav),
                 '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
                 '-c:v','libx264','-threads','8','-preset','fast','-crf','15',
                 '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                 '-c:a','aac','-b:a','224k','-ar','44100','-ac','2','-movflags','+faststart',
                 '-metadata','title=Abyssal Bloom','out/final.mp4']
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
            for i in range(288):
                encoder.stdin.write(frame(i))
                if i%96==95:print(f'{i+1}/288 frames at {time.perf_counter()-start:.2f}s',flush=True)
            encoder.stdin.close()
            if encoder.wait():raise RuntimeError('ffmpeg failed')
    print(f'Finished out/final.mp4 in {time.perf_counter()-start:.2f}s')

if __name__=='__main__':
    if sys.argv[1:]:preview(map(int,sys.argv[1:]))
    else:render()
