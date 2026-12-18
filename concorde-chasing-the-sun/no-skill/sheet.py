import sys,glob,os
from PIL import Image,ImageDraw
def sheet(path,frames=None,w=384,cols=4):
 fs=sorted(glob.glob(path+'/frame_????.png')) if frames is None else [path+'/frame_%04d.png'%i for i in frames]
 h=w*9//16
 for start in range(0,len(fs),cols*5):
  a=fs[start:start+cols*5];out=Image.new('RGB',(cols*w,((len(a)+cols-1)//cols)*(h+18)))
  d=ImageDraw.Draw(out)
  for j,file in enumerate(a):
   p=j%cols*w,j//cols*(h+18)
   with Image.open(file) as im:out.paste(im.resize((w,h)),p)
   d.text((p[0]+2,p[1]+h+1),file[-8:-4])
  out.save(path+'/contact%d.jpg'%(start//(cols*5)),quality=93)
if __name__=='__main__':sheet(sys.argv[1],w=int(sys.argv[2]) if len(sys.argv)>2 else 384)
