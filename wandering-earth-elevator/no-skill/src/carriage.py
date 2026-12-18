"""Meridian 07, local hardware, ignition and trim burns."""
from math import pi,cos,sin,radians,sqrt
import random
import bpy
from geometry import Batch,empty,anim,mat,glow
from materials import new
import timing as T

def build():
    rng=random.Random(T.SEED+7)
    hull=mat('07 porcelain',(.73,.695,.586),.23,.4,1,edge=.014)
    white=mat('07 glaze',(.89,.845,.75),.16,.36,1)
    tan=mat('07 insulation',(.46,.429,.34),.4,.5,1)
    orange=mat('07 tangerine',(.92,.114,.017),.2,.38,1)
    red=mat('07 red oxide',(.5,.042,.009),.32,.46,1)
    black=mat('07 carbon',(.023,.019,.031),.24,.5)
    iron=mat('07 iridium',(.056,.077,.089),.77,.32)
    steel=mat('07 stainless',(.31,.345,.361),.8,.29)
    copper=mat('07 ablation',(.27,.116,.06),.7,.37)
    glass=mat('07 canopy',(.009,.033,.054),.64,.13,0)
    coat=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    coat.inputs['Coat Weight'].default_value=.52
    coat.inputs['Coat Roughness'].default_value=.079
    warm=glow('07 | glazed lounge',(.88,.439,.153),1.69)
    shadow=glow('07 | glazed shade',(.13,.105,.075),1.05)
    blue=glow('07 arc',(.32,.76,1),9)
    gold=glow('07 sodium',(1,.51,.155),7)
    signal=glow('07 warning',(1,.018,.003),16)
    body=empty('07 | cable ascent vehicle')
    f=Batch('07 | forward armor',body)
    b=Batch('07 | flight hardware',body)
    def band(x,y,r,z,R,Z,M,n=64,off=0,batch=None):
        def tube(j,t,d):
            a=off+j*2*pi/n
            return x+t*cos(a),y+t*sin(a),d
        for j in range(n):
            (batch or b).face([tube(j,r,z),tube(j+1,r,z),tube(j+1,R,Z),tube(j,R,Z)],M)
    def axis(a):
        c,s=cos(a),sin(a)
        def pt(r,v,z):return (r*c-v*s,r*s+v*c,z)
        def box(r,v,z,d,w,h,M,batch=None):
            (batch or b).box(pt(r,v,z),(d,w,h),M,a)
        def pipe(A,B,t,M,n=8,r2=None):
            b.pipe(pt(*A),pt(*B),t,M,n=n,r2=r2)
        def beam(A,B,t,M,D=None):b.beam(pt(*A),pt(*B),t,M,D)
        return pt,box,pipe,beam

    # Core annular vessel with a continuous cable passage.
    stations=[(-28,3.6,iron),(-26,4.8,steel),(-25,4.8,black),(-24,5.3,iron),(-21,5.3,steel),
              (-18,7.6,black),(-15,8.8,iron),(-12,9.1,black),(9,9.1,iron),(12,9.4,black),
              (18.6,9.4,iron),(19,9.55,hull),(21.8,8.4,iron),(22,8.4,black),(23,7,iron),
              (24.5,6.7,hull),(26,5,black),(28,4.75,steel),(29,4.8,iron),(30,3.5,black)]
    for (z,r,M),(Z,R,_) in zip(stations,stations[1:]):
        band(0,0,r,z,R,Z,M)
    band(0,0,3.5,30,3.6,-28,black)
    for z,r,h,M in [(-25,4.93,.42,steel),(-23,5.52,.21,copper),(-18,7.77,.16,steel),
                    (-14.5,9,.35,steel),(-12,9.63,.5,iron),(-11.2,9.8,.17,steel),
                    (9.8,9.7,.22,steel),(11.4,9.85,.3,tan),(12,9.97,.13,iron),
                    (15.1,9.67,.28,steel),(15.5,9.63,.14,iron),(18.6,9.78,.3,tan),
                    (22,8.48,.13,steel),(23.7,7.04,.14,steel),(27.6,5,.13,orange),
                    (28.6,5.01,.26,iron),(29.2,4.78,.12,steel)]:
        b.ring((0,0,z),r,h,M)
    # Integrate rail travel with a shutter-safe cap above 4 revolutions/s.
    # The rail contact is at 2.70 m radius. Wheel radius is 1.10 m.
    first=11*T.FPS
    angles=[0.]
    for frame in range(first,41*T.FPS):
        dx=T.altitude((frame+1)/T.FPS)-T.altitude(frame/T.FPS)
        angles.append(angles[-1]-min(dx/1.10,8*pi/T.FPS))
    # Paired guide rollers and sprung cantilevers at both ends
    for i in range(8):
        a=i*pi/4
        pt,box,pipe,beam=axis(a)
        for s in (-1,1):
            z=30.92 if s==1 else -29
            for v in [-.94,.94]:
                beam((4.4,v,z-4.75*s),(3.74,v,z),.32,steel)
                beam((5.54,v,z-6*s),(4,v,z-.2*s),.28,iron)
                beam((3.8,v,z),(5.05,v,z),.28,iron)
                pipe((3.8,v-.14,z),(3.8,v+.14,z),.4,iron,16)
            pipe((3.8,-1.05,z),(3.8,1.05,z),.22,tan,16)
            wheel=Batch('07 | guide bogie',body)
            for v in (-.41,.41):
                wheel.pipe((0,v-.31,0),(0,v+.31,0),1.078,black,32)
                wheel.pipe((0,v-.176,0),(0,v+.176,0),1.10,steel,32)
                wheel.box((1.075,v,0),(.056,.595,.226),orange)
                wheel.box((-1.075,v,0),(.056,.595,.163),white)
                for az in range(6):
                    ang=az*pi/3
                    dx=.761*cos(ang)
                    dz=.761*sin(ang)
                    wheel.pipe((dx,v-.334,dz),(dx,v+.334,dz),.097,steel)
            roll=wheel.finish()
            roll.location=pt(3.8,0,z)
            anim(roll,'rotation_euler',lambda t:(0,angles[round(t*T.FPS)-first],a),11,41,1)
            box(5.078,0,z,.304,2.23,.85,hull,f)
            box(5.247,0,z,.064,1.8,.36,black)
            box(5.29,0,z,.065,1.47,.12,blue if i%2==0 else orange)
            for v in [-.72,.72]:
                pipe((4.34,v,z+s*.74),(4.34,v,z-s*2.46),.103,orange)
                pipe((4.34,v,z+s*.74),(3.73,v,z+s*.74),.103,steel)
        for z in [-23,26]:
            box(5.05,0,z,.88,2.62,1.84,iron,f)
            for j in range(6): box(5.56,0,z-.62+j*.24,.18,2.08,.094,steel)
    # Observatory, two tiers of segmented glass and warm station windows
    for i in range(32):
        pt,box,pipe,beam=axis((i+.5)*pi/16)
        for z in (13.57,16.94):
            box(9.56,0,z,.38,1.85,2.75,black)
            # Individually shimmed panes, with proud mullions and louvered light wells.
            tilt=rng.uniform(-.019,.019)
            yaw=rng.uniform(-.012,.012)
            b.box(pt(9.794,0,z),(.069,1.728,2.22),glass,(0,tilt,(i+.5)*pi/16+yaw))
            box(9.882,0,z,.17,.064,2.233,iron)
            box(9.78,-.886,z,.21,.105,2.84,steel if i%4==0 else iron)
            box(9.91,0,z+1.26,.62,1.98,.235,hull,f)
            box(9.81,0,z-1.235,.51,1.9,.22,iron)
            if rng.random()<.88:
                tint=rng.choice((warm,warm,warm,shadow))
                for v in (-.443,.443):
                    box(9.84,v,z+.384,.069,.746,.645,tint)
                    box(9.89,v,z+.661,.062,.731,.086,blue if i%7==0 else gold)
                    if i%5==0:
                        box(9.89,v,z+.324,.062,.74,.082,iron)
            if i%4==1:
                box(9.89,0,z,.67,1.86,3,hull,f)
                box(10.23,0,z,.084,1.53,1.42,iron)
                for q in range(7):box(10.31,0,z-.54+q*.18,.13,1.426,.087,steel)
        beam((9.49,0,19.1),(8.34,0,21.65),.14,tan)
        if i%4==0:
            beam((9.63,0,18.58),(8.3,0,22.06),.52,orange,1.21)
            box(8.56,0,21.98,.96,1.19,.41,iron)
            box(8.62,0,22.21,.65,.69,.16,signal)
    # Main armored payload bays, 8 facets, split stencil fleet numbers
    for i in range(8):
        a=i*pi/4
        pt,box,pipe,beam=axis(a)
        box(9.08,0,-.22,1.06,7.597,19.94,iron,f)
        for z,h in ((-8.93,2.31),(-3.58,8.192),(4.89,8.6)):
            box(9.828,0,z,.598,7.37,h,hull if i%2==0 else tan,f)
        for z in [-10.45,9.48]:
            box(9.795,0,z,.78,7.67,.46,iron,f)
            box(9.945,0,z+.24,.52,7.19,.127,steel)
            for v in (-2.86,-2.25,2.25,2.86):
                box(10.186,v,z,.275,.32,.49,tan)
        if i%2==0:
            for v,w in [(-3.26,.305),(-2.533,.816)]:
                for z,h in ((-8.93,2.27),(-3.58,8.192),(4.89,8.56)):
                    box(10.129,v,z,.018,w,h,orange)
            # Stencil, perspective independent; cut diagonals leave white ties
            def digit(points):
                b.face([pt(10.151,x,z+1.27) for x,z in points],black)
            for s in (-1,1):
                for k in (-1,1):
                    digit([(-.566+s*x,2.577+k*z) for x,z in ((.06,2.57),(.752,2.57),(1.219,2.102),(1.219,.071),(.534,.071),(.534,1.726),(.345,1.935),(.06,1.935))])
            digit([(1.018,5.148),(3.408,5.148),(3.408,4.48),(2.756,4.48),(2.756,4.504),(1.018,4.504)])
            digit([(2.659,4.375),(3.414,4.375),(2.028,0),(1.238,0)])
            for v in (-1.59,-1.31,-1.03,-.75,-.47,-.19,.98,1.26,1.54,1.82,2.1):
                box(10.151,v,7.38,.023,.195,.18,iron)
            for v in (-1.33,2.96):
                box(10.15,v,-3.43,.13,.322,.306,steel)
                box(10.231,v,-3.43,.04,.222,.14,black)
            box(10.182,.77,-3.3,.154,3.47,5.1,iron,f)
            box(10.28,.77,-3.3,.106,3.094,4.828,white,f)
            pipe((10.296,.77,-2.66),(10.41,.77,-2.66),1.04,iron,24)
            pipe((10.41,.77,-2.66),(10.485,.77,-2.66),.877,steel,24)
            pipe((10.485,.77,-2.66),(10.515,.77,-2.66),.735,glass,24)
            for q in range(3):box(10.36,.77,-4.364-q*.19,.088,1.6,.087,iron)
            box(10.223,0,-8.942,.265,6.96,1.84,iron,f)
            for q in range(-10,11):box(10.39,q*.298,-8.952,.225,.1,1.587,steel)
        else:
            box(10.35,0,.18,.642,5.234,18.19,black,f)
            for v in (-1,1):
                for q in range(3):
                    y=v*(1.23+.64*q)
                    pipe((10.799,y,-10),(10.799,y,10.56),.204 if q else .347,(copper,steel,iron)[q],12)
                    for z in (-6.55,.43,6.77):
                        pipe((10.799,y,z-.27),(10.799,y,z+.27),.37 if q else .439,steel,12)
                beam((10.09,v*2.934,-9.4),(10.09,v*2.934,9.34),.49,white)
            for z in [-8,-4,0,4,8]:
                box(11.12,0,z,.816,1.838,3.875,orange,f)
                box(11.541,0,z+1.21,.038,1.76,.184,red)
                box(11.556,0,z-1.14,.05,1.14,.429,iron)
                box(11.594,0,z-1.14,.046,.8,.136,blue)
        # Recessed corner spine and retaining bands
        pt,box,pipe,beam=axis(a+pi/8)
        box(10.293,0,-.41,1.31,.695,20.65,iron)
        for z in [-10,-6.58,.51,6.84,9.49]:
            box(10.988,0,z,.517,1.043,.633,steel,f)
            box(11.252,0,z,.07,.45,.19,black)
        for z in [-8.28,-3.085,3.655,8.114]:
            box(11.022,0,z,.178,.27,1.465,blue if z>8 else tan)
    # Outrigger thrust frames, propellant jackets and regeneratively cooled bells.
    plumes=[fire_shader('07 | combustion', (1,.686,.214),17),
            fire_shader('07 | expansion', (.11,.486,1),4.35),
            fire_shader('07 | boundary',(1,.231,.04),1.41),
            fire_shader('07 | compression',(1,.792,.44),8.1),
            fire_shader('07 | trim',(.34,.72,1),4.6)]
    oxide,liner=bell_shaders()
    for i in range(4):
        a=pi*(-.25+i*.5)
        pt,box,pipe,beam=axis(a)
        x,y,_=pt(15,0,0)
        def engine(r,z,h,M,R=None):
            b.pipe((x,y,z-h/2),(x,y,z+h/2),r,M,n=40,r2=R)
        for v in (-1,1):
            beam((8.51,2.73*v,1),(14.57,2.73*v,-10.9),1.34,iron)
            beam((9.02,2.73*v,.58),(14.96,2.73*v,-10.42),.69,tan)
            beam((7,2.73*v,-11.53),(15,2.73*v,-11.53),1.73,iron)
            beam((5.6,2.19*v,-18.73),(15,2.19*v,-18.73),1.3,steel)
            beam((6.6,2.19*v,-18.73),(14,2.19*v,-11.53),.91,iron)
            pipe((8,2.89*v,-4.51),(14.02,2.89*v,-11.49),.313,copper)
        for z,r,h,M,R in [(-8,3.69,4.2,hull,1.18),(-6.1,1.4,.53,iron,1.1),
                           (-11,3.76,2.07,iron,None),(-16,3.69,8,black,None),
                           (-20.48,3.75,1.07,tan,3.98),(-22,2.63,2.34,iron,3.61),
                           (-23.54,2.249,1.68,copper,None),(-24.97,1.697,1.25,iron,2.34)]:
            engine(r,z,h,M,R)
        for k in range(12):
            aa=a+pi*k/6
            def at(d,z):return x+d*cos(aa),y+d*sin(aa),z
            for z,h,M in [(-13.23,3.17,hull),(-15.76,1.69,orange),(-18.27,2.964,hull)]:
                f.box(at(3.69,z),(.54,1.848,h),M,aa)
            if k%3==1:
                b.box(at(3.978,-13.26),(.062,1.08,1.47),steel,aa)
                b.box(at(4.01,-13.26),(.062,.961,1.311),white,aa)
                for z in [-12.97,-13.21,-13.45]:
                    b.box(at(4.05,z),(.059,.658,.108),iron,aa)
            if k%3:
                b.box(at(3.978,-17.98),(.051,1.841,.11),tan,aa)
                b.box(at(3.978,-19.23),(.059,1.839,.148),iron,aa)
                b.box(at(3.983,-19.49),(.055,1.839,.053),red,aa)
                if k%3==2:
                    b.box(at(3.99,-18.609),(.067,.946,.538),iron,aa)
                    b.box(at(4.029,-18.609),(.058,.54,.13),orange,aa)
            if k%3==0:
                b.box(at(3.984,-15.77),(.21,.671,8.18),iron,aa)
                b.pipe(at(4.143,-19.88),at(4.143,-11.85),.161,steel)
                b.box(at(4.195,-12.53),(.36,.899,1.94),iron,aa)
                b.box(at(4.396,-12.53),(.096,.32,1.24),blue,aa)
            b.pipe(at(3.432,-20.59),at(2.23,-24.71),.17,steel)
            b.pipe(at(2.23,-24.71),at(1.824,-25.41),.17,iron)
            b.beam(at(3.707,-10.09),at(1.205,-5.85),.179,steel)
        for z,r,tube,M in [(-10.23,3.67,.305,steel),(-11.16,3.78,.249,iron),(-20,3.97,.177,steel),
                           (-21.16,3.41,.112,iron),(-22.83,2.81,.282,copper),(-24.31,2.32,.266,steel),
                           (-25.77,1.92,.235,iron),(-27.33,2.88,.114,iron),(-29.7,3.54,.113,black),
                           (-31.93,3.83,.114,liner)]:
            b.ring((x,y,z),r,tube,M,n=40)
        profile=[(1.64,-25.31,iron),(2.09,-26.22,oxide),(2.85,-27.33,oxide),
                 (3.28,-28.49,oxide),(3.57,-29.69,oxide),(3.76,-31.29,oxide),(3.81,-32,copper),
                 (3.62,-32,liner),(3.19,-28.81,liner),(1.42,-25.4,liner)]
        for (r,z,M),(R,Z,_) in zip(profile,profile[1:]):band(x,y,r,z,R,Z,M,40)
        for q in range(32):
            aa=a+pi*q/16
            for r,z,R,Z in [(2.1,-26.28,2.89,-27.34),(2.89,-27.34,3.32,-28.5),(3.32,-28.5,3.59,-29.7),(3.59,-29.7,3.82,-32)]:
                b.pipe(at(r,z),at(R,Z),.046,iron if Z<-29 else copper,5)

        parent=empty('07 | chamber %d'%i,body,(x,y,-31.84))
        p=Batch('07 | nozzle flow',parent)
        def jet(shape,M):
            for (r,z),(R,Z) in zip(shape,shape[1:]):
                band(0,0,R,-Z,r,-z,M,n=22,batch=p)
        jet([(2.78,0),(2.264,2.4),(.22,8.5)],plumes[0])
        jet([(3.47,0),(3.42,4.5),(2.54,9.2),(3.05,14.1),(1.97,20),(2.23,24),(.045,49)],plumes[1])
        for q in range(4):
            z=6+q*8.56
            jet([(.12,z),(1.8-.269*q,z+3.98),(.043,z+8.43)],plumes[3])
        inner=p.finish()
        p=Batch('07 | turbulent envelope',parent)
        jet([(3.58,0),(4.53,5),(5.47,15),(6.9,32),(8.21,79)],plumes[2])
        outer=p.finish()
        def thrust(t):return max(.00001,T.engine_throttle(t,i))
        def pulse(t):return 1+.047*sin(56*t+5*i)+.055*sin(33*t+i)
        def vacuum(t):return 1-T.atmosphere(t)[0]
        anim(parent,'scale',lambda t:(sqrt(thrust(t)),)*2+(thrust(t)*pulse(t),),10,32.55,1)
        for obj,spread,dz in [(outer,1.48,1.),(inner,.66,-.28)]:
            obj.shape_key_add(name='Ambient')
            space=obj.shape_key_add(name='Vacuum')
            for v in space.data:
                scale=1+spread*T.smooth(0,27,-v.co.z)
                v.co.x*=scale
                v.co.y*=scale
                v.co.z*=1+dz
            anim(space,'value',vacuum,12,32.5,4)
        lamp=bpy.data.lights.new('07 | reflected flame','POINT')
        lamp.color=(1,.419,.156)
        lamp.shadow_soft_size=3.67
        lamp_obj=bpy.data.objects.new(lamp.name,lamp)
        bpy.context.scene.collection.objects.link(lamp_obj)
        lamp_obj.parent=body
        lamp_obj.location=(x,y,-34.2)
        anim(lamp,'energy',lambda t:49000*thrust(t)*pulse(t),10,32.55,1)

    # Paired nitrogen ports. Alternating opposed nozzles maintain roll.
    for k in range(8):
        a=pi/4*k+pi/8
        pt,box,pipe,beam=axis(a)
        z=9.42
        box(10.6,0,z,1.77,2.247,1.69,iron,f)
        box(11.41,0,z,.41,2.339,1.47,white,f)
        for s in [-1,1]:
            pipe((11.54,s*.53,z),(12.46,s*.53,z),.25,iron,16,.485)
            pipe((12.46,s*.53,z),(12.49,s*.53,z),.446,black,16)
        root=empty('07 | roll trim',body,pt(12.46,0,z))
        root.rotation_euler=(0,-pi/2,a)
        p=Batch('07 | gas vent',root)
        for s in [-1,1]:
            band(0,s*.53,2.53,-14,.36,0,plumes[4],n=12,batch=p)
            band(0,s*.53,.71,-6,.35,0,plumes[1],n=12,batch=p)
        p.finish()
        def trim(t):return max(.0001,T.rcs_events(t,k//2))
        anim(root,'scale',lambda t:(sqrt(trim(t)),1.,trim(t)),32.1,40.22,1)
    b.finish()
    f.finish(bevel=.048)
    return body


def bell_shaders():
    """Sintered niobium, oxidized copper and cooling ceramic liner."""
    oxide,n=new('07 | annealed bell')
    q=n.node('TexCoord').outputs['Object']
    z=n.node('SeparateXYZ',q).outputs['Z']
    grain=n.noise(n.vec('MULTIPLY',q,(1.3,1.3,.44)),2.3,2)
    color=n.mix(n.ramp(n.add(z,grain),-30.74,-26.52),(.032,.024,.023),(.377,.151,.073))
    shader=n.node('BsdfPrincipled')
    n.set(shader,'Base Color',n.vec('MULTIPLY',color,n.add(.36,grain)))
    n.set(shader,'Roughness',n.add(.235,n.mul(.28,grain)))
    n.set(shader,'Metallic',.738)
    n.finish(n.aerial(shader.outputs[0]))
    liner,n=new('07 | thermal lining')
    shader=n.node('BsdfPrincipled')
    n.set(shader,'Base Color',(.072,.042,.034))
    n.set(shader,'Roughness',.314)
    n.set(shader,'Metallic',.68)
    hot=n.value(lambda t:T.smooth(10.45,11.09,t)*(1-T.smooth(31.92,35.34,t)),10.4,35.4,3)
    n.set(shader,'Emission Color',(1,.189,.027))
    n.set(shader,'Emission Strength',n.mul(5.6,hot))
    n.finish(n.aerial(shader.outputs[0]))
    return oxide,liner


def fire_shader(name,color,power):
    """Optically thin flow, advected noise and generated distance along the jet."""
    m,n=new(name)
    uv=n.node('TexCoord').outputs['Generated']
    z=n.node('SeparateXYZ',uv).outputs[2]
    phase=n.node('ObjectInfo').outputs['Random']
    time=n.value(lambda t:t*.97,10,40,24)
    q=n.vec('ADD',n.vec('MULTIPLY',uv,(.89,.89,1.76)),
            n.node('CombineXYZ',phase,phase,time).outputs[0])
    boundary='boundary' in name
    if boundary:
        vacuum=n.value(lambda t:1-T.atmosphere(t)[0],12,32,6)
        color=n.mix(vacuum,color,(.346,.642,1))
    noise=n.noise(q,6.6,3,.544)
    fac=n.power(n.mul(2,noise),4.93 if boundary else 1.71)
    facing=n.power(n.sub(1,n.node('LayerWeight').outputs['Facing']),2.72 if boundary else 1.32)
    intensity=n.mul(power,n.mul(n.mul(fac,n.power(z,2.11)),facing))
    n.finish(n.node('AddShader',n.emit(color,intensity),n.node('BsdfTransparent').outputs[0]).outputs[0])
    return m
