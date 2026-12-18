import sys, glob
from PIL import Image
d = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 3; w = int(sys.argv[3]) if len(sys.argv) > 3 else 640
fs = sorted(glob.glob(d + '/f*.png'))
h = w * 9 // 16
ims = [Image.open(f).resize((w, h), Image.LANCZOS) for f in fs]
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * h))
for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(d + '/sheet.png'); print(len(fs), 'frames ->', d + '/sheet.png')
