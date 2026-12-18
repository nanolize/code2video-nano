import sys, glob, os
from PIL import Image, ImageDraw
d = sys.argv[1]; out = sys.argv[2]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 2
sel = sys.argv[4].split(',') if len(sys.argv) > 4 else None
fs = sorted(glob.glob(os.path.join(d, 'f*.png')))
if sel: fs = [f for f in fs if any(os.path.basename(f) == 'f%05d.png' % int(s) for s in sel)]
tw = 1920 // cols
ims = [Image.open(f) for f in fs]
th = int(tw * ims[0].height / ims[0].width)
rows = (len(ims) + cols - 1) // cols
sh = Image.new('RGB', (tw * cols, th * rows))
for i, im in enumerate(ims):
    im = im.resize((tw, th), Image.LANCZOS)
    ImageDraw.Draw(im).text((6, 4), os.path.basename(fs[i]), fill=(255, 255, 0))
    sh.paste(im, ((i % cols) * tw, (i // cols) * th))
sh.save(out)
