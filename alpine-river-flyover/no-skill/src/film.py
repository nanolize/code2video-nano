"""Procedural landscape negative. All coordinates in metres, y up."""
from pathlib import Path
import os, math, time, argparse, subprocess
import numpy as np
from PIL import Image
import moderngl as gl
from ctypes import CDLL, c_uint,c_int
copy=CDLL("libGL.so.1").glCopyImageSubData
copy.argtypes=[c_uint,c_uint,c_int,c_int,c_int,c_int]*2+[c_int]*3
copy.restype=None
src=Path(__file__).resolve().parent
start=time.monotonic()
def elapsed():return round(time.monotonic()-start,2)
def norm(a): return a/np.linalg.norm(a)
def smooth(x):x=min(1.,max(0.,x));return x*x*(3-2*x)
def mix(a,b,u):return np.asarray(a)*(1-u)+np.asarray(b)*u
def vec(x,z):return (math.sin(x)*math.cos(z),math.sin(z), math.cos(x)*math.cos(z))
def camera(i,u):
    pi=math.pi
    if i==0:
        pos=(-180.+245*u,6.+125*u*u,-4750.+825*u)
        yaw=.248-.2*u; tilt=.065-.068*u; roll=-.018*math.sin(pi*u)
        fov=69-5*u
    if i==1:
        pos=(81.+293*u+56*math.sin(pi*u),91+33*math.cos(pi*u),-4520+738*u)
        yaw=.56-.79*u; tilt=-.223+.251*u; roll=-.056*math.sin(1.35*pi*u)
        fov=81
    if i==2:
        pos=(-2130+2480*u,1640.-340*u,-4360+1180*u)
        yaw=.603-.78*u; tilt=-.72+.42*u; roll=-.083*math.sin(pi*u)
        fov=77
    if i==3:
        pos=(-1870.+2330*u,2200.-12*u,-2650+2130*u)
        yaw=.86-.62*u; tilt=-.358+.296*u; roll=.064*math.sin(pi*u)
        fov=79
    if i==4:
        pos=(880.-2120*u,718.-246*u,-4470.+1370*u)
        yaw=-.368+.649*u; tilt=-.137+.165*u; roll=.023*math.sin(pi*u)
        fov=67-6*u
    if i==5:
        pos=(380.-240*u,91-74*u,-4530+735*u)
        yaw=-.211+.32*u; tilt=-.027+.292*smooth(u)
        roll=0.; fov=83.+5*u
    f=norm(np.array(vec(yaw,tilt))); r=norm(np.cross([0,1,0],f)); r=r*math.cos(roll)+np.cross(f,r)*math.sin(roll)
    return dict(eye=pos,forward=tuple(f),right=tuple(r),focal=1/math.tan(math.radians(.5*fov)))
