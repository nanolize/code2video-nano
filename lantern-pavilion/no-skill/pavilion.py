"""Lantern Pavilion. Metre-scale modelling, material graphs and camera choreography."""
import bpy, math, os, sys, time, random
from math import pi, tau, sin, cos, sqrt, atan2
from mathutils import Vector
from collections import defaultdict
rng=random.Random(216)
U=rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
r=s.render
r.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='CUDA'
p.refresh_devices()
for device in p.devices:
    device.use=device.type=='CUDA'
assert any(d.use for d in p.devices), 'CUDA device required'
c=s.cycles
c.device='GPU'
c.use_denoising=True
c.denoiser='OPENIMAGEDENOISE'
c.denoising_use_gpu=True
c.denoising_prefilter='NONE'
c.denoising_quality='FAST'
c.max_bounces=4
c.diffuse_bounces=0
c.glossy_bounces=2
c.use_adaptive_sampling=False
c.seed=104
c.use_light_tree=False
r.resolution_x=1280
r.resolution_y=720
r.resolution_percentage=100
r.fps=24
r.image_settings.file_format='BMP'
r.use_persistent_data=True
r.film_transparent=False
s.frame_start=1
s.frame_end=216
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Atmosphere')
s.world.color=(0,0,0)
s.world.cycles.sampling_method='NONE'

# Compact shader graph helpers. Radiance and all palette values are scene linear.
twilight=[]
drift=[]
def put(n,k,x):
    t=n.inputs[k]
    if isinstance(x,bpy.types.NodeSocket): tree.links.new(x,t)
    elif isinstance(x,(float,int)) and t.type in ('RGBA','VECTOR'): t.default_value=(x,)*3+((1,) if t.type=='RGBA' else ())
    elif isinstance(x,tuple) and len(x)==3 and t.type=='RGBA': t.default_value=(*x,1)
    else:t.default_value=x
def node(typ,*args,**kw):
    n=tree.nodes.new('ShaderNode'+typ)
    for k,x in kw.items():setattr(n,k,x)
    for i,x in enumerate(args):
        if x is not None:put(n,i,x)
    return n
def mat(name):
    global tree,output,xyz,day,material
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    material.cycles.emission_sampling='NONE'
    tree=material.node_tree
    tree.nodes.clear()
    output=node('OutputMaterial')
    xyz=node('NewGeometry').outputs['Position']
    day=node('Value').outputs[0]
    day.default_value=0
    twilight.append(day)
def end(sh):
    put(output,'Surface',sh)
    return material
def calc(op,a,b=None,cl=False):return node('Math',a,b,operation=op,use_clamp=cl).outputs[0]
def plus(a,b):return calc('ADD',a,b)
def times(a,b):return calc('MULTIPLY',a,b)
def sat(a,b=1):return calc('MULTIPLY',a,b,True)
def sub(a,b):return calc('SUBTRACT',a,b)
def powr(a,b):return calc('POWER',a,b)
def vec(op,a,b=None):return node('VectorMath',a,b,operation=op).outputs[0]
def mul(a,b):return vec('MULTIPLY',a,b)
def add(a,b):return vec('ADD',a,b)
def dot(a,b):return node('VectorMath',a,b,operation='DOT_PRODUCT').outputs['Value']
def mix(a,b,f):return node('MixRGB',f,a,b).outputs[0]
def dusk(a,b):return mix(a,b,day)
def noise(v,scale,detail=2,rough=.55):
    n=node('TexNoise',v)
    put(n,'Scale',scale);put(n,'Detail',detail);put(n,'Roughness',rough)
    return n.outputs['Fac']
