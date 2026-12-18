import numpy as np
from PIL import Image,ImageDraw,ImageFilter
R=np.random.default_rng(4519)
S=1024
def noise(n,w=None):
 a=R.normal(size=(n,w or n)).astype('f')
 return np.array(Image.fromarray(np.tile(a,(3,3))).resize((S*3,S*3),Image.Resampling.BICUBIC))[S:S*2,S:S*2]
def pack(*args):
 return (np.stack(args,axis=2)*255+.5).clip(0,255).astype('uint8')
def store(base,h,amp,rough,wash=0):
 dx,dy=[(np.roll(h,1,i)-np.roll(h,-1,i))*amp for i in (1,0)]
 n=1/np.sqrt(1+dx**2+dy**2)
 data.append(pack(base*(1+wash),base,base*(1-wash),rough+zero))
 data.append(pack(.5+.5*dx*n,.5+.5*dy*n,n,h))
data=[]
zero=np.zeros((S,S)); y,x=np.indices((S,S))/S
n0,n1,n2,n3,n4,n5,n6,n7,n8=[noise(2**i) for i in range(2,11)]
coarse=n0*.5+n1*.34+n2*.25+n3*.19+n4*.135+n5*.075+n6*.06+n7*.046+n8*.03
fine=n4*.45+n5*.31+n6*.21+n7*.155+n8*.11
grit=n6*.34+n7*.29+n8*.33
def stone(nx,ny,isbrick):
 a=x*nx+.044*n1+(.012*n2+.008*n4+.005*n5+.004*n6)*[1,.44][isbrick]
 b=y*ny+.083*n0+(.025*n1+.018*n3+.008*n5+.006*n6)*[1,.4][isbrick]
 i=np.floor(b)
 a+=i%2*.5 if isbrick else R.random(ny)[i.astype(int)%ny]
 v=R.normal(size=(4,ny,nx))[:,i.astype(int)%ny,np.floor(a).astype(int)%nx]
 r=.083 if isbrick else .17
 u=abs((a%1)-.5)*(ny/nx)-ny/nx*.5+r
 w=abs((b%1)-.5)-.5+r
 d=r-(np.sqrt(np.maximum(u,0)**2+np.maximum(w,0)**2)+np.minimum(0,np.maximum(u,w)))
 g=np.clip((d-.029)/(.044 if isbrick else .089),0,1)
 top=g*g*(3-2*g)
 if isbrick:
  h=top*.35+fine*.027+grit*.01
  store(.58+top*(v[0]*.12-.08)+coarse*.08+grit*.077+fine*.055+(1-top)*.13,h,1.19,.72,v[1]*.064)
 else:
  h=(.41+.27*np.sqrt(d.clip(0,.6))+.037*v[1]+fine*.026+coarse*.022)*top+grit*.008
  store((.23+top*(.32+v[0]*.098)+coarse*.065+fine*.069+grit*.074),h,1.72,.33+coarse*.08+grit*.108,v[2]*.089)
stone(15,25,False)
stone(11,31,True)
pits=np.clip((fine-.45)*2,0,1)
store(.71+coarse*.101+grit*.061+fine*.054-pits*.19,.49+coarse*.069+grit*.014-pits*.039,1.34,.75)
wood=noise(7,218)*.42+noise(28,402)*.28+noise(2,80)*.35
store(.62+wood*.12+coarse*.087+grit*.06,.5+wood*.036+fine*.026,.85,.55)
store(.66+coarse*.086+grit*.057+fine*.06,.43+fine*.044+grit*.023+coarse*.089,.86,.53)
store(.46+coarse*.093+fine*.05+grit*.06,.5+fine*.037+grit*.011,.89,.59)
# continuously wrapping fog field, droplet breakup and grain
data.append(pack(coarse*.23+.5,n1*.16+n2*.14+n3*.083+n4*.05+n5*.029+.5, fine*.29+.5,grit*.26+.5))
np.stack(data).tofile('work/masonry.bin')
# high-pass blue noise with uniform distribution
n=R.normal(size=(256,256));kx,ky=np.meshgrid(np.fft.fftfreq(256),np.fft.fftfreq(256))
b=np.fft.ifft2(np.fft.fft2(n)*np.minimum(1,(kx*kx+ky*ky)*6)).real
(b.flatten().argsort().argsort()//256).astype('uint8').tofile('work/grain.bin')
