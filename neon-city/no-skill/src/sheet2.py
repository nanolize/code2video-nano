import sys, glob, os
from PIL import Image, ImageDraw
d, out, cols, rows = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
fs = sorted(glob.glob(os.path.join(d, '*.png')))
per = cols * rows
for k in range(0, len(fs), per):
    ims = [Image.open(f) for f in fs[k:k + per]]
    w, h = ims[0].size
    sh = Image.new('RGB', (w * cols, h * rows))
    for i, im in enumerate(ims):
        ImageDraw.Draw(im).text((4, 2), os.path.basename(fs[k + i])[1:6], fill=(255, 255, 0))
        sh.paste(im, ((i % cols) * w, (i // cols) * h))
    sh.save(out % (k // per))