def emiss(col,k=1):return node('Emission',col,k).outputs[0]
def lampwash():
    # Periodic nearest-light falloff under the beams, with a second pool on the flags.
    x,y,z=node('SeparateXYZ',xyz).outputs
    a=sub(calc('FLOORED_MODULO',plus(x,1.2),2.4),1.2)
    b=sub(calc('ABSOLUTE',y),2.86)
    h=sub(z,3.07)
    dist=plus(times(a,a),times(b,b))
    normal=node('NewGeometry').outputs['Normal']
    toward=vec('NORMALIZE',node('CombineXYZ',times(a,-1),times(b,-1),times(h,-1)).outputs[0])
    facing=sat(dot(normal,toward))
    return times(plus(.27,facing),calc('DIVIDE',dusk_val(.395,1.68),plus(.49,plus(dist,times(h,h)))))
def dusk_val(a,b):return plus(a,times(day,b-a))
def surface(name,col,amb=.4,grain=None,wash=False):
    mat(name)
    color=col
    if grain:
        v=mul(xyz,grain)
        n=noise(v,1,3,.62)
        color=mul(col,plus(.32,times(1.36,n)))
    fill=mul(dusk((.405,.401,.465),(.083,.162,.35)),amb)
    if wash:fill=add(fill,mul((1,.32,.055),lampwash()))
    if 'upright' in name:
        x,y,z=node('SeparateXYZ',xyz).outputs
        up=sat(times(sub(z,1),2.9))
        down=sat(times(sub(4.09,z),2.3))
        fill=mul(fill,plus(.56,times(.44,times(up,down))))
    if 'Limestone' in name:
        x,y,z=node('SeparateXYZ',xyz).outputs
        a=sub(calc('FLOORED_MODULO',x,2.4),1.2)
        b=sub(calc('ABSOLUTE',y),3)
        ao=plus(.33,times(.67,sat(plus(times(a,a),times(b,b)),1.6)))
        fill=mul(fill,ao)
    shade=node('BsdfDiffuse',color).outputs[0]
    if 'Limestone' in name:
        gloss=node('BsdfAnisotropic',(.05,.043,.035),.212).outputs[0]
        shade=node('AddShader',shade,gloss).outputs[0]
    return end(node('AddShader',shade,emiss(mul(color,fill))).outputs[0])
def lit(name,gold,blue):
    mat(name)
    return end(emiss(dusk(gold,blue)))
wood=surface('Honey cedar • upright',(.32,.111,.038),.44,(18,18,.58),True)
woodx=surface('Cedar • longitudinal',(.297,.098,.034),.39,(.52,13,14),True)
woody=surface('Cedar • transverse',(.267,.083,.028),.4,(13,.54,14),True)
teak=surface('Oiled walnut',(.129,.041,.017),.43,(5,5,1),True)
dark=surface('Blackened bronze',(.038,.026,.023),.52)
metal=surface('Aged brass',(.62,.29,.078),.67,(5,5,6),True)
cap=surface('Glazed midnight copper',(.055,.09,.101),.57,(2,2,2))
seam=surface('Folded seams',(.105,.146,.147),.62)
basalt=surface('Honed basalt',(.116,.133,.143),.52,(4,4,4))
stone=[surface('Limestone %d'%i,(.415*v,.37*v,.309*v),.46,(3,3,8),True) for i,v in enumerate([.86,1,1.1,.95])]
rock=surface('Fractured schist',(.106,.116,.11),.36,(3,3,6))
bark=surface('Pine • bark',(.073,.044,.027),.38)
leaf=[surface('Pine • needle %d'%i,col,.51) for i,col in enumerate([(.029,.061,.042),(.055,.094,.053),(.085,.115,.055)])]
grass=surface('Sedge',(.31,.205,.061),.52)
line=lit('Cove lighting',(1.8,.64,.13),(4,1.17,.17))
silk=lit('Translucent shoji',(.609,.309,.142),(1.34,.573,.164))
mat('Washi • banded mulberry paper')
local=node('TexCoord').outputs['Object']
z=node('SeparateXYZ',local).outputs[2]
rib=powr(plus(.5,times(.5,calc('COSINE',times(z,tau/.054)))),6)
fiber=noise(local,58,1)
bulb=powr(sat(sub(1,powr(times(2.05,plus(z,1.24)),2))),.65)
paper=end(emiss(mul(mix((1,.212,.028),(1,.484,.105),bulb),times(plus(.83,times(.34,fiber)),sub(1,times(.512,rib)))),times(dusk_val(2.78,5.1),plus(.304,times(1.13,bulb)))))
mat('Basin • two scales of wind ripples')
flow=node('CombineXYZ',0,0,0)
drift.append(flow.inputs[1])
coord=add(xyz,flow.outputs[0])
n1=noise(mul(coord,(.83,3.6,1)),1.0,2)
n2=noise(mul(coord,(1.7,8,1)),1,1)
normal=vec('NORMALIZE',node('CombineXYZ',times(sub(n1,.5),.048),times(sub(n2,.5),.092),1).outputs[0])
mirror=node('BsdfAnisotropic',(.522,.647,.707),0)
put(mirror,'Normal',normal)
water=end(node('AddShader',mirror.outputs[0],emiss(dusk((.006,.025,.035),(.004,.013,.033)))).outputs[0])

