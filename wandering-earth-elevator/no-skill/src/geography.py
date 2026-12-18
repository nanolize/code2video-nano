"""Hand traced continental control polygons in degrees, procedural erosion and isobars."""
import bpy,numpy as np
from timing import SEED
coasts=[
# Africa
[(-17,14),(-13,25),(-6,35),(0,36),(10,37),(12,33),(20,31),(25,32),(32,31),(35,24),(43,12),(51,12),(48,5),(42,-1),(39,-11),(35,-18),(32,-25),(26,-33),(19,-35),(15,-26),(11,-17),(14,-10),(9,-1),(9,4),(3,6),(-7,4),(-15,9)],
[(44,-24),(44,-16),(50,-12),(49,-23),(46,-26)],
# Europe, Asia
[(-10,36),(-10,43),(-2,44),(-5,48),(6,52),(11,58),(20,55),(28,60),(19,65),(17,59),(10,57),(5,61),(15,69),(30,71),(42,66),(50,69),(63,68),(72,74),(90,73),(150,62),(124,43),(119,19),(101,7),(86,22),(77,7),(69,23),(60,25),(56,27),(52,29),(49,30),(55,23),(57,23),(58,17),(44,12),(38,20),(34,28),(35,36),(25,36),(28,41),(22,40),(23,36),(19,40),(14,45),(13,43),(17,40),(16,38),(8,44),(4,43),(0,38),(-4,36)],
[(0,51),(1,53),(-4,55),(-3,59),(-7,58),(-6,55),(-4,53),(-6,50)],[(-11,52),(-10,55),(-6,55),(-6,52)],
[(-57,60),(-70,76),(-46,84),(-20,82),(-18,72),(-41,60)],
# South America
[(-78,9),(-70,12),(-61,10),(-51,4),(-50,0),(-41,-2),(-34,-6),(-39,-17),(-41,-23),(-52,-30),(-57,-38),(-64,-41),(-67,-54),(-72,-53),(-75,-41),(-71,-27),(-74,-14),(-81,-6)],
[(-125,23),(-88,13),(-77,8),(-90,20),(-94,29),(-82,30),(-80,26),(-79,33),(-70,43),(-55,50),(-64,61),(-100,74),(-128,51)],
[(-180,-71),(-56,-68),(2,-73),(55,-66),(180,-70),(180,-90),(-180,-90)]]
def atlas():
    W,H=3072,1536
    rng=np.random.default_rng(SEED+119)
    land=np.zeros((H,W),np.float32)
    for shape in coasts:
        for y in range(H):
            lat=(y+.5)*180/H-90
            cuts=sorted(round((a+(lat-b)*(c-a)/(d-b)+180)*W/360) for (a,b),(c,d) in zip(shape,shape[1:]+shape[:1]) if (b<=lat<d or d<=lat<b))
            for l,r in zip(cuts[::2],cuts[1::2]):land[y,l:r]=1
    for d in [9,6,5,3,2,1]:
        for axis in [0,1]:
            land=.5*land+.25*(np.roll(land,d,axis)+np.roll(land,-d,axis))
    data=np.ones((H,W,4),np.float32);data[:,:,0]=land
    # Generate a cloud formation field with several distinct rotating storm systems
    field=rng.standard_normal((1024,1024),dtype=np.float32)
    def noise(x,y):
        X=np.floor(x).astype(np.int32);Y=np.floor(y).astype(np.int32)
        f=(x-X).astype(np.float32);g=(y-Y).astype(np.float32)
        f*=f*(3-2*f);g*=g*(3-2*g)
        return sum(field[(Y+j)%1024,(X+i)%1024]*u*v for i,u in enumerate((1-f,f)) for j,v in enumerate((1-g,g)))
    for k in range(0,H,128):
        y,x=np.mgrid[k:k+128,:W].astype(np.float32)
        x=x*360/W-180;y=y*180/H-90
        a=x.copy();b=y+4*np.sin(x*.097+y*.13)
        front=np.zeros_like(a)
        for u,v,size,d in [(-32,30,24,1),(-14,-31,17,-1),(-46,-44,24,-1),(43,-42,20,-1),(7,51,16,1),(61,4,21,1),(-42,6,10,1)]:
            r=np.hypot(a-u,b-v)/size
            theta=d*4.95*np.exp(-r*r*2.3)
            ss=np.sin(theta);cc=np.cos(theta)
            a,b=u+(a-u)*cc-(b-v)*ss,v+(b-v)*cc+(a-u)*ss
            front+=np.exp(-r*r*2)*np.cos(11*r+.15*a)
        for scale in [7,2.8,1.1,.37]:
            a+=.38*scale*noise(a/scale,b/scale)
            b+=.29*scale*noise(a/scale+409,b/scale)
        rain=.5*front-.33*np.cos(.24*y+2)+.2*np.sin(x/9)
        for i in range(7):
            s=8*.5**i
            rain+=noise(a/s,b/s*2.55)*(.69**i)
        data[k:k+128,:,1]=np.clip(.24+rain*.32,0,1)
        data[k:k+128,:,2]=np.clip(.5+noise(x/7,y/5)*.25,0,1)
    img=bpy.data.images.new('Atlas • land, fronts, biomass',width=W,height=H,alpha=False)
    img.colorspace_settings.name='Non-Color';img.pixels.foreach_set(data.ravel());img.pack()
    return img
