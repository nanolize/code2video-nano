# Periodic rock grain, clouds, stress veins and brushed mineral inclusions.
import numpy as np, sys
from scipy.ndimage import map_coordinates
rng=np.random.default_rng(853)
N=1536
y,x=np.mgrid[:N,:N].astype('f')/N
def band(a,b=None):
    b=b or a
    return map_coordinates(rng.normal(size=(a,b)).astype('f'),[y*a,x*b],order=3,mode='grid-wrap')
def fb(scale,p):
    a=sum(band(scale*2**i)*p**i for i in range(10) if scale*2**i<=N)
    return a/a.std()
cloud=fb(4,.55)
grain=fb(28,.83)
def veins(n,warp):
    X=x*n+warp*cloud+.045*grain
    Y=y*n+warp*fb(6,.52)+.05*grain
    ix=np.floor(X).astype(int);iy=np.floor(Y).astype(int)
    pts=rng.uniform(.09,.91,(n,n,2)).astype('f')
    d1=d2=np.full_like(x,50)
    for j in [-1,0,1]:
        for i in [-1,0,1]:
            px,py=pts[(iy+j)%n,(ix+i)%n].transpose(2,0,1)
            d=((X-ix-i-px)**2+(Y-iy-j-py)**2)**.5
            d2=np.minimum(d2,np.maximum(d1,d))
            d1=np.minimum(d1,d)
    return np.exp(-50*(d2-d1))+.25*np.exp(-9*(d2-d1))
v=veins(8,.18)+.42*veins(22,.25)
strata=band(180,13)*.55+band(32,8)*.6+band(490,40)*.4+.55*grain
fields=np.stack([.5+grain*.17,.5+cloud*.17,v*.8,.5+strata*.17],axis=-1)
np.uint8(np.clip(fields*255,0,255)).tofile(sys.argv[1]+'/fields.bin')