# Sky dome with a low solar disc, smooth haze and streaks of high cloud.
mat('Sky • amber to cobalt')
v=mul(node('NewGeometry').outputs['Incoming'],-1)
x,y,z=node('SeparateXYZ',v).outputs
sunvec=Vector((-.562,.826,.161)).normalized()
sep=calc('MAXIMUM',0,sub(1,dot(v,tuple(sunvec))))
glare=calc('DIVIDE',.025,plus(.025,sep))
haze=powr(sat(z,2.57),.74)
sky=mix(dusk((2.96,1.24,.382),(.127,.182,.344)),dusk((.118,.384,.693),(.006,.024,.1)),haze)
cirrus=noise(mul(v,(3.6,4,36)),1.55,4)
sky=add(sky,mul(dusk((.91,.501,.217),(.08,.06,.11)),sat(sub(cirrus,.49),2.9)))
sky=add(sky,mul(dusk((5.9,2.15,.324),(.133,.049,.038)),powr(glare,2)))
disc=sat(sub(.000212,sep),44000)
sky=add(sky,mul((16,10,4.8),times(disc,sub(1,day))))
skyMat=end(emiss(sky))
def mountain(i):
    mat('Atmosphere • ridge %d'%i)
    z=node('SeparateXYZ',xyz).outputs[2]
    near=[(.128,.183,.18),(.327,.341,.304),(.63,.493,.354),(.938,.642,.426)][i]
    far=[(.021,.044,.083),(.039,.074,.136),(.072,.113,.194),(.09,.124,.218)][i]
    mist=powr(sat(sub(1,times(z,.12/(1+i)))),3)
    ton=add(dusk(near,far),mul(dusk((.42,.289,.184),(.046,.064,.098)),mist))
    return end(emiss(mul(ton,plus(.9,times(.2,noise(mul(xyz,(.18,.18,.08)),1,3))))))
hills=[mountain(i) for i in range(4)]

# Mesh batches keep motion updates small. Each part can use several material slots.
class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.ids=[];self.mats={}
    def push(self,vs,fs,m):
        j=len(self.v); self.v.extend(vs)
        self.f.extend(tuple(j+a for a in f) for f in fs)
        self.ids.extend([self.mats.setdefault(m,len(self.mats))]*len(fs))
    def build(self,name,bevel=0):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.ids)
        ob=bpy.data.objects.new(name,me)
        s.collection.objects.link(ob)
        if bevel:
            b=ob.modifiers.new('Edge catches','BEVEL')
            b.width=bevel;b.segments=1;b.limit_method='ANGLE';b.angle_limit=.52
        return ob
block=Batch();trim=Batch();geo=Batch()
sides=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(x,y,z,w,d,h,m,B=block,angle=0):
    ca,sa=cos(angle),sin(angle)
    B.push([(x+ca*a-sa*b,y+sa*a+ca*b,z+t) for t in (-h/2,h/2) for a,b in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))],sides,m)
