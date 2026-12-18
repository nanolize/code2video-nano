"""Meridian transfer wheel. Non-rotating capture throat, despun cable channel,
six braced transfer tubes, accommodation annulus and folding collector booms.
All dimensions in metres, local origin on the bearing centre."""
import random
from math import sin,cos,pi,sqrt,tau,radians
import timing
from geometry import Batch,empty,anim,mat,glow

def build(root):
    rnd=random.Random(timing.SEED+70)
    unit=rnd.random
    pick=rnd.choice
    metal=mat("Orbiter | sprayed aluminium",(.46,.49,.54),.74,.32)
    enamel=mat("Orbiter | fired quartz",(.76,.74,.68),.22,.38)
    pearl=mat("Orbiter | AZ panels",(.61,.65,.70),.40,.36)
    base=mat("Orbiter | ferrous",(.135,.17,.205),.65,.4)
    steel=mat("Orbiter | chrome",(.385,.425,.49),.87,.235)
    grey=mat("Orbiter | carbon grey",(.071,.091,.112),.41,.49)
    dark=mat("Orbiter | shutter",(.019,.031,.049),.52,.42)
    ochre=mat("Orbiter | gold foil",(.68,.284,.049),.71,.315)
    copper=mat("Orbiter | copper wire",(.53,.15,.055),.7,.35)
    red=mat("Orbiter | hazard",(.84,.072,.017),.36,.36)
    deck=mat("Orbiter | sand jacket",(.49,.443,.33),.35,.46)
    PV=[mat("Orbiter | array "+str(i),(.016+i*.004,.048+i*.01,.126+i*.015),.35,.255) for i in range(4)]
    warm=glow("Orbiter | cabins",(1,.41,.09),5)
    hot=glow("Orbiter | transfer",(1,.71,.315),11)
    blue=glow("Orbiter | contour",(.47,.82,1),10)
    beacon=glow("Orbiter | nav",(1,.023,.002),32)
    mint=glow("Orbiter | port",(.032,1,.54),24)
    paint=(pearl,pearl,enamel,metal)
    optical=(warm,warm,hot,blue)
    wheel=empty("Meridian • wheel bearing",root)
    anim(wheel,'rotation_euler',lambda t:(0.,0.,timing.station_rotation(t)),0,45,24)

    # Per-sector radial coordinate system. d = distance along tangent.
    def p(r,d,z):return (r*ca-d*sa,r*sa+d*ca,z)
    def az(t):
        nonlocal a,ca,sa
        a=t;ca=cos(t);sa=sin(t)
    a=ca=sa=0
    def box(r,d,z,w,l,h,m): b.box(p(r,d,z),(w,l,h),m,a)
    def rod(x,y,r,m,n=8,r2=None): b.pipe(p(*x),p(*y),r,m,n,r2)
    def tr(x,y,w,m,d=None): b.beam(p(*x),p(*y),w,m,d)
    def lip(r,z,h,l,m,y=0):
        b.face([p(r,y-l/2,z-h/2),p(r,y+l/2,z-h/2),p(r,y+l/2,z+h/2),p(r,y-l/2,z+h/2)],m)
    def strip(r,d,z,w,l,m):
        b.face([p(r-w/2,d-l/2,z),p(r+w/2,d-l/2,z),p(r+w/2,d+l/2,z),p(r-w/2,d+l/2,z)],m)
    def arc(r,z,dr,dz,m,n=144):
        # Completely joined annular structure with an open bore.
        for i in range(n):
            u,v=tau*i/n,tau*(i+1)/n
            x=[(R*cos(u),R*sin(u),Z) for R,Z in [(r-dr/2,z-dz/2),(r+dr/2,z-dz/2),(r+dr/2,z+dz/2),(r-dr/2,z+dz/2)]]
            y=[(R*cos(v),R*sin(v),Z) for R,Z in [(r-dr/2,z-dz/2),(r+dr/2,z-dz/2),(r+dr/2,z+dz/2),(r-dr/2,z+dz/2)]]
            for j in range(4):
                k=(j+1)%4
                b.face([x[j],y[j],y[k],x[k]],m)
    b=Batch("Accommodation • external pressure hull",wheel)
    arc(559,0,33,25,grey)
    for z in (-14,14):
        arc(560,z,37,3,metal)
        arc(570,z*1.22,6,3,dark)
        arc(540,z*.66,3,2,steel)
    arc(576,0,3,6,dark)
    for i in range(72):
        az(tau*i/72)
        major=i%12==6
        color=red if major or i%12==7 else pick(paint)
        # Wide stacked belt of shields either side of recessed cabin windows.
        for side in (-1,1):
            for r in (541,578):
                box(r,0,side*9,7,45,9,color)
                box(r,-21,side*9,8,1,9,base)
                box(r,12,side*9,7.25,2,7,metal)
                box(r,0,side*4,5,46,1.4,steel)
            box(554,-1,side*16,16,44,4,pick(paint))
            for j in (-1,1):
                box(554,10*j,side*18.3,14,17,1,pick((metal,pearl,enamel,deck,grey)))
                if unit()<.33:
                    for d in (-5,-3,-1,1,3,5): strip(554,10*j+d,side*18.84,12,1,dark)
            box(579,0,side*16,8,45,3,color)
            box(567,0,side*18.5,2.4,45,2,pick((steel,copper,ochre)))
            box(560,22.7,side*17,40,2.5,5,base)
            box(560,22.7,side*19.8,32,1,1,metal)
            box(550,22.7,side*20,6,1,1,pick(optical))
        # Rim lights outlined with dark plenums even in direct sun.
        for r,face_r in ((579,580.05),(541,539.95)):
            box(r,0,0,2,46,6,dark)
            for j in range(-7,8):
                if unit()>.16:
                    lip(face_r,0,1.55,2.15,warm if unit()<.7 else pick(optical),j*3)
            lip(face_r,-2,.28,42,hot if major else warm)
        box(578,24,0,10,3.7,30,base)
        box(583,24,0,3.3,2.6,22,red if i%4==0 else metal)
        # Pressurized pods and loose service pallets, solar-facing dorsal side.
        if i%3!=2:
            rr=589
            z=pick((-7.,7.))
            rod((rr,-19,z),(rr,19,z),6.75,pick(paint),16)
            for j in (-1,1):
                rod((rr,j*19,z),(rr,j*22.75,z),6.75,steel,16,3.35)
                rod((rr,j*12,z),(rr,j*14,z),7.22,ochre if i%2 else base,16)
                box(rr,12*j,z-6,16,1.25,2,base)
                box(rr+5,12*j,z-6.5,3,1,1.3,pick(optical))
            rod((rr,-24,z),(rr,24,z),2.5,dark)
        for h in (-1,1):
            rr=pick((550,558,575))
            d=pick((-10,10))
            if unit()<.73:
                box(rr,d,21*h,12,17,6,pick((metal,base,grey,ochre)))
                box(rr,d,24*h,10,15,1.2,pick(paint))
                for k in (-4.,4.): box(rr+k,d,24.5*h,1.2,16,1,base)
                if unit()<.6:box(rr,d,h*25.1,5,11,2.2,pick((pearl,grey,ochre)))
            if i%3==0:
                tr((575,21,h*15),(575,21,h*29),.72,metal)
                b.ball(p(575,21,h*29),.91,beacon if i%6 else mint,8,4)
        if major:
            box(548,0,0,24,47,48,base)
            for j in (-1,1):
                box(550,j*10,0,25,14,52,red)
                box(551,j*10,0,19,9,54,deck)
                box(550,j*10,0,15,6,55,grey)
    b.finish()

    b=Batch("Six access galleries • cable stays",wheel)
    for i in range(6):
        az((i+.5)*tau/6)
        rod((49,0,0),(548,0,0),6.8,metal,16)
        for j in range(15):
            r=46+33*j;r1=r+33
            rod((r,0,0),(r+27,0,0),7.3,pearl if j%5 else red,16)
            rod((r,0,0),(r+2,0,0),8,base,12)
            for side in (-1,1):
                tr((r,-12,11*side),(r,12,11*side),1,metal)
                tr((r,12*side,11),(r,12*side,-11),1,metal)
                tr((r,-12*(-1)**j,11*side),(r1,12*(-1)**j,11*side),1,enamel)
                tr((r,12*side,-11*(-1)**j),(r1,12*side,11*(-1)**j),1.2,enamel)
                for k in (-1,1):
                    box(r,12*k,11*side,3,3,3,red if j%5==0 else steel)
                box(r,0,11*side,3,8,1.2,pick(optical))
                if j%5==0:
                    box(r,0,13*side,14,26,5,base)
                    box(r,0,16*side,10,24,2,enamel)
                    box(r,0,17.2*side,4,10,1,hot)
        for side in (-1,1):
            for j in (-1,1):
                tr((46,12*side,11*j),(542,12*side,11*j),1.9,enamel)
                rod((46,9*side,9*j),(542,9*side,9*j),1.06,ochre,6)
            # Braced triangular mountings spread the load across several sectors.
            for j in (-1,1):
                u=(378,side*12,j*11);v=(530,side*103,j*12)
                tr(u,v,2,metal)
                tr((467,12*side,j*11),(477,side*71,j*11),1,steel)
                tr((477,side*71,j*11),(530,side*12,j*11),1,metal)
                tr((45,side*33,j*24),(175,12*side,j*11),3,metal)
            box(531,side*103,0,15,11,31,metal)
        # Two stripes of reflective radiators separated by insulated headers.
        for sign in (-1,1):
            for j in range(6):
                x=188+23*j
                box(x,40*sign,3,21,54,1.4,pearl)
                for d in (-7,-3.5,0,3.5,7):box(x+d,40*sign,3,.47,54,2,base)
                tr((x,12*sign,0),(x,68*sign,3),1.8,metal)
            box(246,67*sign,3,142,2,2,ochre)
            tr((145,12*sign,1),(188,67*sign,3),1.6,steel)
    b.finish()

    b=Batch("Heliotropes • rotary arrays",wheel)
    for i in range(6):
        az((i+.5)*tau/6)
        # Feather the wings towards the light at the end of the shot.
        tilt=max(-.91,min(.91,(-.80*sin(a+.18)+.33166*cos(a+.18))*1.2))
        ct,st=cos(tilt),sin(tilt)
        def pv(x,y,h=0): return p(x,y*ct-st*h,y*st+ct*h)
        def pvbeam(r,d,s,f,width,m):b.beam(pv(r,d),pv(s,f),width,m)
        rod((580,0,0),(630,0,0),7.4,metal,16)
        rod((603,0,0),(611,0,0),9,red,16)
        rod((615,0,0),(875,0,0),2.55,steel,10)
        rod((865,0,0),(880,0,0),4.7,ochre)
        b.ball(p(880,0,0),1.65,beacon,8,6)
        for side in (-1,1):
            tr((580,66*side,0),(619,0,0),2.75,metal)
            pvbeam(608,0,650,72*side,1,steel)
            for j in range(4):
                x=637+59*j
                pvbeam(x-1,0,x-1,106*side,1.6,ochre)
                pvbeam(x+55,0,x+55,106*side,1.6,metal)
                for k in range(4):
                    y0=(6+k*25)*side
                    y1=y0+24*side
                    pvbeam(x,y0,x+54,y0,.82,metal)
                    for m in range(6):
                        u=x+m*9
                        b.face([pv(u,y0),pv(u+8.84,y0),pv(u+8.84,y1),pv(u,y1)],pick(PV))
                    for m in (1,2,3,4,5):
                        pvbeam(x+9*m,y0,x+9*m,y1,.30,deck)
                    for m in (8,16):pvbeam(x,y0+m*side,x+54,y0+m*side,.25,steel)
                pvbeam(x,105*side,x+55,105*side,1,deck)
    b.finish()

    b=Batch("Carousel • despin assembly",wheel)
    arc(43,0,14,41,grey)
    arc(49,0,5,18,base)
    for j in (-1,1):
        arc(45,21*j,18,3,steel)
        arc(38.6,24*j,6.4,1,ochre)
        arc(45,22.6*j,2,.55,warm)
        arc(50,14*j,2.5,2,ochre)
        arc(51,6*j,1.8,2,hot)
    for i in range(36):
        az(i*tau/36)
        box(49,0,0,8,7.2,10,pick(paint))
        for j in (-1,1):
            box(50,0,j*18,6,6,5,pick(paint))
            box(51,0,j*22,4,5,5,pick((grey,base,metal)))
            box(51,0,j*24.7,2,3,.7,red if i%3==0 else pearl)
            if i%3==1:box(51,0,j*25.3,1,2,.6,blue)
        box(53,0,0,2,4,7,dark)
        for z in (-2,0,2):box(54,0,z,.5,3,.8,pick(optical))
        if i%6==3:
            for side in (-1,1):
                tr((42,13*side,26),(54,13*side,12),4,enamel)
                rod((40,14*side,33),(290,11*side,16),1.2,metal)
                rod((54,12*side,-23),(212,12*side,-12),.9,ochre)
            box(43,0,27,10,31,7,metal)
            box(42,0,32,8,28,5,red)
    b.finish()

    b=Batch("Spindle • command and approach",root)
    arc(21,9,26,46,grey,80)
    arc(29,8,12,80,metal,80)
    arc(32,-30,8,4,base,80)
    arc(30,-32,8,2,steel,80)
    arc(30,-33,2,.5,blue)
    arc(26.5,-30,2,1,warm)
    arc(16,-15,16,2,base,80)
    arc(10,-16,2,1,hot,80)
    arc(25,55,21,13,base,80)
    arc(25,55,25,4,dark,80)
    arc(25,49,24,3,pearl,80)
    arc(25,61,24,3,enamel,80)
    for i in range(32):
        az((i+.5)*tau/32)
        box(32,0,-30,6,4,7,pick(paint))
        box(31,0,-34,3,4,1,pick((base,metal,grey)))
        box(31,0,-34.6,1.8,3,.5,warm if i%4 else blue)
        box(27.3,0,-22,1.9,5,12,pick(paint))
        box(26,0,-26,.9,4,3,red)
        rod((26,2.4,-30),(26,2.4,-13),.48,steel)
        box(36,0,39,3,6,16,pick((pearl,enamel,red)))
        box(36,0,44,3.2,6.2,3,base)
        for j in (-2,0,2): lip(37.6,55,1.85,1.55,pick(optical),j)
        tr((35,0,62),(18,0,79),2,pearl)
    # High-gain array and tethers above the axial habitat drums.
    for z,R,L,m in [(81,17,37,grey),(82,19,14,pearl),(106,14,36,metal),
                    (118,15,12,red),(127,10,19,grey),(155,7,44,steel),
                    (183,9,18,pearl),(212,5,43,base),(231,8,9,ochre)]:
        arc((R+4.)/2,z,R-4.,L,m,48)
    for i in range(8):
        az(i*tau/8)
        tr((34,0,62),(16,0,119),3,metal)
        tr((27,0,68),(8,0,190),1.45,pearl)
        rod((28,0,69),(28,0,107),3,pearl)
        rod((28,0,79),(28,0,86),3.25,ochre)
        tr((28,0,92),(15,0,92),3.6,base)
        rod((29,0,106),(29,0,122),.53,steel)
        b.ball(p(29,0,122),.86,beacon,8,4)
        if i%2==1:
            rod((5,0,135),(43,0,135),1.5,base)
            rod((43,0,135),(43,0,143),3,steel)
            rod((43,0,143),(43,0,151),3,enamel,16,12)
            rod((43,0,150),(43,0,151.4),11.5,grey,16)
            rod((43,0,151),(43,0,160),.62,grey)
            for y in (-10,10):tr((43,y,151),(43,0,160),.31,metal)
            b.ball(p(43,0,160),1.28,ochre,8,4)
        rod((7,0,183),(7,0,251+i*2),.71,steel)
        b.ball(p(7,0,251+i*2),.98,beacon,8,4)
    b.finish()

    # Independently articulated receivers. Forward and aft slots preserve sight
    # down the channel and allow the lower engines to clear the fixed collar.
    for j in (-1,1):
        az(j*pi/2)
        b=Batch("Capture • fixed rails",root)
        box(31,0,-37,11,18,11,grey)
        for side in (-1,1):
            box(32,side*7,-39,10,4,16,metal)
            box(32,side*7,-47,11,5,3,red)
            tr((42,side*7,-39),(33,side*7,-30),3,base)
            box(38,side*7,-40,9,4,6,base)
            box(37,side*8,-44,7,3,2,blue)
        b.finish()
        jaw=empty("Clamp • linear actuator",root)
        anim(jaw,'location',lambda t:(0,j*14.2*(1-timing.smooth(39.43,40.01,t)),0.),39.3,40.2,1)
        b=Batch("Capture • fork",jaw)
        box(13,0,-40.45,5,12,9,red)
        box(10.5,0,-40.45,1.4,7,6,grey)
        box(15,0,-45,4,11,1,metal)
        for side in (-1,1):
            rod((13,side*4,-40.45),(32,side*4,-40.45),1.63,steel,12)
            rod((14,side*4,-40.45),(19,side*4,-40.45),2,ochre,12)
            box(13,side*6,-40.45,4,.6,6,base)
            box(13,side*6.5,-40.45,3,.45,2,hot)
        b.finish()
