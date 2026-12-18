"""Three Horizons. All landscape buffers and the final compositing pass use EGL."""
from pathlib import Path
import sys, subprocess, time, tempfile
from concurrent.futures import ThreadPoolExecutor

start = time.monotonic()
import moderngl as gl
from lettering import typeset

W, H, FPS = 1280, 720, 24
SCENES = ['canyon','alpine','shoals']
TITLES = ['Redstone Canyon','Glacier Spire','Obsidian Shoals']
out = Path('out')
out.mkdir(exist_ok=True)

VERT = """#version 330
out vec2 uv;
void main() {
    uv = vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position = vec4(uv*2.-1.,0.,1.);
}
"""
def source(name):
    return Path('glsl',name+'.glsl').read_text()+'\n'

class Film:
    def __init__(self, samples):
        c=self.c=gl.create_standalone_context(backend='egl')
        def program(names,**units):
            fs='#version 330\n#define SAMPLES %d\n'%samples + ''.join(source(n) for n in names)
            p=c.program(vertex_shader=VERT,fragment_shader=fs)
            for k,v in units.items():
                if k in p: p[k]=v
            return p,c.vertex_array(p,[])
        self.program=program
        self.scenes={}
        self.noise=c.texture((1024,1024),2,dtype='f1')
        rng=c.framebuffer([self.noise])
        rng.use()
        program(['noise'])[1].render(vertices=3)
        self.noise.use(0)
        self.atlas=typeset(c,TITLES)
        self.atlas.use(1)
        self.post=program(['post'],a=2,b=3,letters=1)
        self.color=[c.texture((W,H),4,dtype='f2') for _ in range(2)]
        self.fb=[c.framebuffer([im]) for im in self.color]
        for i,im in enumerate(self.color):
            im.repeat_x=im.repeat_y=False
            im.use(2+i)
        self.result=c.simple_framebuffer((W,H),components=4)
    def load(self,i):
        if i not in self.scenes:
            if i==1:
                self.height=self.c.texture((4096,4096),1,dtype='f4')
                self.height.repeat_x=self.height.repeat_y=False
                hf=self.c.framebuffer([self.height])
                hf.use()
                self.program(['common','height'],noiseTex=0)[1].render(vertices=3)
                self.height.use(4)
            self.scenes[i]=self.program(['common',SCENES[i],'sample'],noiseTex=0,terrain=4)
        return self.scenes[i]
    def frame(self,n):
        t=n/FPS
        # A dissolve straddles each chapter boundary.
        i=min(int((t+.4)/4),2)
        j=min(int(max(0,t-.4)/4),2)
        blend=(t-4*i+.4)/.8 if i!=j else 0.
        for k,idx in enumerate([j,i] if i!=j else [j]):
            p,vao=self.load(idx)
            self.fb[k].use()
            p['frameTime']=t-4*idx
            vao.render(vertices=3)
            self.color[k].build_mipmaps(0,6)
            self.color[k].use(2+k)
        p,vao=self.post
        self.result.use()
        p['time']=t
        p['blend']=blend
        vao.render(vertices=3)
        return self.result.read(components=3,alignment=1)

def main():
    if len(sys.argv)>1:
        from PIL import Image
        film=Film(int(sys.argv[1]))
        for n in map(int,sys.argv[2:]):
            data=film.frame(n)
            Image.frombytes('RGB',(W,H),data).save(out/f'{n:03}.png')
            print(n,round(time.monotonic()-start,2),flush=True)
        return
    from score import synth
    with tempfile.TemporaryDirectory() as scratch, ThreadPoolExecutor(1) as pool:
        track=Path(scratch)/'score.wav'
        audio=pool.submit(synth,track)
        film=Film(8)
        first=film.frame(0)
        audio.result()
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo',
             '-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','24',
             '-i','pipe:0','-i',str(track),'-vf','scale=out_color_matrix=bt709,format=yuv420p',
             '-c:v','libx264','-threads','12','-preset','fast','-crf','15',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:a','aac','-b:a','224k','-movflags','+faststart',str(out/'final.mp4')]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(288):
                proc.stdin.write(first if n==0 else film.frame(n))
                if n%48==0: print(f'Frame {n:3}   {time.monotonic()-start:.2f}s',flush=True)
            proc.stdin.close()
            if proc.wait(): raise RuntimeError('FFmpeg encode failed')
    print(f'Finished in {time.monotonic()-start:.2f}s',flush=True)
if __name__=='__main__': main()
