from PIL import Image
import sys
a=sys.argv[1:]
s=Image.new('RGB',(1280,360*((len(a)+1)//2)))
for i,f in enumerate(a):
 im=Image.open('work/f'+f+'.png')
 s.paste(im.resize((640,360),Image.Resampling.LANCZOS),(i%2*640,i//2*360))
s.save('work/look.png')
