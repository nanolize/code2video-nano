"""Output print curve. Work in limited-range BT.709 to avoid another RGB round trip."""
import numpy as np
import json,sys
fps=24
lantern=json.load(open('work/cues.json'))['cues'][1]
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3.-2.*x)
def print_lut(f):
    t=f/fps
    # The front skims reflective shelves at grazing incidence. Compress the high
    # end of the response during that pass, leaving black and shadow detail alone.
    phase=t-lantern['on']
    amount=smooth((phase+.17)/.30)*smooth((.83-phase)/.49)
    y=np.arange(256,dtype=np.float32)
    excess=np.maximum(y-78,0)
    roll=excess-72*(1-np.exp(-excess/72))
    z=y-.76*amount*roll
    # Keep subtle texture even on the final exposed frame of the 0.6 s fade.
    z+=(y-16)*.30*smooth((t-44.73)/.24)
    return np.clip(z+.5,0,255).astype('uint8')
def grade():
    size=1920*1080
    src=sys.stdin.buffer
    out=sys.stdout.buffer
    for f in range(1080):
        data=src.read(size*3//2)
        if len(data)!=size*3//2:raise RuntimeError('short input')
        lut=print_lut(f)
        if not np.array_equal(lut,np.arange(256)):
            data=data[:size].translate(lut.tobytes())+data[size:]
        out.write(data)
if __name__=='__main__':
    grade()