def loft(rings,m,B=geo,closed=True):
    n=len(rings[0]);fs=[]
    for j in range(len(rings)-1):
        k=j*n
        fs.extend((k+i,k+(i+1)%n,k+n+(i+1)%n,k+n+i) for i in range(n))
    if closed:fs.extend([tuple(reversed(range(n))),tuple(range(n*(len(rings)-1),n*len(rings)))])
    B.push([p for ring in rings for p in ring],fs,m)
def turn(x,y,profile,m,N=32,B=geo,flute=0):
    loft([[(x+(r+flute*cos(a*24))*cos(a),y+(r+flute*cos(a*24))*sin(a),z) for a in (i*tau/N for i in range(N))] for z,r in profile],m,B)
def rod(a,b,r,m,B=geo,endr=None,n=7):
    a=Vector(a);b=Vector(b);v=(b-a).normalized();u=v.orthogonal().normalized();w=v.cross(u)
    ring=[u*cos(i*tau/n)+w*sin(i*tau/n) for i in range(n)]
    loft([[tuple(p+t*r0) for t in ring] for p,r0 in ((a,r),(b,r if endr==None else endr))],m,B)
def evenly(a,b,n):return [a+(b-a)*i/n for i in range(n+1)]
def border(w,d,z,h,t,m,B=block):
    for k in [-1,1]:
        box(0,k*(d-t/2),z,2*w,t,h,m,B)
        box(k*(w-t/2),0,z,t,2*d-2*t,h,m,B)
box(0,0,-.065,480,480,.13,water,trim)
# Cantilevered foundation and the staggered approach
box(0,0,.095,13.19,7.43,.37,basalt)
box(0,0,.314,13.83,7.99,.145,stone[0])
box(0,0,.49,13.28,7.51,.215,basalt)
border(6.66,3.785,.559,.036,.075,line,trim)
box(0,0,.656,13.77,7.86,.141,stone[3])
for j in range(8):
    for i in range(12):
        box((i-5.5)*1.15,(j-3.5)*.984,.751,1.143,.978,.095,rng.choice(stone))
for k in range(4):
    y=-5.38+.406*k
    box(0,y,.12+.08*k,4.26-.21*k,.47,.225+.16*k,basalt)
    box(0,y,.22+.162*k,4.38-.21*k,.514,.126,stone[1])
for i in range(16):
    x=.36*sin(i*.75)+i*.125+(.13 if i%2 else -.13)
    y=-6.22-i*1.045
    a=U(-.1,.1)
    box(x,y,.007,U(1.53,1.93),U(.75,.856),U(.23,.31),rng.choice([stone[0],stone[0],stone[3]]),block,a)
# The timber order
for x in [-6,-3.6,-1.2,1.2,3.6,6]:
    for y in [-3,0,3]:
        if y==0 and abs(x)!=6:continue
        box(x,y,.868,.666,.666,.143,basalt)
        turn(x,y,[(.93,.31),(.977,.309),(1.02,.263),(1.139,.258)],dark)
        turn(x,y,[(1.06,.268),(1.107,.268)],metal)
        turn(x,y,[(1.112,.25),(1.29,.249),(3.78,.217),(3.974,.224)],wood,96,geo,.014)
        for z in [1.15,3.878,3.961]:turn(x,y,[(z,.265 if z<2 else .239),(z+.031,.265 if z<2 else .239)],metal)
        turn(x,y,[(3.987,.242),(4.074,.301),(4.13,.301)],teak)
        for z,w,d,m in [(4.144,.68,.65,woodx),(4.245,1.08,.54,teak),(4.332,.56,1.03,woody)]:
            box(x,y,z,w,d,.108,m)
for y in [-3,0,3]:
    box(0,y,4.47,14.68,.344,.278,woodx)
    box(0,y,4.363,14.76,.358,.045,teak)
for x in evenly(-6,6,5):box(x,0,4.646,.29,8.7,.242,woody)
for x in evenly(-6,6,10):
    box(x,0,4.419,.178,6.36,.304,teak)
    box(x,0,4.291,.185,6.41,.039,woodx,trim)
    for y in [-1.48,1.48]:
        box(x,y,4.258,.189,.069,.034,metal,trim)
