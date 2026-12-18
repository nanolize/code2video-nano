import sys
from PIL import Image, ImageDraw
import math
files=sorted(sys.argv[4:])
w=int(sys.argv[2]);h=w*9//16
n=int(sys.argv[3])
sheet=Image.new('RGB',(w*n,h*math.ceil(len(files)/n)))
for i,p in enumerate(files):
    im=Image.open(p).resize((w,h),Image.Resampling.LANCZOS)
    sheet.paste(im,(w*(i%n),h*(i//n)))
sheet.save(sys.argv[1],quality=96,subsampling=0)
