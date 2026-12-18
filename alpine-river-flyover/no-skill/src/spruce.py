"""Build four botanical masks from stems, whorls, shoots and drooping sprays."""
import numpy as np
from PIL import Image, ImageDraw
from math import sin, cos, pi
from random import Random

def atlas():
    rng=Random(514)
    w,h=256,512
    im=Image.new('LA',(w*4,h))
    brush=ImageDraw.Draw(im)
    R=rng.uniform
    for species in range(4):
        ox=(species+.5)*w
        def twig(x,y,u,v,V,width):
            brush.line((ox+x,y,ox+u,v),fill=(int(255*max(0,min(1,V))),255),width=width)
        def shoot(y,k,r,ang):
            # A radial bough with decurrent, slightly upturned tips.
            side=cos(ang)
            z=sin(ang)
            bright=R(.35,.61)+.15*z+.114*y/h
            bend=R(.11,.49)
            sx=0; sy=y
            for j in range(1,19):
                a=j/18
                x=side*r*a
                yy=y+r*((a*a*.72-a)*bend-.071*a)
                twig(sx,sy,x,yy,.53*bright,2 if j<11 else 1)
                sx,sy=x,yy
                for sign in (-1,1):
                    ln=(1.36-a)*r*R(.12,.32)
                    yaw=ang+sign*R(.6,1.31)
                    dx=ln*cos(yaw)
                    dy=-R(.06,.62)*ln
                    tint=bright*R(.75,1.4)
                    twig(x,yy,x+dx,yy+dy,tint,2)
                    for _ in range(5):
                        d=R(.11,1.)
                        xn=x+d*dx;yn=yy+d*dy
                        twig(xn,yn,xn+R(-4,4),yn+R(-6,3),tint*R(.53,1.65),R(0,1)>.4 and 2 or 1)
        start=R(40.,114.)
        for j in range(18):
            twig(0,j*28,0,28*(j+1),.34,1+int(8*(1-j/18)))
        branches=[]
        for i in range(30):
            u=i/30
            y=start+(h-12-start)*u
            length=(93-7*species)*(1-u)**(.71+R(-.08,.08))
            for j in range(7):
                ang=(j+R(-.2,.2))*2*pi/7+i*2.41
                branches.append((sin(ang),y+R(-6,5),u,length*R(.67,1.18),ang))
        for _,y,k,r,ang in sorted(branches):
            shoot(y,k,r,ang)
    return im
if __name__=='__main__':atlas().save('work/firs.png')