for x in evenly(-7.34,7.34,46):
    box(x,0,4.781,.132,9.65,.187,woody,trim)
    for k in [-1,1]:box(x,k*4.823,4.781,.135,.024,.18,metal,trim)
for k in [-1,1]:
    for y in evenly(-4.54,4.54,28):
        box(k*7.26,y,4.678,1.26,.132,.15,woodx,trim)
# Lit screens and slatted partitions
def screen(x,y,w,H,z,along=False,back=True):
    def part(t,h,l,d,a,m):
        if along:box(x,y+t,h,d,l,a,m,trim)
        else:box(x+t,y,h,l,d,a,m,trim)
    if back:part(0,z,w,.036,H,silk)
    for t in evenly(-w/2,w/2,round(w/(.24 if back else .14))):
        part(t,z,.039 if back else .062,.116,H,teak if back else wood)
    for h in [-.5,-.32,.32,.5]:part(0,z+H*h,w+.075,.129,.049,teak)
for k in [-1,1]:
    screen(k*4.8,2.93,2.12,3.29,2.59)
    screen(k*3.01,2.93,.83,3.29,2.59,False,False)
    screen(k*5.95,1.54,2.51,3.28,2.59,True,False)
    box(4.22*k,1.87,1.243,3.28,.685,.137,woodx)
    for x in [-1.29,1.29]:box(4.22*k+x,1.87,1.013,.16,.573,.438,teak)
    box(4.22*k,1.88,1.36,2.78,.59,.108,basalt)
# Folded hip roofs. Individual seam battens follow the sweep of the roof.
def roof(w,d,z,rise,top):
    box(0,0,z-.12,2*w-.17,2*d-.17,.213,teak)
    border(w,d,z-.133,.213,.172,teak)
    border(w+.014,d+.014,z-.189,.032,.069,metal,trim)
    border(w+.054,d+.054,z+.007,.093,.14,cap)
    def corner(a,b,t):
        return (a*(w-t*d),b*d*(1-t),z+.044+rise*(.55*t+.45*t*t))
    loft([[corner(a,b,t) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]] for t in evenly(0,top,6)],cap)
    for k in [-1,1]:
        for j in range(2):
            length=w if j==0 else d
            for l in evenly(-length,length,round(2*length/.386)):
                tmax=min(top,(length-abs(l))/d)
                if tmax<.01:continue
                path=[]
                for t in evenly(0,tmax,4):
                    x,y,h=corner(k,k,t);path.append((l,y,h) if not j else (x,l,h))
                for a,b in zip(path,path[1:]):rod(a,b,.019,seam,geo,n=5)
        for b in [-1,1]:
            path=[corner(k,b,t) for t in evenly(0,top,6)]
            for a,q in zip(path,path[1:]):rod(a,q,.056,seam,geo,n=8)
roof(7.97,4.95,5.041,1.66,.43)
box(0,0,5.756,11.37,5.41,.397,teak)
for k in [-1,1]:
    screen(0,k*2.731,11.4,.508,5.849)
    screen(5.749*k,0,5.46,.508,5.849,True)
for x in evenly(-6.31,6.31,35):box(x,0,6.106,.116,6.49,.149,woody,trim)
roof(6.627,3.38,6.324,1.044,.999)
box(0,0,7.434,6.705,.208,.132,cap)
box(0,0,7.51,6.788,.114,.046,metal)

# Pendants are instanced meshes with pivots at the hooks.
L=Batch()
turn(0,0,[(-.73,.012),(0,.012)],dark,10,L)
turn(0,0,[(-1.71,.196),(-1.68,.249),(-1.59,.313),(-1.48,.345),(-1.36,.356),(-1.1,.356),(-.98,.344),(-.867,.312),(-.799,.249),(-.767,.195)],paper,36,L)
for zz in [-1.732,-.77]:
    turn(0,0,[(zz,.206),(zz+.059,.206)],dark,32,L)
    turn(0,0,[(zz+.017,.209),(zz+.032,.209)],metal,32,L)
