"""Deterministic reef layouts. Coordinates are in metres, Y is up."""
from math import cos, sin, pi
import random
import numpy as np

def garden(act):
    rng=random.Random(1034+act)
    R, pick=rng.uniform,rng.choice
    rocks, twigs, fronds=[],[],[]
    def rock(x,y,z,r,h,b,c,kind=0):
        rocks.append((x,y,z,kind,r,h,b,R(0,64),*c,1))
    def stem(p,q,r,s,c,k,glow,wiggle=0,light=0):
        (twigs if k==0 else fronds).append((*p,r,*q,s,*c,glow,k,R(0,70),wiggle,light))
    def fan(x,y,z,size):
        c=pick([(1,.094,.043),(.96,.25,.052),(.84,.046,.16),(.9,.44,.09),(.94,.36,.32)]) if not act else pick([(.08,.83,.77),(.39,.18,.99),(1,.26,.054)])
        theta=R(-1.1,1.1)
        def fork(p,a,l,w,n):
            angle=theta+R(-.35,.35)
            X,Y,Z=p
            q=X+l*sin(a)*cos(angle), Y+l*cos(a), Z+l*sin(a)*sin(angle)+l*R(-.21,.21)
            stem(p,q,w,w*.71,c,0,1.4 if not act else 2.,size,(1.-n/7.)**3)
            if n:
                fork(q,a*.81+R(-.32,.32),l*R(.65,.98),w*.82,n-1)
                fork(q,a+pick([-1,1])*R(.48,1.18),l*R(.55,.92),w*.76,n-1)
        for i in range(4):
            fork((x,y,z),(i-1.5)*.53+R(-.15,.15),size*R(.23,.37),size*.029,6)
    def cluster(x,y,z,s,kind):
        if kind==1:
            c=pick([(1,.23,.101),(.98,.37,.22),(.092,.82,.61),(.99,.65,.07)])
            rock(x,y+.045*s,z,s*.44,s*.34,s*.42,c,1)
            for i in range(85):
                a,r=R(0,6.28),s*R(.03,.4)
                dx,dz=r*cos(a),r*sin(a)
                stem((x+dx*.65,y+.11*s,z+dz*.65),(x+dx*1.5,y+(.81-r/s)*s*R(.82,1.18),z+dz*1.5),
                     s*.037,s*.022,c,1,1.27)
        elif kind==2:
            c=pick([(.012,.8,.55),(.046,.61,1),(.08,.98,.82),(.75,.56,.09)])
            for i in range(12):
                dx,dz=R(-.22,.22)*s,R(-.16,.16)*s
                stem((x+dx*.29,y,z+dz*.29),(x+dx,y+s*R(.36,1.25),z+dz),s*R(.022,.051),s*.024,c,2,2.6)
        else:
            c=pick([(.04,1.,.82),(.021,.76,1.),(.11,1.,.54)]) if act else pick([(.96,.24,.081),(.88,.52,.12),(.68,.13,.42)])
            for i in range(11):
                a,r=R(0,6.28),R(.02,.36)*s
                dx,dz=r*cos(a),r*sin(a)
                w=R(.043,.107)*s
                stem((x+dx*.53,y,z+dz*.53),(x+dx,y+s*R(.41,1.18),z+dz),w,w*1.12,c,3,4.3 if act else .71)
    def shelf(x,top,z,r,detail=1):
        h=(top+3.6)*.55
        rock(x,top-h*.91,z,r,h,r*R(.82,1.32),(.14,.205,.19))
        if not detail:return
        for j in range(int(8*r)):
            a=R(0,2*pi)
            xx,zz=x+.79*r*cos(a), z+.79*r*sin(a)
            yy=top-R(.16,3.25)
            s=R(.26,.76)*min(1.5,r)
            if rng.random()<.56:
                col=pick([(.91,.28,.121),(.81,.45,.16),(.63,.15,.25),(.55,.31,.16)]) if not act else (.035,.34,.33)
                for i in range(rng.randint(2,5)):
                    rock(xx,yy+i*s*.17,zz,s,s*.105,s*.89,col,2)
                    s*=R(.68,1.03)
            else:
                rock(xx,yy,zz,s,s*.62,s*.95,(.18,.22,.19))
                if zz<10:cluster(xx,yy+s*.38,zz,R(.48,.98),3 if act else 1)
        for i in range(int(r*(10 if not act else 6))):
            a,rad=R(0,6.28),R(.1,.83)*r
            xx,zz=x+rad*cos(a),z+rad*sin(a)
            yy=top-R(.04,.23)
            s=R(.37,1.12)*min(1.3,r*.8)
            j=rng.random()
            if act:
                if j<.32: cluster(xx,yy,zz,s*R(1.6,4.6),2)
                elif j<.8:cluster(xx,yy,zz,s*1.35,3)
                else:fan(xx,yy,zz,s*1.4)
            elif j<.27:fan(xx,yy,zz,s*1.47)
            elif j<.46:cluster(xx,yy,zz,s,1)
            elif j<.66:cluster(xx,yy,zz,s*.94,3)
            else:
                col=pick([(.92,.57,.16),(.16,.62,.46),(.56,.78,.21),(.78,.27,.19)])
                rock(xx,yy,zz,s,s*R(.52,.94),s*.91,col,1)
    if act==0:
        for x,y,z,r in [(-4.8,4.1,2.7,2.45),(5.3,3.25,2.9,2.74),(-3.6,1.35,.18,2.17),(3.42,.34,.1,1.95),
                (-3.27,1.67,5.5,1.76),(3.74,1.38,5.99,1.92),(-6.6,5.1,8.,2.78),(7.4,5.45,9.7,2.94),
                (-2.26,-.49,3.2,1.41),(1.93,-.9,5.8,1.32),(-3.2,1.,11,2.45),(4.88,2.6,13.1,3.15),
                (-5.6,3.45,14.,2.38),(-9.5,6.1,17.5,4.92),(10.9,6.2,19,4.3)]:
            shelf(x,y,z,r)
        for i in range(40):shelf(pick([-1,1])*R(2.,23.),R(-1.,7.),R(18.,39.),R(1.6,5.),0)
    else:
        for x,y,z,r in [(-6,3.1,-1,2.8),(-3.5,.54,-3.6,2.3),(5.3,1.9,-2.1,2.33),(1.7,-.33,-4.4,2.27),
                         (-.5,1.38,1.2,2.87),(3.,.19,3.5,2.),(-7.8,5.,5.3,2.22),(8.2,5.7,5.17,2.8),
                         (9.,.36,-3.,2.7),(-8.3,.34,-5.,2.2),(4.5,3.1,9.,2.3),(-4.1,2.7,9.6,2.51)]:
            shelf(x,y,z,r)
        for i in range(42):
            x=pick([-1,1])*R(5.,24.)
            shelf(x,R(4.,14.),R(11.,31.),R(1.,3.65),0)
    return [np.array(a,'f4') for a in (rocks,twigs,fronds)]
