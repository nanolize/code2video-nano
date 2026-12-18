"""Render, synthesize and finish concurrently. Read only atomically completed frames."""
from pathlib import Path
import os, subprocess as sp, sys, time, tempfile
import numpy as np
from PIL import Image, ImageChops, ImageFilter

W,H=1280,720
y,x=np.ogrid[-1:1:720j,-1:1:1280j]
rad=(x*x+.77*y*y)
vignette=Image.fromarray(np.uint8(255-17*rad-10*rad**2)).convert('RGB')
bright=[int(np.clip((j-206)*5.2,0,255)) for j in range(256)]
def finish(im,f):
    # Optical spill on the paper lamps and specular reflections.
    small=im.reduce(4)
    core=small.getchannel('R').point(bright)
    core=ImageChops.multiply(core,small.getchannel('G'))
    warm=Image.blend(core.filter(ImageFilter.GaussianBlur(3.2)),
                     core.filter(ImageFilter.GaussianBlur(10.8)),.56)
    strength=.37+.19*np.clip((f-145)/51,0,1)
    glow=Image.merge('RGB',tuple(warm.point(lambda i:i*g*strength) for g in (1,.495,.129)))
    graded=ImageChops.screen(im,glow.resize(im.size,Image.Resampling.BILINEAR))
    graded=ImageChops.multiply(graded,vignette)
    if f>204:
        gain=.5+.5*np.cos(np.pi*(f-204)/12)
        graded=graded.point(lambda i:i*gain)
    return graded

def render(tmp,blender):
    score=tmp/'water.wav'
    target=tmp/'film.mp4'
    with (tmp/'cycles.log').open('w') as log:
        bp=sp.Popen([blender,'--background','--factory-startup','-t','18','--python-exit-code','1',
                     '--python','pavilion.py','--'],env=dict(os.environ,FRAMES=str(tmp)),
                    stdout=log,stderr=sp.STDOUT)
        enc=None
        try:
            sp.run([sys.executable,'score.py',str(score)],check=True)
            enc=sp.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                          '-s','1280x720','-framerate','24','-i','pipe:0','-i',str(score),
                          '-map','0:v:0','-map','1:a:0','-vf','scale=out_color_matrix=bt709,format=yuv420p',
                          '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709',
                          '-c:v','libx264','-preset','fast','-crf','15','-threads:v','8',
                          '-g','72','-keyint_min','72','-sc_threshold','0',
                          '-c:a','aac','-b:a','192k','-ar','44100','-ac','2','-movflags','+faststart',
                          '-metadata','title=Lantern Pavilion',str(target)],stdin=sp.PIPE)
            for f in range(1,217):
                file=tmp/('%04d.bmp'%f)
                while not file.exists():
                    if bp.poll() is not None and not file.exists():
                        raise RuntimeError('Blender stopped before frame %s'%f)
                    time.sleep(.005)
                with Image.open(file) as im:
                    enc.stdin.write(finish(im.convert('RGB'),f).tobytes())
                file.unlink()
                if f%36==0:print('Finished %3d / 216  %.2f s'%(f,time.monotonic()-start),flush=True)
            enc.stdin.close()
            if enc.wait() or bp.wait():raise RuntimeError('Encoding or rendering failed')
        except BaseException:
            if bp.poll() is None:bp.terminate();bp.wait()
            if enc and enc.poll() is None:enc.terminate();enc.wait()
            print((tmp/'cycles.log').read_text()[-2800:],file=sys.stderr)
            raise
    import shutil
    shutil.copyfile(target,'out/final.mp4.tmp')
    os.replace('out/final.mp4.tmp','out/final.mp4')
    print('out/final.mp4   %.2f s'%(time.monotonic()-start))
if __name__=='__main__':
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='pavilion-',dir='/dev/shm') as folder:
        render(Path(folder),sys.argv[1])