turn(0,0,[(-1.81,.04),(-1.724,.076)],metal,14,L)
turn(0,0,[(-2.013,.032),(-1.817,.014)],teak,12,L)
for i in range(8):
    a=i*tau/8
    path=[(rr*cos(a),rr*sin(a),h) for h,rr in [(-1.71,.201),(-1.68,.254),(-1.59,.317),(-1.48,.349),(-1.36,.359),(-1.1,.359),(-.98,.348),(-.867,.316),(-.799,.253),(-.767,.199)]]
    for a,b in zip(path,path[1:]):rod(a,b,.0052,teak,L,n=4)
prototype=L.build('Washi pendant')
lanterns=[]
for x,y in [(x,y) for y in (-3,3) for x in (-4.8,-2.4,0,2.4,4.8) if y<0 or abs(x)==2.4]+[(-6,-1.5),(6,-1.5)]:
    ob=prototype if not lanterns else prototype.copy()
    if lanterns:s.collection.objects.link(ob)
    ob.location=(x,y,4.356)
    if y>0:ob.scale=(.75,.75,.81)
    lanterns.append(ob)
# A ring of eroded ridgelines recedes into coloured aerial perspective.
for i in range(4):
    dist=[46,72,106,146][i]
    nr=2100
    rings=[[],[]]
    for j in range(nr):
        a=tau*j/nr
        frac=sum(sin(a*f+i*13+f*7.35+cos(a*3.0)*1.1)*f**(-.83) for f in (4,7,13,23,44,89,178,359))
        h=dist*.716*(.047+i*.043+.092*frac+.032*sin(9*a+2*i)+U(-.002,.003))
        if i==0:h+=U(0,.35)
        shore=1+.072*sin(7*a+4*i)+.046*sin(17*a+2*i)+.028*sin(29*a)
        x=shore*dist*cos(a);y=shore*dist*sin(a)
        rings[0].append((x,y,-1));rings[1].append((x,y,max(.45,h)))
    loft(rings,hills[i],geo,False)
dome=Batch()
box(0,0,0,410,410,365,skyMat,dome)
dome.build('Celestial dome').visible_shadow=False
# Littoral rocks, windswept pines, grasses
def crag(x,y,z,w,d,h,m,n=8):
    a0=U(0,tau)
    shape=[(cos(a0+i*tau/n)*U(.82,1.13),sin(a0+i*tau/n)*U(.82,1.16)) for i in range(n)]
    rings=[]
    for t,u in [(-.66,.7),(.018,1),(.66,.76),(.97,.35)]:
        rings.append([(x+w*(u*a+t*.14),y+d*(u*b+t*.09),z+h*(t+U(-.154,.154))) for a,b in shape])
    loft(rings,m)
def pine(x,y,z,H,lean):
    a=U(0,tau)
    def trunk(t):
        return Vector((x+H*(t*lean+.032*sin(10*t)),y+H*.046*sin(9*t),z+H*t))
    for j in range(9):
        t=j/9
        rod(trunk(t),trunk(t+1/9),H*(.045-.04*t),bark,geo,H*(.045-.04*(t+1/9)))
        if j<2:continue
        for q in range(2):
            a+=2.399
            spread=H*(1.28-t)*U(.23,.49)
            b=trunk(t)
            e=b+Vector((cos(a)*spread,sin(a)*spread,H*U(.06,.18)))
            mid=b.lerp(e,.6);mid.z-=H*.066
            rod(b,mid,H*.016,bark,geo,H*.011)
            rod(mid,e,H*.011,bark,geo,H*.004)
            for j2 in range(11):
                m=U(.029,.083)*H
                xx=e.x+U(-.133,.133)*H;yy=e.y+U(-.105,.105)*H
                zz=e.z+U(-.031,.052)*H
                crag(xx,yy,zz,m*1.37,m,m*.61,rng.choice(leaf),7)
    crag(*trunk(.99),.145*H,.13*H,.082*H,leaf[1])
