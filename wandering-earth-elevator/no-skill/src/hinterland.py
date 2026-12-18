"""Second scale of port construction. Containers, ferries and the breakwater railway."""
from geometry import *
from random import Random

def build(root):
    rnd=Random(SEED+199)
    b=Batch('Inshore • container terminal',root)
    concrete=mat('Calcite',(.33,.328,.29),.08,.73)
    black=mat('Basalt',(.035,.049,.05),.14,.67)
    steel=mat('Stormwater',(.417,.44,.408),.54,.47)
    oxide=mat('Bauxite',(.55,.144,.045),.18,.54)
    roof=mat('Ceramic',(.76,.714,.585),.18,.43)
    azure=mat('Ultramarine',(.038,.106,.183),.56,.39)
    foam=mat('Wake',(.273,.514,.524),0,.56,0)
    # Piles reach below the lowest point of the water bed here
    b.box((905,63,10),(968,28,7),concrete)
    b.box((905,63,13.58),(968,25,1.2),black)
    for x in range(458,1310,45):
        for y in (52,75):
            b.pipe((x,y,-125),(x,y,9),4.15,concrete)
    for y in [53,72,62]:b.box((905,y,14.41),(968,.83,.22),roof)
    for i in range(30):
        x=rnd.uniform(490,1100);y=rnd.choice([57,68])
        b.box((x,y,16),(12,3.1,3.5),rnd.choice((steel,azure,oxide,roof)))
    for s in [-1,1]:
        for k in range(3):
            y0=570+275*k
            x0=s*415
            b.box((x0,y0,-23),(148,278,67),concrete)
            b.box((x0,y0,10.67),(141,270,1.4),black)
            for row in range(5):
                x=x0-58+29*row
                b.box((x,y0,11.53),(16,258,.2),steel)
                for j in range(19):
                    h=rnd.choice([4,5,6,9,10,12,16])
                    b.box((x,y0-119+j*13,11.75+h/2),(15,11.5,h),rnd.choice([azure,steel,roof,oxide]))
            if k==1:
                b.box((x0,y0+32,23),(141,69,25),steel)
                for i in range(8):
                    b.box((x0-62+i*17.5,y0+32,36),(16,70,4),roof)
        # Long armoured sea wall
        for j in range(60):
            x=s*(472-j*4.75);y=1280+j*6
            b.box((x,y,-14),(14,19,37),concrete,.64*s)
            b.box((x+8*s,y,1),(13,13,9),black,rnd.random())
    for x,y,a in [(36,1100,1.24),(-820,640,1.8),(-480,-816,1.32),(-1690,1700,2.45),(-100,560,1.39)]:
        def pos(dx,dy,z):return x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a),z
        b.box(pos(0,0,1),(115,24,10),oxide,a)
        b.box(pos(0,0,6),(116,23,3),black,a)
        b.box(pos(-37,0,14),(23,18,19),roof,a)
        b.box(pos(-37,0,23),(23,23,4),steel,a)
        b.box(pos(-37,0,25),(24,24,1),roof,a)
        for j in range(6):
            b.box(pos(-16+j*12,0,11),(11,20,9),rnd.choice([azure,steel,oxide]),a)
        for s in [-1,1]:
            for j in range(32):
                u=j*7
                b.box(pos(-39-u,s*(14+u*.195+1.7*sin(j*3.4)),.12),(11,rnd.uniform(.45,4.2)*(1+u/130),.14),foam,a-s*.198)
    b.finish()
