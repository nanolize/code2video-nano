from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from timing import *
import sys
def sheet(folder,frames,name='review',width=512,ncols=3,crop=None):
    path=Path('out')/folder
    w,h=(width,round(width*.5625)) if not crop else (crop[2]-crop[0],crop[3]-crop[1])
    a=Image.new("RGB",(w*ncols,(h+26)*ceil(len(frames)/ncols)),(12,19,27))
    try:font=ImageFont.truetype('DejaVuSans.ttf',15)
    except:font=ImageFont.load_default()
    for i,f in enumerate(frames):
        x,y=(i%ncols)*w,(i//ncols)*(h+26)
        img=Image.open(path/('frame_%04d.png'%f)).convert("RGB")
        a.paste(img.crop(crop) if crop else img.resize((w,h)),(x,y))
        txt=['Berth','Release','Ignition','Downrange','Convection','Stratosphere','Coast','Capture','Geosynchronous'][int((f-1)/120)]
        ImageDraw.Draw(a).text((x+7,y+h+4),f'{f:04d}    {seconds(f):05.2f}s     {txt}',fill=(213,227,232),font=font)
    a.save(path/(name+'.jpg'),quality=95)
if __name__=='__main__':
    frames=sorted(int(p.stem[-4:]) for p in (Path('out')/sys.argv[1]).glob('frame_*.png')) if len(sys.argv)<3 else [int(f) for f in sys.argv[2].split(',')]
    sheet(sys.argv[1],frames)
