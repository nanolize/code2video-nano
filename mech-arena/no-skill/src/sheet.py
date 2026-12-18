import sys, glob, os
from PIL import Image
d, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3])
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 640
files = sorted(glob.glob(os.path.join(d, '*.png')) + glob.glob(os.path.join(d, '*.jpg')))
if len(sys.argv) > 5:
    a, b = (int(x) for x in sys.argv[5].split(':'))
    files = files[a:b]
th = tw * 9 // 16
rows = (len(files) + cols - 1) // cols
S = Image.new('RGB', (cols * tw, rows * th))
for i, f in enumerate(files):
    S.paste(Image.open(f).resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
S.save(out, quality=90)
print(out, S.size, len(files))
