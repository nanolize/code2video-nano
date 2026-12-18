"""Port Meridian. Gimballed arrestors, access tower and marine terminal."""
from math import sin,cos,atan2
from random import Random
from geometry import Batch,empty,anim,mat,glow
import timing

def build(root):
    rng=Random(timing.SEED+72)
    iron=mat('Pier | forged',(.113,.146,.164),.74,.32,1.2)
    black=mat('Pier | manganese',(.032,.046,.056),.69,.35)
    white=mat('Pier | enamel',(.62,.64,.615),.38,.36)
    grey=mat('Pier | lead',(.22,.254,.269),.43,.43)
    nickel=mat('Pier | hydraulic',(.43,.485,.492),.86,.21)
    red=mat('Pier | signal',(.58,.076,.022),.4,.36)
    yellow=mat('Pier | rail',(.78,.425,.065),.4,.42)
    tar=mat('Pier | wet',(.085,.103,.115),.25,.24,1.4)
    rock=mat('Pier | concrete',(.254,.264,.25),.08,.61,1.4)
    glass=mat('Pier | glass',(.018,.066,.087),.46,.15)
    arc=glow('Pier | lamps',(.55,.85,1),12)
    warm=glow('Pier | occupied',(1,.58,.28),3)
    beacon=glow('Pier | aviation',(1,.038,.014),14)
    warn=glow('Pier | caution',(1,.245,.015),1)
    for node in warn.node_tree.nodes:
        for socket in node.inputs:
            if socket.name in ('Emission Strength','Strength'):
                for i in range(13):
                    for offset,power in [(0,.52),(.058,46),(.18,42),(.27,.65)]:
                        socket.default_value=power
                        socket.keyframe_insert('default_value',frame=1+24*(5.15+.51*i+offset))
    def rail(b,x,y,z,dx,dy,c=yellow):
        N=1+int((abs(dx)+abs(dy))/2.9)
        for i in range(N+1):
            b.box((x+dx*i/N,y+dy*i/N,z+.56),(.075,.075,1.12),c)
        for h in (.51,1.09):
            b.beam((x,y,z+h),(x+dx,y+dy,z+h),.065,c)
    def lamp(b,x,y,z,r=.28,c=warn):
        b.pipe((x,y,z),(x,y,z+.16),r*1.35,black)
        b.pipe((x,y,z+.16),(x,y,z+.16+r*2),r,c)
        b.pipe((x,y,z+.16+r*2),(x,y,z+.21+r*2),r,iron)
    # Rear service towers. A battery of feed lines runs down the outward edge.
    b=Batch('01 | Launch derricks',root)
    for k,(x,y,n) in enumerate([(-42,0,7),(38,0,6),(1,44,9)]):
        d=1 if x>0 else -1
        z=14+10*n
        b.box((x,y,16),(22,22,4),rock)
        for a in (-1,1):
            for v in (-1,1):
                X=x+a*6
                Y=y+v*6
                b.box((X,Y,(z+16)*.5),(1.45,1.45,z-16),grey)
                b.box((X,Y-v*.72,(z+16)*.5),(1.72,.28,z-16),white)
                b.box((X,Y+v*.72,(z+16)*.5),(1.72,.28,z-16),white)
                b.box((X,Y,20),(2.6,2.6,6),iron)
                b.beam((X,Y,39),(X+a*6,Y+v*5,14),1.7,grey)
                for j in range(n):
                    h=14+10*j
                    for w in (0,1):
                        if w and v==1 or not w and a==1:continue
                        if k==0 and w and j in (4,5):continue
                        b.beam((X,Y,h),(X+12*(1-w),Y+12*w,h+10),.72,white)
                        b.beam((X,Y,h+10),(X+12*(1-w),Y+12*w,h),.49,iron)
                        b.box((X+6*(1-w),Y+6*w,h+10),(1.25+12*(1-w),1.25+12*w,1.04),grey)
                    b.box((X,Y,h+9.9),(2,2,2.18),red if j in (n-1,n-2,3) else iron)
                lamp(b,X,Y,z+1,.25,beacon)
        for j in range(6):
            X=x+d*(7.7+.25*(j%2))
            Y=y+j*1.85-4.6
            if k==0:
                X-=1.35
                Y=y+(-8.4,-6.65,-4.9,4.9,6.65,8.4)[j]
            r=[.26,.59,.78,.78,.55,.25][j]
            b.pipe((X,Y,14),(X,Y,z+2),r,[yellow,white,nickel,red,grey,white][j])
            for i in range(n):
                h=18+10*i
                b.pipe((X,Y,h),(X,Y,h+.44),r+.18,iron)
        for j in range(1,n+1):
            h=14+10*j
            if k==0 and j==5:
                for v in (-1,1):
                    b.box((x,y+v*5.65,h),(15.7,4.7,.68),iron)
                    b.box((x,y+v*3.34,62.88),(17.1,.4,9.15),grey)
                    b.box((x,y+v*3.16,62.96),(17.32,.12,8.76),black)
                    b.box((x+8.62,y+v*3.31,62.96),(.25,.51,8.76),red)
                for h0 in (58.17,68.1):
                    b.box((x,y,h0),(17.2,10,.71),iron)
            else:
                b.box((x,y,h),(15.7,16,.68),iron)
            b.box((x,y-8,h+.08),(15.6,.09,.27),red)
            b.box((x,y-8,h-.36),(9,.16,.1),arc)
            rail(b,x-7.8,y-8,h+.34,15.6,0)
            for i in (-1,1):
                if k==0 and j==5:
                    for t in (-8,3.4):rail(b,x+i*7.8,y+t,h+.34,0,4.6)
                else:
                    rail(b,x+i*7.8,y-8,h+.34,0,16)
            # Suspended fire stairs
            a=(-1)**j
            b.beam((x+5*a,y-9,h),(x-5*a,y-9,h-10),1.82,black,.33)
            for u in (-1,1):
                b.beam((x+5*a,y-9+u,h+1.16),(x-5*a,y-9+u,h-8.84),.087,yellow)
            for i in range(28):
                b.box((x+a*(5-i/2.8),y-9,h-i/2.8),(.52,2,.1),grey)
            b.box((x+5*a,y-9,h),(2.5,3,.4),iron)
        for start,end in ([(18,58),(68,z)] if k==0 else [(18,z)]):
            h=(start+end)/2
            b.box((x,y,h),(5,6,end-start),white)
            b.box((x-1,y-3,h),(1.6,.13,end-start),glass)
        for i in range(2):
            X=x+3.6*i
            b.pipe((X,y,z),(X,y,z+14-3*i),.3,white,8,.087)
            lamp(b,X,y,z+14-3*i,.21,beacon)
        for a in (-1,1):
            b.box((x+a*4,y-6,z+1),(4,1,2),iron)
            for i in range(4):
                b.box((x+a*4-1.5+i,y-6.52,z+1),(.84,.1,1.35),arc)
    b.finish()
    # Split quick-disconnect arms and trunnion plates.
    b=Batch('02 | Reaction sockets',root)
    b.box((30,0,56),(2.6,10,12),iron)
    for v in (-1,1):
        h=56+v*4
        b.box((30,0,h),(6,11,4),iron)
        for s in (-1,1):
            b.box((27.5,s*4.25,h),(4,1.1,4),red)
            lamp(b,27,s*4.25,h+2,.52)
            def bearing(x,z,y,r,d,c):
                b.pipe((x,s*y,z),(x,s*(y+d),z),r,c,28)
            bearing(30,h,5.46,1.91,.22,black)
            bearing(30,h,5.6,1.64,.23,grey)
            bearing(30,h,5.74,1.16,.22,red)
            bearing(30,h,5.93,.73,.12,black)
            bearing(30,h,6,.49,.15,warn)
            for j in range(12):
                bearing(30+1.4*cos(.5236*j),h+1.4*sin(.5236*j),5.8,.11,.126,nickel)
            b.box((32.49,s*5.57,h),(.48,.26,3.48),yellow)
            b.box((27.39,s*5.57,h),(.34,.26,3.48),warn)
            bearing(28.8,56+v*.89,4.69,.89,2.55,black)
            bearing(28.8,56+v*.89,7.24,.61,.32,nickel)
    b.finish()
    for v in (-1,1):
        z=56+v*4
        pivot=empty('02 | Unlock',root,(30,0,z))
        anim(pivot,'rotation_euler',lambda t:(0,v*1.33*timing.clamp_release(t),0),7,10)
        b=Batch('02 | Split jaw',pivot)
        b.pipe((0,-5,0),(0,5,0),1.57,nickel,24)
        for s in (-1,1):
            y=2.3*s
            b.box((-9.65,y,-v*.79),(18.7,2.2,2.32),red,(0,-.089*v,0))
            b.beam((0,y,v*1.75),(-18.3,y,-1.13*v),.72,white,2.44)
            for i in range(7):
                h=1.67-i*2.15
                b.box((h-4,y+s*1.09,(h-4)*.089*v),(1.8,.27,.76),iron)
                b.box((h-4,y+s*1.25,(h-4)*.089*v),(.96,.09,.16),warn if i%2==0 else yellow)
            for j in range(2):
                b.pipe((-3,y+s*(1.5+j*.26),-.69*v),(-18,y+s*(1.5+j*.26),-2*v),.127,nickel)
            for i in range(3):
                b.box((-18+i*4.6,y,-v*(1.64-.42*i)),(.73,2.78,3.2),grey)
            b.box((-19.37,y,-v*1.8),(1.24,2.34,2.97),black)
            for i in range(5):
                b.box((-19.1,y+s*1.23,-v*(2.85-i*.54)),(1.15,.16,.28),yellow)
            for a,r,c in [(4.1,1.61,black),(4.3,1.1,grey),(4.5,.83,nickel),(4.6,.43,red)]:
                b.pipe((-9,s*a,0),(-9,s*(a+.24),0),r,c,20)
            b.pipe((-9,s*4.6,0),(-9,s*7.44,0),.67,iron,20)
            b.pipe((-9,s*7.44,0),(-9,s*7.53,0),.49,nickel,16)
            b.pipe((-17,y,0),(-6,y,v*1.98),.38,nickel,12)
            b.pipe((-10,y,v*1.26),(-1,y,v*2.88),.61,black,14)
        b.box((-6,0,0),(4,4,1.4),grey)
        b.finish(.057)
        # Trunnion-to-pin vector changes in length and pitch. The piston
        # stays fixed to the moving pin as the barrel rotates in its socket.
        def pin(t):
            angle=1.33*timing.clamp_release(t)
            return (30-9*cos(angle),0,z+v*9*sin(angle))
        def pitch(t):
            x,_,h=pin(t)
            return (0,atan2(h-56-v*.89,28.8-x),0)
        for part in ('barrel','piston'):
            g=empty('02 | '+part,root,(28.8,0,56+v*.89))
            anim(g,'rotation_euler',pitch,7,10,1)
            if part=='piston':
                anim(g,'location',pin,7,10,1)
            b=Batch('02 | Twin hydraulic actuators',g)
            for s in (-1,1):
                y=6.92*s
                if part=='barrel':
                    b.pipe((0,y,0),(-6.25,y,0),.515,black,20)
                    for a,c in ((-.9,iron),(-1.4,red),(-4.69,red),(-5.24,grey),(-6,white)):
                        b.pipe((a,y,0),(a-.32,y,0),.595,c,20)
                    b.pipe((-1,y,.54),(-5.29,y,.54),.074,red)
                else:
                    b.pipe((0,y,0),(6.46,y,0),.324,nickel,20)
                    b.pipe((0,y,0),(.9,y,0),.46,yellow,20)
            b.finish(.027)
    # Retractable pressurised personnel walkway
    p=empty('03 | Shuttle',root)
    # Westward in sea coordinates
    anim(p,'location',lambda t:(-21*(1-timing.gantry_extension(t)),0,0),5.5,9)
    b=Batch('03 | Airbridge',p)
    b.box((-25.5,0,62.6),(29,3.8,4.45),white)
    for h in (60,65):
        b.box((-25.5,0,h),(29,5.25,.68),iron)
        for v in (-1,1):
            b.box((-25.5,v*2.62,h),(29,.25,.35),red)
    for v in (-1,1):
        y=v*2
        b.box((-25.5,y,63),(28.8,.21,2.84),glass)
        b.box((-25.5,y*1.12,63.86),(28.8,.23,.23),arc)
        for i in range(12):
            x=-39+i*2.39
            b.box((x,y*1.16,62.5),(.23,.63,5),grey)
            b.beam((x,y*1.19,62.5-2.24*(-1)**i),(x+2.37,y*1.19,62.5+2.24*(-1)**i),.18,white)
        for j in range(3):
            b.pipe((-40,v*(.66+j*.61),59.28),(-12,v*(.66+j*.61),59.28),.27,[yellow,white,nickel][j])
        rail(b,-40,v*2.44,65.34,28,0)
        lamp(b,-12,v*2.31,66.5,.32)
    for i in range(7):
        b.box((-10.22-.34*i,0,62.75),(.37,4.48+i%2,5.3+i%2),iron if i%2 else red)
    b.finish(.028)
    b=Batch('04 | Water table and deck',root)
    b.box((0,85,6),(254,124,16),rock)
    b.box((0,85,13.8),(252,124,.48),tar)
    for s in (-1,1):
        b.box((75*s,-38,5),(104,122,17),rock)
        b.box((75*s,-38,13.5),(104,122,1),tar)
        for i in range(15):
            y=20-8*i
            b.box((23.8*s,y,9),(4,7.82,10.44),iron)
            b.box((23.6*s,y,14.37),(2.9,7.6,.36),grey)
            b.box((26*s,y,14.08),(.25,7.6,.08),yellow)
            b.box((31*s,y,14.08),(.22,4,.1),white)
            b.box((36*s,y,14.08),(.25,7.6,.08),white)
            b.box((s*22.66,y,14.59),(.38,2,.11),warm)
            b.box((22*s,y,8.7),(3,1.3,12),grey)
            b.beam((22*s,y,5),(22*s,y-7.8,12),.77,grey)
            if i<8:
                b.pipe((22*s,y,13.37),(20*s,y,12.56),.69,nickel)
            if i%3==0:
                lamp(b,s*23,y,14.64,.28,arc)
        rail(b,25.14*s,-98,14.1,0,120)
        for i in range(12):
            x=(32+i*7.94)*s
            b.box((x,-99,7),(1.47,1.61,15),black)
            b.box((x,-99.87,11),(1.3,.17,2),yellow)
            b.box((x,-97.86,14.15),(7.66,1,.66),grey)
            b.box((x,-98.46,13.4),(4,.25,.31),arc)
        rail(b,s*25,-98,14.48,s*100,0)
        for j in range(2):
            for i in range(30):
                b.box((s*(38+j*16),-96+i*2,14.14),(1.18,.23,.13),yellow,-.71)
        for j in range(6):
            x=s*(40+j*2.26)
            r=[.57,1,.9,.3,.43,.7][j]
            z=15.72
            b.pipe((x,-91,z),(x,-17,z),r,[red,white,nickel,black,yellow,grey][j],16)
            for y in range(-89,-16,5):
                b.pipe((x,y,z),(x,y+.29,z),r+.108,iron,12)
            b.pipe((x,-91,0),(x,-91,z),r,grey)
            b.ball((x,-91,z),r,grey)
        for y in range(-89,-16,10):
            b.box((45*s,y,14.38),(13,.75,.84),iron)
        for y in (-82,-46):
            b.box((45*s,y,17.4),(17,2.6,.37),iron)
            rail(b,37*s,y-1.28,17.6,16*s,0)
            for x in (37,53):
                b.box((s*x,y,15.6),(1.1,2.6,3.2),red)
        # electric service tractors
        for i in range(5):
            x=s*(29 if i<3 else 58)
            y=-77+18*i
            c=[white,yellow,red,white,white][i]
            b.box((x,y,14.81),(2.58,6.98,.78),black)
            b.box((x,y-1.98,15.69),(2.6,2.74,1.94),c)
            b.box((x,y-2,16.16),(2.65,2.78,.8),glass)
            b.box((x,y+1.31,15.86),(2.5,4.18,1.54),grey)
            for j in range(5):
                b.box((x,y+.76*j,15.83),(2.62,.16,1.52),white)
            for v in (-1,1):
                b.box((x+v,y-3.45,15.22),(.53,.19,.29),arc)
            for h in (-2.21,1,2.57):
                b.pipe((x-1.46,y+h,14.55),(x+1.46,y+h,14.55),.55,black)
            lamp(b,x,y-2,16.66,.16,warm)
    b.finish()
    b=Batch('05 | Port authority',root)
    def block(x,y,z,w,d,h,c):
        b.box((x,y,z+h/2),(w,d,h),c)
        b.box((x,y,z+h),(w+1,d+1,.99),grey)
        for i in range(1,int(h/5)):
            H=z+5*i
            b.box((x,y,H),(w+.57,d+.5,1.49),glass)
            for j in range(1,int(w/5)):
                if rng.random()<.42:
                    b.box((x-w/2+j*5,y-d/2-.31,H),(4,.14,1.12),warm)
        for i in range(int(w/7)):
            b.box((x-w/2+4+i*7,y,z+h*.5),(1,d+1,h),grey)
            b.box((x-w/2+4+i*7,y+2,z+h+1.53),(4,d*.5,2),iron)
    for s in (-1,1):
        for i in range(3):
            block(s*94,-55+i*56,14,54,46,14+i*9,white if (s+i)%3 else grey)
        for i in range(3):
            for j in range(2):
                x=s*(51+26*i)
                y=87+31*j
                h=29+i*8
                b.pipe((x,y,14),(x,y,h),11,white,32)
                b.pipe((x,y,h-6),(x,y,h-3),11.07,red,32)
                b.pipe((x,y,h),(x,y,h+2),11,grey,32,2)
                b.ring((x,y,h+.2),11,.36,iron,32,5)
                b.pipe((x-6,y-9.7,14),(x-6,y-9.7,h),.82,grey)
        # approach causeways
        b.box((s*274,63,9),(298,24,9.6),rock)
        b.box((s*274,63,14),(298,24,.51),tar)
        b.box((s*274,63,14.35),(298,.42,.27),yellow)
        for i in range(10):
            b.pipe((s*(138+i*30),63,-7),(s*(138+i*30),63,10),6.9,grey)
        b.box((s*358,173,4),(132,495,18),rock)
        for i in range(8):
            for j in range(2):
                x=s*(335+j*56)
                y=-39+60*i
                if i==2:continue
                block(x,y,13,38,39,rng.randrange(10,41),white if i%3 else grey)
        # cargo cranes
        for i in range(4):
            x=s*289
            y=12+i*119
            h=65+i*5
            c=red if i%2 else yellow
            for t in (-1,1):
                Y=y+t*7
                for v in (1,17):
                    b.beam((x+v*s,Y,9),(x+9*s,Y,h),2,c)
                b.beam((x+s*29,Y,h),(x-s*56,Y,h),2,grey)
                b.beam((x+s*29,Y,h+4),(x-s*56,Y,h+4),1,c)
                for j in range(14):
                    b.beam((x+s*(29-6*j),Y,h),(x+s*(23-6*j),Y,h+4),.69,c)
                b.beam((x+s*9,Y,h+21),(x-s*44,Y,h+4),.4,black)
                b.beam((x+s*9,Y,h+21),(x+s*27,Y,h+4),.4,black)
                b.beam((x+s*9,Y,h),(x+s*9,Y,h+21),1,c)
                lamp(b,x+s*9,Y,h+21,.44,beacon)
            b.box((x+26*s,y,h-4),(8,16,9),grey)
            b.box((x-6*s,y,h-2),(7,16,6),white)
            b.box((x-6*s,y,h-2),(8,16.1,2.6),glass)
        # jetties
        b.box((s*435,63,2),(32,830,13),rock)
        for i in range(64):
            b.box((s*420,461-i*13,3),(12,11,9),grey,rng.random())
        for j in range(3):
            x=s*(177+j*51)
            y=142+j*88
            b.box((x,y,1.3),(17,56,6),black)
            b.box((x,y,3.8),(17.2,56.4,.8),red)
            block(x,y+7,4.3,15,21,11,white)
            b.pipe((x,y,14),(x,y,27),.56,iron)
            lamp(b,x,y,27,.37,beacon)
            for i in range(3):
                b.box((x-5+i*5,y-16,6.22),(4.75,16,4.2),(iron,red,grey)[i])
    b.finish()
    # Project the western apron toward the travelling camera. Low collecting
    # lines cross frame first, then the taller, northbound runs by the pumps.
    b=Batch('06 | Manifold gallery',root)
    b.box((-63,-118.5,5),(80,39,17),rock)
    b.box((-63,-118.5,13.68),(80,39,.64),tar)
    def fence(x,y,z,w,d):
        for s in (-1,1):
            rail(b,x-w*.5,y+s*d*.5,z,w,0)
            rail(b,x+s*w*.5,y-d*.5,z,0,d)
    # Instrument room. Deep sun shades, glass mullions and exposed blowers.
    b.box((-80,-118,22),(22,29,16),grey)
    for j in range(3):
        z=16+j*5.32
        b.box((-80,-118,z),(22.2,29.2,2.3),glass)
        b.box((-80,-118,z+1.51),(23.4,30.3,.54),white)
        for i in range(12):
            y=-131+i*2.36
            b.box((-68.91,y,z),(.34,.12,2.65),nickel)
            if (i+2*j)%4!=1:
                b.box((-68.86,y+1.18,z+.75),(.12,1.96,.082),warm)
        for i in range(10):
            b.box((-89.9+2.21*i,-132.73,z),(.21,.51,2.8),iron)
    for x in (-86,-75):
        b.box((x,-118,31.28),(7,18,2.59),iron)
        for i in range(3):
            y=-124+i*6
            b.pipe((x,y,32.3),(x,y,33),2.56,grey,24)
            b.pipe((x,y,33),(x,y,33.22),2.17,black,20)
            b.ring((x,y,33.23),2.18,.11,nickel,24,5)
    for i in range(6):
        y=-130+i*4.85
        b.box((-68.8,y,22),(.6,.54,16.2),white)
        for j in range(3):
            b.box((-68.4,y,15+5.3*j),(.46,.64,.63),red)
    for h in (19.68,29.85):
        b.box((-67.73,-118,h),(2.61,29,.29),iron)
        rail(b,-66.52,-132,h+.16,0,28)
        b.box((-66.41,-118,h),(.22,28.95,.16),yellow)
        for i in range(9):
            y=-131+i*3.33
            b.beam((-66.48,y,h-.16),(-68.72,y,h-1.93),.184,iron)
            b.box((-66.82,y,h-.24),(.44,1.62,.08),arc)
    def flange(x,y,z,r,c):
        b.pipe((x-.18,y,z),(x+.14,y,z),r+.13,c,20)
        b.pipe((x-.05,y,z),(x+.03,y,z),r+.17,iron,20)
        for i in range(8):
            q=(r+.069)*cos(i*.785398)
            p=(r+.069)*sin(i*.785398)
            b.pipe((x-.23,y+q,z+p),(x+.2,y+q,z+p),.036,black,6)
    # The pipe ends turn at a constant radius. Slightly overlapping sleeves
    # join pipe sections on both sides of each change of direction.
    for j,(z,r,c) in enumerate([(18.3,.54,white),(17.6,.96,nickel),(17.57,.93,red),(17.49,.38,iron),(17.9,.47,yellow)]):
        y=-131+j*2.24
        x=-26.24-j*2.24
        b.pipe((-69,y,z),(x-1.49,y,z),r,c,24)
        for X in range(-64,-38,5):
            flange(X,y,z,r,grey)
        for i in range(8):
            def elbow(q):
                a=q*.19634954
                return x-1.5+1.5*sin(a),y+1.5-1.5*cos(a),z
            b.pipe(elbow(i),elbow(i+1),r,c,20)
            b.ball(elbow(i),r,c,16,8)
        b.pipe((x,y+1.47,z),(x,-103,z),r,c,20)
        b.pipe((x,-105,z),(x,-105,14),r,grey,20)
        for k in range(4):
            u=-120+k*5
            b.pipe((x,u,z),(x,u+.26,z),r+.13,iron,20)
        for p in range(6):
            X=-63+p*5
            b.box((X,y,15.55),(1.35,1.28,3.09),iron)
            b.box((X,y,z-r),(.75,2.16,.47),grey)
    for y in (-133.4,-120.26):
        b.box((-51,y,18.65),(36,1.8,.27),iron)
        b.box((-51,y-.87,18.68),(36,.16,.27),red)
        rail(b,-68.96,y-.79,18.8,36,0)
        rail(b,-68.96,y+.79,18.8,36,0)
        for x in range(-68,-32,5):
            b.box((x,y,16.3),(.51,1.8,4.6),grey)
            b.box((x,y-.93,18.48),(2.1,.24,.18),warm)
            b.beam((x,y,14.3),(x+5,y,18.43),.28,grey)
    # Tankhouse and a high-pressure header just short of the flame trench
    b.box((-28.1,-108.6,17.45),(9.2,11.2,6.9),white)
    b.box((-28.1,-108.6,21.29),(10.1,12.18,.93),iron)
    fence(-28.1,-108.6,21.75,9.66,11.72)
    for j in range(16):
        b.box((-28.1,-114.23,16.1+j*.217),(8.7,.36,.154),grey)
    for j in range(4):
        r=.43+j*.046
        y=-105.54-j*2.28
        x=-36.55-j*2.48
        b.pipe((-31,y,20.38),(x,y,20.38),r,nickel,16)
        flange(-33.82,y,20.38,r,red)
        b.ball((x,y,20.38),r,nickel,16,8)
        b.pipe((x,y,20.38),(x,y,14),r,nickel,16)
        b.pipe((x,y,17.8),(x,y,19.55),r+.15,red,16)
        b.pipe((x,y,20.1),(x,y,21.42),r*.46,iron)
        b.ring((x,y,21.38),.53,.048,yellow,24,6)
        b.box((x,y,21.38),(1.03,.09,.072),yellow)
        b.box((x,y,21.38),(.09,1.03,.072),yellow)
    for j in range(2):
        lamp(b,-24,-104-j*9,22,.18,arc)
        b.box((-26-j*4,-108.6,22.26),(2.81,6,1.34),grey)
    b.finish()
    b=Batch('07 | Shore utilities',root)
    for s,k in [(-1,0),(-1,2),(1,1),(1,2)]:
        y=-55+56*k
        h=28+k*9
        fence(s*94,y,h+.5,53.6,45.1)
        for j in range(2):
            Y=y-9+18*j
            H=h+5+((k+j)%3)*3
            b.box((s*79,Y,(H+h)*.5),(13,13,H-h),white)
            b.box((s*79,Y,H),(13.54,13.54,.76),iron)
            for i in range(7):
                b.box((s*72.44,Y,h+1+i*.46),(.38,11.8,.35),iron)
            if j==(k%2):
                b.pipe((s*79,Y,H),(s*79,Y,H+3),1.42,red)
                b.pipe((s*79,Y,H+3),(s*79,Y,H+12),.36,nickel,10,.14)
                lamp(b,s*79,Y,H+12,.31,beacon)
        for j in range(5):
            Y=y-14.5+j*1.55
            x=66*s
            r=[.21,.54,.55,.44,.32][j]
            c=[yellow,white,grey,red,nickel][j]
            b.pipe((x,Y,14),(x,Y,h+2),r,c,16)
            b.ball((x,Y,h+2),r,c)
            b.pipe((x,Y,h+2),(s*73,Y,h+2),r,c,16)
            for Z in range(16,h,4):
                b.pipe((x,Y,Z),(x,Y,Z+.33),r+.14,iron,12)
        for i in range(3):
            X=s*(86+5*i)
            y0=y-23.8
            b.box((X,y0,18.12),(4.82,2.05,8.25),iron)
            for j in range(17):
                b.box((X,y0-1.12,14.43+.39*j),(4.44,.66,.32),grey)
            b.box((X,y0-1.04,21.8),(3.54,.27,.14),arc)
    for s in (-1,1):
        # Outside stairs linking the roofs of the forward production halls.
        x=64*s
        for i in range(6):
            y=-22+(-1)**i*4
            z=14+4*i
            b.box((x,y,z),(4,3,.45),iron)
            b.beam((x,y,z),(x,-44-y,z+4),3,grey,.42)
            for j in range(2):
                X=x+(j-.5)*3
                b.beam((X,y,z+1.4),(X,-44-y,z+5.4),.12,yellow)
                b.box((X,y,z+2),(.2,.2,6),iron)
    b.finish()
