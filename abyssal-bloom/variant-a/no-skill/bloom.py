from random import Random
import numpy as np

def swarm(act):
    rng=Random(509)
    R=rng.uniform
    cyan=(.022,.86,1.)
    pink=(1.,.078,.513)
    gold=(1.,.49,.052)
    lilac=(.41,.18,1.)
    bells=[]
    def jelly(x,y,z,r,c,tilt,phase,strength=1.):
        bells.append((x,y,z,r,phase,tilt,R(2.26,3.25),R(.24,.44),*c,strength))
    if act==1:
        jelly(-.04,-.22,.47,1.02,cyan,-.18,3.4)
        jelly(-2.52,.58,1.24,.754,pink,.31,1.1)
        jelly(3.29,.27,2.1,.705,gold,-.21,2.3)
        jelly(2.55,2.64,3.21,.653,lilac,.22,5.)
        jelly(-1.85,-1.99,1.05,.62,gold,-.31,.41)
        jelly(-4.5,-.91,2.2,.62,cyan,.37,.53)
        jelly(3.1,-2.27,1.47,.92,pink,.24,1.18)
        jelly(-1.72,2.69,3.8,.49,cyan,-.09,2.28)
        for i in range(55):
            z=R(5.,27.)
            x=R(-.92,.92)*(z+4.)
            y=R(-.6,.65)*(z+4.)
            if abs(x)<(z+4.)*.24 and abs(y)<(z+4.)*.24:continue
            jelly(x,y,z,R(.37,1.21),rng.choice([cyan,pink,gold,lilac,cyan]),R(-.48,.48),R(0.,6.28),R(.29,.76))
    else:
        jelly(-1.68,6.82,-.1,.98,cyan,-.21,1.32,1.29)
        jelly(1.53,7.51,1.31,.78,cyan,.25,2.3,1.13)
        jelly(.44,6.02,3.25,.55,cyan,-.11,4.,1.26)
        for i in range(12):
            x,y,z=R(-9.,9.),R(4.2,10.2),R(1.2,14.)
            jelly(x,y,z,R(.39,.98),rng.choice([cyan,cyan,cyan,lilac]),R(-.37,.37),R(0.,6.28),R(.52,1.32))
    return np.array(sorted(bells,key=lambda a:-a[2]),'f4')