sunpos=[(.132,.072),(-1.63,.385),(1.87,.61),(2.27,.29),(.019,.082),(-1.93,.46)]
vs="""#version 450
void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(p*2.-1.,0.,1.);
}"""
class Studio:
    def __init__(self,size,n,quality):
        c=self.c=gl.create_standalone_context(require=450,backend='egl')
        self.size=size
        self.n=n
        self.state=dict(grid=24576./n,res=size,scene=-1,quality=quality)
        self.t={}
        self.vaos={}
        self.fbos={}
        rng=np.random.default_rng(36295)
        for name,shape in [('randtex',(1024,1024)),('noisevol',(128,128,128))]:
            buf=rng.integers(0,256,size=shape,dtype='uint8')
            self.t[name]=(c.texture if len(shape)==2 else c.texture3d)(shape,1,buf)
        self.landscapes={}
        self.mapspec=[('ground',1,'f4',n),('surface',1,'f4',n),('canopy',2,'f1',n),('bounds',1,'f4',n),('lightmap',2,'f2',n//2)]
        for name,ch,dtype,width in self.mapspec:
            self.target(name,(width,width),ch,dtype)
        self.fbos['surface']=c.framebuffer([self.t['surface'],self.t['canopy']])
        self.target('stage',(n,n),1,'f4')
        self.target('bedrock',(n,n),1,'f4')
        self.t['bounds'].build_mipmaps()
        self.t['bounds'].filter=(gl.NEAREST_MIPMAP_NEAREST,gl.NEAREST)
        for name in ['radiance','second']:
            self.target(name,size,4,'f2')
        self.target('printout',size,4,'f1')
        from spruce import atlas
        forest=atlas()
        self.t['bark']=c.texture(forest.size,2,forest.tobytes())
        self.t['bark'].build_mipmaps()
        self.t['needles']=c.texture(size,4,dtype='f2')
        self.fbos['leaves']=c.framebuffer([self.t['needles']],c.depth_renderbuffer(size))
        self.fbos['leaves'].clear()
        base='#version 450\n'+(src/'common.glsl').read_text()+'\n'
        pr=c.program(vertex_shader=base+(src/'pines.vert').read_text(),fragment_shader=base+(src/'pines.frag').read_text())
        self.vaos['spruce']=(pr,c.vertex_array(pr,[]))
    def target(self,name,size,ch,dtype):
        print("allocate",name,size,elapsed())
        tex=self.c.texture(size,ch,dtype=dtype)
        tex.repeat_x=tex.repeat_y=False
        self.t[name]=tex
        self.fbos[name]=self.c.framebuffer([tex])
    def draw(self,name,target=None,**kw):
        key_program=(name,self.state['scene']) if name in ('rock','talus','forest','light','mip') else name
        if key_program not in self.vaos:
            code='#version 450\n'+(src/'common.glsl').read_text()+'\n'+(src/(name+'.glsl')).read_text()
            if key_program!=name:
                code=code.replace('uniform int scene;',f"const int scene={self.state['scene']};")
            pr=self.c.program(vertex_shader=vs,fragment_shader=code)
            self.vaos[key_program]=(pr,self.c.vertex_array(pr,[]))
        pr,vao=self.vaos[key_program]
        for key,v in (self.state|kw).items():
            if key in pr:pr[key].value=v
        for unit,(key,tex) in enumerate(self.t.items()):
            if key in pr:tex.use(unit);pr[key].value=unit
        if name=='spruce':
            self.fbos['leaves'].use()
            self.c.viewport=(0,0,*self.size)
            self.fbos['leaves'].clear()
            self.c.enable_only(gl.DEPTH_TEST)
            vao.render(mode=gl.TRIANGLE_STRIP,vertices=4,instances=780**2)
            self.c.disable(gl.DEPTH_TEST)
            if self.samples>1:self.c.enable(gl.BLEND)
        elif name=='mip':
            self.fbos['stage'].use()
            j=kw['level']
            n=self.n>>j
            self.c.viewport=(0,0,n,n)
            vao.render(vertices=3)
            copy(self.t['stage'].glo,3553,0,0,0,0,self.t['bounds'].glo,3553,j,0,0,0,n,n,1)
        else:
            self.fbos[target].use()
            self.c.viewport=(0,0,*self.fbos[target].size)
            vao.render(vertices=3)
    def world(self,i):
        if i==self.state['scene']:return
        self.state.update(scene=i,sun=vec(*sunpos[i]))
        if i in self.landscapes:
            textures,targets=self.landscapes[i]
            self.t.update(textures)
            self.fbos.update(targets)
            return
        # Retain the terrain of each flight so that no previous height field is overwritten.
        if self.landscapes:
            for name,ch,dtype,width in self.mapspec:
                self.target(name,(width,width),ch,dtype)
            self.fbos['surface']=self.c.framebuffer([self.t['surface'],self.t['canopy']])
            self.t['bounds'].build_mipmaps()
            self.t['bounds'].filter=(gl.NEAREST_MIPMAP_NEAREST,gl.NEAREST)
        self.c.disable(gl.BLEND|gl.DEPTH_TEST)
        self.draw('rock','bedrock')
        self.c.memory_barrier()
        self.draw('talus','ground')
        self.c.finish();print('rock',elapsed())
        self.draw('forest','surface')
        self.c.finish();print('forest',elapsed())
        self.t['surface'].build_mipmaps()
        self.t['canopy'].build_mipmaps()
        self.c.finish();print('texture pyramid',elapsed())
        for j in range(round(math.log2(self.n))+1):
            self.draw('mip',level=j)
        self.c.finish();print('bounds',elapsed())
        self.draw('light','lightmap',grid=49152./self.n)
        self.t['lightmap'].build_mipmaps()
        self.c.finish();print('shadow',elapsed(),self.c.error)
        self.c.finish()
        print('world',i,'ready',elapsed())
        self.flight_clearance(i)
        self.landscapes[i]=({key:self.t[key] for key,*_ in self.mapspec},
                            {key:self.fbos[key] for key,*_ in self.mapspec})
    def flight_clearance(self,i):
        # Sample the trajectory including both overlap handles, and reject broken terrain.
        eye=np.array([camera(i,u)['eye'] for u in np.linspace(-.086,1.086,512)])
        cells=np.floor((eye[:,[0,2]]/24576+.5)*self.n).astype(int)
        corner=np.min(cells,axis=0)-1
        dims=np.max(cells,axis=0)-corner+2
        rect=tuple(map(int,(*corner,*dims)))
        raw=self.fbos['surface'].read(viewport=rect,components=1,dtype='f4')
        h=np.frombuffer(raw,np.float32).reshape(dims[1],dims[0])
        x,z=(cells-corner).T
        clearance=eye[:,1]-np.maximum(0.,h[z,x])
        print('minimum clearance (m)',round(clearance.min(),2), 'height samples (m)',h[z,x][::40].astype(int))
        if self.n>=8192:
            reference=[-304,-49,851,1495,17,-187]
            if abs(h[z[0],x[0]]-reference[i])>57:
                raise RuntimeError(f'Landscape {i} does not match the checked flight plan')
        if np.any(~np.isfinite(clearance)) or clearance.min()<=0:
            raise RuntimeError(f'Camera inside terrain in shot {i}')
    def maps(self,i):
        self.world(i)
        n=self.n//2
        h=np.frombuffer(self.fbos['surface'].read(components=1,dtype='f4'),np.float32).reshape(2*n,2*n)
        print('cam',[(int(h[round(z/24576*2*n+n),round(x/24576*2*n+n)]),int(y)) for x,y,z in [camera(i,u)['eye'] for u in np.linspace(0,1,11)]])
        sub=h[n-5000*self.n//24576:n+8000*self.n//24576,n-6500*self.n//24576:n+6500*self.n//24576]
        shade=np.frombuffer(self.fbos['lightmap'].read(components=2,dtype='f4'),np.float32).reshape(n,n,2)
        print(sub.min(),sub.max(),np.mean(shade,axis=(0,1)))
        col=np.stack([np.interp(sub,[-2,0,20,450,920,1500,2400],v) for v in [[10,50,56,70,165,235,255],[65,125,130,90,134,230,255],[100,163,72,70,105,230,255]]],axis=-1)
        slope=np.gradient(sub,axis=1)/(24576./self.n)
        col*=np.clip(1+slope*.55,.45,1.4)[...,None]
        im=Image.fromarray(np.clip(col[::-1],0,255).astype('uint8')).resize((780,780))
        from PIL import ImageDraw
        d=ImageDraw.Draw(im)
        for u in np.linspace(0,1,11):
            c=camera(i,u);x,y,z=c['eye'];a,b,e=c['forward']
            x=390+x*.06;z=480-z*.06
            d.line((x,z,x+a*70,z-e*70),fill='yellow',width=1)
            d.ellipse((x-3,z-3,x+3,z+3),fill='red')
        im.save(f'work/map{i}.jpg',quality=92)
    def render(self,i,t,target):
        self.world(i)
        # Stratified spatial and shutter samples. Repeat the same pattern every exposure.
        patterns={1:[(0,0)],2:[(0,1),(1,0)],4:[(1,0),(3,1),(0,2),(2,3)],
                  6:[(2,0),(5,4),(0,2),(3,3),(1,5),(4,1)],
                  8:[(1,0),(4,1),(7,2),(2,3),(5,4),(0,5),(3,6),(6,7)]}
        n=self.samples
        pattern=patterns[n]
        if n>1:
            self.fbos[target].clear()
            self.c.enable(gl.BLEND)
            self.c.blend_func=(gl.ONE,gl.ONE)
        for j,(x,y) in enumerate(pattern):
            sample=t+((j+.5)/n-.5)*.52/60
            u=(sample-10*i)/10
            if i==1:self.draw('spruce','leaves',**camera(i,u),offset=((x+.5)/n-.5,(y+.5)/n-.5))
            self.draw('view',target,**camera(i,u),clock=sample-10*i,phase=u,
                      offset=((x+.5)/n-.5,(y+.5)/n-.5),weight=1/n,
                      sun=vec(sunpos[i][0],sunpos[i][1]+(.026 if i==0 else -.087 if i==4 else 0.)*(u-.5)))
        if n>1:self.c.disable(gl.BLEND)
        self.t[target].build_mipmaps(max_level=8)
    def frame(self,t):
        i=int(t//10)
        self.render(i,t,'radiance')
        self.draw('grade','printout',seconds=t,dissolve=0.)
        return self.fbos['printout'].read(components=3)
    def play(self,args):
        # Initialise each distinct height field and verify every camera path.
        if args.width>=1920:
            # Verify a complete exposure on every set before beginning the long render.
            for i in range(max(0,args.resume-1),6):
                reference=self.frame(i*10+5)
                shot=Image.frombytes('RGB',self.size,reference)
                shot.resize((960,540),Image.Resampling.LANCZOS).save(f'work/proof_{i}.png')
                print('reference saved',i,elapsed())
        fps=args.fps
        name=Path('work',args.name+'.mp4')
        w,h=self.size
        command=['ffmpeg','-v','error','-y','-f','rawvideo','-vcodec','rawvideo','-s',f'{w}x{h}','-pix_fmt','rgb24','-r',str(fps),'-i','-',
           '-vf','scale=out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p',
           '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
           '-c:v','libx264','-crf',str(args.crf),'-preset',args.preset,'-threads',('2' if 'llvmpipe' in self.c.info['GL_RENDERER'] else '7'),'-x264-params','lookahead-threads=1','-filter_threads','1','-movflags','+faststart',str(name)]
        # Render both sides of each dissolve into persistent targets. Reusing
        # individual copied textures here could give an incomplete mip chain.
        cuts=[0,.84,.58,.91,1.04,1.44,0]
        half=[round(x*.5*fps) for x in cuts]
        clips=[name.with_name(f'{args.name}_{k}.mp4') for k in range(6)]
        child_env={k:v for k,v in os.environ.items() if k!='LD_PRELOAD'}
        previous=None
        for clip in range(args.resume,6):
            command[-1]=str(clips[clip])
            with subprocess.Popen(command,env=child_env,stdin=subprocess.PIPE,bufsize=w*h*6) as output:
                for j in range(clip*10*fps,(clip+1)*10*fps):
                    t=j/fps
                    i=clip
                    if i<5 and j>=(i+1)*10*fps-half[i+1]:
                        i+=1
                    delta=j-i*10*fps
                    dissolve=1.-smooth(.5+.5*delta/half[i]) if half[i] and delta<half[i] else 0.
                    for attempt in range(4):
                        if dissolve>0.:
                            self.render(i-1,t,'second')
                        self.render(i,t,'radiance')
                        self.draw('grade','printout',seconds=t,dissolve=dissolve)
                        raw=self.fbos['printout'].read(components=3)
                        # A failed GPU readback can give a single frame of stripes.
                        # Compare a box-filtered thumbnail before passing it to x264.
                        pixels=np.frombuffer(raw,np.uint8).reshape(h,w,3)
                        step=16 if w>=1920 else 4
                        a=pixels[:h//step*step:step//4,:w//step*step:step//4]
                        thumb=a.reshape(h//step,4,w//step,4,3).mean(axis=(1,3,4),dtype=np.float32)
                        change=np.mean(abs(thumb-previous)) if previous is not None else 0.
                        if fps<60 or (change<12. and (t<1.42 or t>58.05 or thumb.mean()>25.)):
                            break
                        self.c.finish()
                        print('retry exposure',j,t,attempt,'difference',change,'brightness',thumb.mean(),self.c.error)
                    else:
                        raise RuntimeError(f'Unstable frame at {t} s')
                    previous=thumb
                    output.stdin.write(raw)
                    if j%fps==0:print('second',j//fps,'elapsed',elapsed())
                    if dissolve>0. and fps==60:
                        print('dissolve',j,round(float(thumb.mean()),2),round(float(change),2))
                output.stdin.close()
                if output.wait()!=0:raise RuntimeError('H.264 encode failed')
            print('committed',command[-1],elapsed())
        order=Path('work',args.name+'.concat')
        order.write_text(''.join(f"file '{clip.name}'\n" for clip in clips))
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(order),
            '-map','0:v','-c','copy','-movflags','+faststart',str(name)],check=True,env=child_env)
        print('movie',name,'completed',elapsed())
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['maps','stills','movie'])
    ap.add_argument('--width',type=int,default=960)
    ap.add_argument('--grid',type=int,default=8192)
    ap.add_argument('--quality',type=int,default=1)
    ap.add_argument('--at',default='2 7 11 15 19 21 25 29 31 35 39 41 45 49 51 55 59')
    ap.add_argument('--name',default='draft')
    ap.add_argument('--fps',type=int,default=12)
    ap.add_argument('--preset',default='veryfast')
    ap.add_argument('--crf',default=16,type=int)
    ap.add_argument('--samples',type=int,default=1)
    ap.add_argument('--resume',type=int,default=0,choices=range(6))
    args=ap.parse_args()
    size=(args.width,args.width*9//16)
    s=Studio(size,args.grid,args.quality)
    s.samples=args.samples
    if args.mode=='maps':
        for i in range(6):s.maps(i)
    if args.mode=='stills':
        for t in map(float,args.at.split()):
            buf=s.frame(t)
            img=Image.frombytes('RGB',size,buf)
            img.save(f'work/{args.name}{t:05.2f}.png',compress_level=1)
            print('frame',t,elapsed())
    if args.mode=='movie':s.play(args)