for x,y,size in [(-11.9,1,1),(11.8,4,.97),(-14,11,1.02),(6,16,.91),(-17,-6,.85),(15,-5,.83)]:
    crag(x,y,-.29,3.33*size,2.23*size,1.12*size,rock)
    for i in range(22):
        a=U(0,tau);rad=U(1.42,3.91)
        q=U(.29,1.14)*size
        crag(x+rad*size*cos(a),y+rad*.55*size*sin(a),-.19,q,q*.89,U(.34,1.29)*q,rock)
    pine(x,y,.53*size,U(3.55,4.84)*size,U(-.36,.27))
    pine(x+size*1.56,y-.39,.39*size,2.52*size,-.32)
    for _ in range(23):
        xx=x+U(-3.15,3.15)*size; yy=y+U(-2,.25)*size
        for j in range(13):
            dx=U(-.36,.36);dy=U(-.22,.22);h=U(.31,1.02)
            geo.push([(xx-.018,yy,0),(xx+.018,yy,.02),(xx+dx*.37+.011,yy+dy*.38,h*.72),(xx+dx*.37-.011,yy+dy*.38,h*.72),(xx+dx,yy+dy,h)],[(0,1,2,3),(3,2,4)],grass)
block.build('Pavilion • cut stone and joinery',.012)
trim.build('Eaves • screens and reveals')
geo.build('Turnings • landscape and standing seams')
def light(name,kind):
    data=bpy.data.lights.new(name,kind);ob=bpy.data.objects.new(name,data)
    s.collection.objects.link(ob);return ob
sun=light('Late afternoon','SUN')
sun.rotation_euler=Vector((.81,.55,-.34)).to_track_quat('-Z','Y').to_euler()
sun.data.color=(1,.56,.238)
sun.data.angle=.027
sun.data.energy=7.72
cam=bpy.data.objects.new('Travelling lens',bpy.data.cameras.new('35 mm gate'))
s.collection.objects.link(cam);s.camera=cam
cam.data.clip_end=600
cam.data.clip_start=.04
def frame(f):
    shot,t=divmod(f-1,72)
    t=t/71
    k=.74*t+.26*t*t*(3-2*t)
    if shot==0:
        pos=(8.65-5.22*k,-29.7+7.86*k,2.89-1.124*k)
        aim=(0,0,2.23+.34*k)
        lens=36.8-2.0*k
    elif shot==1:
        pos=(5.82-5.55*k,-1.24+.415*k,1.439+.113*k)
        aim=(pos[0]-6,-2.78-.575*k,2.531+.472*k)
        lens=22.5
    else:
        a=.108+.75*k
        radius=26.73+.41*k
        pos=(sin(a)*radius,-cos(a)*radius,10.46-6.11*k)
        aim=(0,0,2.06-.435*k)
        lens=36
    cam.location=pos
    cam.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    dusk_amount=0 if shot!=2 else .32+.68*(1-(1-min(t*1.34,1))**2.22)
    if shot==2:
        for d in twilight:d.default_value=dusk_amount
    if shot==2: sun.data.energy=7.6*(1-dusk_amount)**1.48+.12
    for v in drift:v.default_value=f*.0026
    for i,ob in enumerate(lanterns):
        ob.rotation_euler.x=.043*sin(f*.085+i*1.66)
        ob.rotation_euler.y=.064*sin(f*.071+i*.93)
    c.samples=int(os.getenv('SAMPLES','12'))
    r.filepath=os.path.join(os.environ['FRAMES'],'render.bmp')
    start=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    os.replace(r.filepath,os.path.join(os.environ['FRAMES'],'%04d.bmp'%f))
    print('Frame',f,'seconds',round(time.perf_counter()-start,4),flush=True)
frames=sys.argv[sys.argv.index('--')+1:]
for f in (map(int,frames) if frames else range(1,217)):frame(f)
