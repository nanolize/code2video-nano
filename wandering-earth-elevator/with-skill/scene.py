import os,sys,random,bpy as b,numpy as np
from math import *
from mathutils import Vector as V
from collections import defaultdict
sys.dont_write_bytecode=True
sys.path.insert(0,os.getcwd())
from audio import *
W,H=1920,1080
N_FRAMES=int(round(DUR*FPS))
R,G=6371000,35786000
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;r=s.render;r.engine='CYCLES';c=s.cycles
p=b.context.preferences.addons['cycles'].preferences
for backend in ('CUDA','OPTIX','HIP','METAL'):
 try:p.compute_device_type=backend;p.refresh_devices()
 except (TypeError,RuntimeError):continue
 gpu=any(d.type==backend for d in p.devices)
 if gpu:
  for d in p.devices:d.use=d.type==backend
  c.device='GPU';break
else:c.device='CPU'
s.frame_start=1;s.frame_end=N_FRAMES
r.resolution_x=W;r.resolution_y=H;r.resolution_percentage=100;r.fps=FPS;r.fps_base=1
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.compression=18
r.use_motion_blur=True;r.motion_blur_shutter=.5;r.use_persistent_data=True
c.samples=32;c.seed=48123;c.use_animated_seed=False;c.use_adaptive_sampling=True;c.adaptive_min_samples=6;c.adaptive_threshold=.032
c.max_bounces=7;c.diffuse_bounces=2;c.glossy_bounces=3;c.transmission_bounces=5;c.transparent_max_bounces=12;c.volume_bounces=1;c.volume_max_steps=72;c.volume_step_rate=2
c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=True;c.sample_clamp_indirect=9
s.view_layers[0].cycles.use_denoising=True;s.view_layers[0].use_pass_z=True
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.use_nodes=True;r.compositor_device='CPU';nt=s.node_tree
g=nt.nodes.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.quality='HIGH'
for k,v in zip(('Threshold','Strength','Size'),(3.6,.067,.34)):g.inputs[k].default_value=v
nt.links.new(nt.nodes['Render Layers'].outputs[0],g.inputs[0]);nt.links.new(g.outputs[0],nt.nodes['Composite'].inputs[0])
def ease(a,b,t):
 u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
def mix(a,b,k):return a+(b-a)*k
def clamp_release(t):return ease(CLAMP,CLEAR,t)
def gantry_extension(t):return 1-ease(BRIDGE,8,t)
def engine_throttle(t,i=0):return ease(IGN+.09*i,11.22+.09*i,t)*(1-ease(30.95,CUT+.04*i,t))
def rcs_events(t,i):return sum(ease(j,j+.06,t)*(1-ease(j+.12,j+.38,t)) for j in JETS[i::2])
def station_rotation(t):return (t-40)*.053
def atmosphere(t):return exp(-altitude(t)/8100),exp(-altitude(t)/1550)
def solar_direction(t):return V((.8,-.34,.515)).normalized()
SHOTS=[
(0,48,158,-35,-36,9,24,5),(2.6,48,128,-24,-17,7,28,3),(5,48,106,-12,0,2,32,-1),
(7.7,48,74,6,5,-2,44,-4),(9.6,48,81,15,-5,0,46,-3),
(11.65,48,92,26,-34,6,36,0),(12,48,95,28,-35,6,35,0),(13.6,117,102,39,-32,11,30,2),
(15,448,105,53,29,-16,28,4),(16.7,1310,55,71,151,-73,31,5),(18.4,2770,74,94,122,-60,32,4),
(20,4750,94,111,60,-35,34,0),(22,8010,82,134,15,-9,34,-4),(23.4,10700,75,147,2,-2,32,-6),
(24.5,13400,95,156,6,-6,30,-6),(26.5,20400,106,166,20,-13,29,-4),(28,33700,110,170,26,-14,27,-2),
(30,103000,108,164,20,-13,24,2),(31,218000,99,157,13,-14,26,4),
(32,776000,104,146,34,-23,28,6),(33,3950000,74,136,91,-54,32,7),
(33.8,17200000,72,129,106,-54,31,5),(34.5,G-74000,97,121,38,-20,34,3),
(35,G-8300,112,116,-19,12,34,1),(36,G-2870,101,106,-123,59,30,-2),
(37.5,G-755,95,87,-159,68,30,-4),(38.5,G-210,102,71,-119,57,29,-3),
(39.5,G-11,134,55,-64,33,26,1),(DOCK,G,176,50,-60,31,25,2),
(40.4,G,364,41,-67,24,24,2),(40.96,G,781,33,22,6,23,1),(41.6,G,1160,24,910,-33,25,0),
(42.35,G,1470,14,3480,-70,28,0),(43.25,G,1780,6,5280,-81.3,28,0),(45,G,1850,-2,5610,-81.65,29,0)]
T,*columns=np.array(SHOTS).T
def cubic(y):
 m=np.diff(y)/np.diff(T)
 slopes=[m[0]]+[2*a*d/(a+d) if a*d>0 else 0 for a,d in zip(m,m[1:])]+[m[-1]]
 def at(t):
  i=min(len(T)-2,max(0,T.searchsorted(t)-1));h=T[i+1]-T[i];u=(t-T[i])/h
  return mix(y[i],y[i+1],u*u*(3-2*u))+u*(1-u)*h*((1-u)*slopes[i]-u*slopes[i+1])
 return at
altitude,dist,az,cz,tilt,lens,bias=map(cubic,columns)
def climb_velocity(t):return (altitude(t+.005)-altitude(t-.005))*100
assert min(climb_velocity(t) for t in np.arange(0,45,1/24))>=0
def camera_pose(t):
 a=radians(az(t));d=dist(t)
 return (d*sin(a),-d*cos(a),cz(t)),(pi/2+radians(tilt(t)),0,a+radians(bias(t)))
def key(o,k,v,t):
 setattr(o,k,v);o.keyframe_insert(k,frame=1+FPS*t)
def bake(o,k,fn,start=0,end=DUR,step=2):
 for i in np.arange(start*FPS,end*FPS+.01,step):key(o,k,fn(i/FPS),i/FPS)
def obj(data=None,parent=None,xyz=(0,0,0),rz=0):
 o=b.data.objects.new(data.name if data else 'joint',data);s.collection.objects.link(o);o.parent=parent;o.location=xyz;o.rotation_euler.z=rz;return o
def group(parent=None,xyz=(0,0,0),rz=0):return obj(None,parent,xyz,rz)
cam=s.camera=obj(b.data.cameras.new('Orbit'));cam.data.clip_end=22000000;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=12
for i,k in enumerate(('location','rotation_euler')):bake(cam,k,lambda t:camera_pose(t)[i],step=.25)
bake(cam.data,'lens',lens);bake(cam.data.dof,'focus_distance',lambda t:hypot(dist(t),cz(t)))
def lightobj(kind,pos,power,color,size,parent=None):
 l=b.data.lights.new(kind,kind);o=obj(l,parent,pos);l.energy=power;l.color=color
 if kind=='SUN':l.angle=.01;o.rotation_euler=(-solar_direction(0)).to_track_quat('-Z','Y').to_euler()
 else:l.shadow_soft_size=size
 return l
sun=lightobj('SUN',(0,0,0),6,(1,.83,.64),0)
bake(sun,'energy',lambda t:8-2.7*atmosphere(t)[0])
bake(sun,'color',lambda t:(1,.97-.16*atmosphere(t)[0],.91-.31*atmosphere(t)[0]))
ground=group();base=group()
def scale(t):return 1/(1+max(0,altitude(t)-30000)/350000)
for o in (ground,base):
 bake(o,'location',lambda t:(0,0,-(altitude(t)+(R if o==base else 0))*scale(t)),12,40,.5)
 bake(o,'scale',lambda t:(scale(t),)*3,28,40,.5)
def setin(n,k,x):
 if isinstance(x,b.types.NodeSocket):nt.links.new(x,n.inputs[k])
 else:n.inputs[k].default_value=x
def node(typ,*args,**kw):
 n=nt.nodes.new('ShaderNode'+typ)
 for k,v in kw.items():setattr(n,k,v)
 for i,v in enumerate(args):
  if v!=None:setin(n,i,v)
 return n
def out(typ,*a,**kw):return node(typ,*a,**kw).outputs[0]
def M(op,*a):return out('Math',*a,operation=op)
def mul(*a):
 x=a[0]
 for y in a[1:]:x=M('MULTIPLY',x,y)
 return x
def sub(x,y):return M('SUBTRACT',x,y)
def add(x,y):return M('ADD',x,y)
def powr(x,y):return M('POWER',x,y)
def vm(op,*a):return node('VectorMath',*a,operation=op).outputs[1 if op in ('LENGTH','DOT_PRODUCT') else 0]
def scalev(x,y):return vm('SCALE',x,None,None,y)
def ramp(x,a,d,lo=0,hi=1):return out('MapRange',x,a,d,lo,hi,interpolation_type='SMOOTHSTEP')
def rgb(f,a,d):return out('MixRGB',f,a,d)
def emit(col,val=1):return out('Emission',col,val)
def noise(pos,sc,det=3,rough=.58):return out('TexNoise',pos,None,sc,det,rough)
def value(fn,start=0,end=DUR,step=3):
 v=out('Value');bake(v,'default_value',fn,start,end,step);return v
def mat(name):
 global nt
 m=b.data.materials.new(name);m.use_nodes=True;m.cycles.emission_sampling='NONE';nt=m.node_tree;nt.nodes.clear()
 return m
def finish(m,surf=None,vol=None):
 node('OutputMaterial',surf,vol);return m
w=s.world=b.data.worlds.new('Air');w.use_nodes=True;w.cycles.sampling_method='MANUAL';w.cycles.sample_map_resolution=256
nt=w.node_tree;nt.nodes.clear()
d=out('TexCoord');z=node('SeparateXYZ',d).outputs[2]
mu=vm('DOT_PRODUCT',d,solar_direction(0));front=M('MAXIMUM',0,mu)
density=value(lambda t:atmosphere(t)[0]**.43,12,32)
low=value(lambda t:atmosphere(t)[1]**.5,12,30)
sky=rgb(ramp(z,-.08,.58),(.173,.51,1.35,1),(.017,.107,.51,1))
haze=rgb(mul(ramp(z,.39,-.11),low),sky,(1.25,1.53,1.75,1))
air=scalev(vm('ADD',haze,scalev((1,.82,.65),add(mul(.57,powr(front,9)),mul(4,powr(front,210))))),density)
lp=node('LightPath').outputs
space=scalev((.53,.72,1),mul(ramp(noise(d,420,1),.745,.826),sub(1,density),1.16))
disc=scalev((1,.9,.66),mul(lp[0],ramp(mu,.999977,.999992),500))
bg=vm('ADD',vm('ADD',air,space),disc)
bounce=scalev((.29,.49,.83),add(.29,mul(.4,density)))
node('OutputWorld',out('Background',rgb(add(lp[2],mul(.24,lp[3])),bg,bounce)))
nt=b.data.node_groups.new('Marine attenuation','ShaderNodeTree')
for io in ('INPUT','OUTPUT'):nt.interface.new_socket(name='Surface',in_out=io,socket_type='NodeSocketShader')
gi=nt.nodes.new('NodeGroupInput');go=nt.nodes.new('NodeGroupOutput')
view=node('CameraData').outputs[2]
grazing=sub(1,M('ABSOLUTE',node('SeparateXYZ',node('NewGeometry').outputs['Incoming']).outputs[2]))
tau=mul(M('MAXIMUM',0,sub(view,30)),add(.000032,mul(.00024,powr(grazing,4))),value(lambda t:1/(1+(altitude(t)/6700)**1.55),12,34))
h=out('MixShader',mul(node('LightPath').outputs[0],sub(1,M('EXPONENT',mul(-1,tau)))),gi.outputs[0],emit((.69,1.09,1.56,1)))
nt.links.new(h,go.inputs[0])
aerial=nt
def fog(shader):
 n=nt.nodes.new('ShaderNodeGroup');n.node_tree=aerial;setin(n,0,shader);return n.outputs[0]
def alloy(name,col,metal=.45,rough=.38,edge=True):
 m=mat(name);q=node('TexCoord').outputs['Object'];p=node('BsdfPrincipled')
 a=noise(q,.29,3);stain=mul(ramp(noise(vm('MULTIPLY',q,(1,1,.067)),1.43,3),.42,.72),ramp(a,.29,.6))
 f=add(mul(.56,stain),mul(.4,noise(q,9,2)))
 setin(p,0,scalev(col,sub(1,f)));setin(p,'Metallic',metal);setin(p,'Roughness',add(rough,mul(.24,f)))
 if edge:
  normal=vm('NORMALIZE',vm('ADD',out('Bevel',.016,samples=2),scalev(vm('SUBTRACT',node('TexNoise',q,None,1.1,3).outputs[1],(.5,.5,.5)),.054)))
  setin(p,'Normal',normal)
  if name=='glazing':
   for k,v in [('Coat Weight',.92),('Coat Roughness',.084),('Coat IOR',1.62),('Coat Normal',normal)]:setin(p,k,v)
 return finish(m,fog(p.outputs[0]))
ivory=alloy('chalk',(.89,.814,.657),.24,.29);light=alloy('porcelain',(.52,.585,.58),.31)
steel=alloy('steel',(.37,.428,.48),.77,.23);dark=alloy('gunmetal',(.066,.092,.127),.68,.3)
black=alloy('carbon',(.012,.018,.025),.33);glass=alloy('glazing',(.027,.11,.167),.69,.09)
rust=alloy('iron',(.33,.099,.037));orange=alloy('safety',(1,.145,.014),.25,.29);copper=alloy('oxide',(.44,.174,.067),.72,.26)
yellow=alloy('brass',(.95,.49,.025));concrete=alloy('salt',(.49,.47,.4),.03,.56);wet=alloy('rain',(.126,.143,.139),.32,.13)
def lamp(col,strength):
 m=mat('filament');return finish(m,fog(emit((*col,1),strength() if callable(strength) else strength)))
white=lamp((.73,.9,1),5);blue=lamp((.12,.65,1),7);warm=lamp((1,.53,.2),6);red=lamp((1,.027,.006),9)
def flash(t):return .27+ease(WARN,5.15,t)*32*(.5+.5*cos((t-5.17)*tau2/.8))**6
tau2=2*pi
beacon=lamp((1,.2,.008),lambda:value(flash,5,17,1))
batches=defaultdict(lambda:([],[]));root=None
def mesh(m,verts,faces):
 v,f=batches[root,m];i=len(v);v.extend(verts);f.extend(tuple(i+j for j in q) for q in faces)
def box(m,xyz,dims,rz=0):
 x,y,z=xyz;a,h,l=[d*.5 for d in dims];co,si=cos(rz),sin(rz)
 mesh(m,[(x+u*co-v*si,y+v*co+u*si,z+w) for w in (-l,l) for u,v in [(-a,-h),(a,-h),(a,h),(-a,h)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def sides(n,i=0):return [(i+j,i+(j+1)%n,i+n+(j+1)%n,i+n+j) for j in range(n)]
def beam(m,p,q,r,sides=10):
 p,q=V(p),V(q);d=(q-p).normalized();u=d.orthogonal().normalized()*r;v=d.cross(u)
 mesh(m,[t+u*cos(j*tau2/sides)+v*sin(j*tau2/sides) for t in (p,q) for j in range(sides)],[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]+[(j,(j+1)%sides,sides+(j+1)%sides,sides+j) for j in range(sides)])
def tube(m,xyz,r,depth,sides=24):
 x,y,z=xyz;beam(m,(x,y,z-depth/2),(x,y,z+depth/2),r,sides)
def lathe(m,xyz,profile,n):
 x,y,z=xyz;l=len(profile)
 mesh(m,[(x+a*cos(j*tau2/n),y+a*sin(j*tau2/n),z+h) for a,h in profile for j in range(n)],[tuple(k%(n*l) for k in f) for i in range(l) for f in sides(n,i*n)])
def ring(m,xyz,a,d,height,n=48):
 h=height/2;lathe(m,xyz,[(d,-h),(d,h),(a,h),(a,-h)],n)
def hoop(m,xyz,major,minor):
 lathe(m,xyz,[(major+minor*cos(i*pi/4),minor*sin(i*pi/4)) for i in range(8)],48)
def vehicle():
    global root,carrier
    root=carrier=group()
    S=(-1,1)
    for z,r,R,h,m in [(-3,3.65,9.78,40,dark),(-23,3.7,6.5,6,black),(20,3.66,7.5,5,dark),(23,3.7,7.1,1,steel),(24,3.65,6.7,.5,orange),(25,3.7,5.8,1.4,dark),(31.3,3.7,6.25,1,dark),(32,3.64,6.4,.35,ivory),(-26,3.7,6.65,.6,steel)]:
        ring(m,(0,0,z),r,R,h)
    for z in (-25,-24,-23,23.8,30.9):
        ring(steel,(0,0,z),3.6,6.65,.19)
    for k in range(8):
        a=k*pi/4
        root=group(carrier,rz=a)
        def P(x,y,z):return x,-y,z
        def B(m,x,y,z,w,d,h):box(m,P(x,y,z),(w,d,h))
        def L(m,p,q,r=.06):beam(m,P(*p),P(*q),r)
        def panel(m,y,Y,z,Z,w,W,d=.42):
            v=[P(s*x,r-i,u) for i in (0,d) for r,x,u,s in ((y,w,z,-1),(y,w,z,1),(Y,W,Z,1),(Y,W,Z,-1))]
            mesh(m,v,[(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)])
        def grate(y,z,w,n,step=.37):
            B(black,0,y,z,w,.26,n*step+.12)
            for i in range(n):B(steel,0,y+.17,z+(i-(n-1)/2)*step,w-.1,.18,step*.32)
        def rail(y,z,w):
            for h in (.5,1.15):L(steel,(-w,y,z+h),(w,y,z+h))
            for i in range(-2,3):L(orange,(i*w/2,y,z),(i*w/2,y,z+1.2),.055)
        def stripe(y,z,h):
            for x,w in [(3.25,1.16),(2.35,.32)]:B(orange,x,y+.035,z,w,.09,h)
        for z,h in [(-18.5,6.9),(-10.2,8.8),(-2.6,5.7),(6.1,11.25),(13,1.85),(17.25,1.35)]:
            B(light if k%2 else ivory,0,9.62,z,8,.76,h)
            if not k%2:stripe(10,z,h)
            for x in (-3.76,1.89 if not k%2 else 3.76):
                for s in S:L(steel,(x,10,z+s*(h/2-.32)),(x,10.09,z+s*(h/2-.32)),.103)
        panel(dark,10,7.25,18,23,4.16,3,2.5)
        panel(ivory,10.23,7.48,18,23,3.97,2.8)
        B(black,0,9.9,15.2,8.19,.56,2.49)
        for j in range(-2,3):
            box(glass,P(j*1.54,10.24,15.2),(1.39,.15,1.45),.012*sin(9*k+11*j))
            B(blue if (k+j)%4 else warm,j*1.54,10.33,15.79,1.23,.07,.105)
        B(steel,0,10.24,14.05,8.27,.43,.22)
        for s in S:
            L(steel,(s*3.45,10.22,17.65),(s*2.38,7.76,22.94),.17)
            B(dark,s*2.83,10.18,12.8,1.83,.21,.48)
            B(white,s*2.83,10.32,12.8,1.45,.15,.23)
        if k%2==0:
            def paint(coords):
                v=[P(x-.8,10.04,z+6.55) for x,z in coords]
                mesh(dark,v,[tuple(range(len(v)))])
            v=[(-.62,-2.06),(.62,-2.06),(1.09,-1.58),(1.09,1.58),(.62,2.06),(-.62,2.06),(-1.09,1.58),(-1.09,-1.58)]
            mesh(dark,[P(x*f-2.09,10.04,z*g+6.55) for f,g in [(1,1),(.43,.68)] for x,z in v],[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)])
            paint([(.48,-2.06),(1.22,-2.06),(2.5,1.46),(2.5,2.06),(.04,2.06),(.04,1.39),(1.76,1.39)])
            for j in range(11):B(dark,-3.03+.24*j,10.04,3.7,.1+.045*(j%3),.09,.43)
            B(dark,-.81,10.04,9.6,4.97,.1,.15)
            B(orange,-2.59,10.06,9.59,1.49,.14,.29)
            B(black,0,10.16,0,5.2,.51,2.11)
            B(steel,0,10.64,0,3.8,.72,1.52)
            for s in S:
                B(warm,s*2.31,10.51,0,.21,.14,1.58)
                B(dark,s*1.24,10.97,0,.38,.21,1.37)
            B(dark,-.67,10,-3.66,3.62,.31,4.71)
            B(light,-.67,10.24,-3.66,3.15,.33,4.19)
            B(glass,-.67,10.49,-2.72,2,.18,.77)
            for s in S:
                B(steel,-2.28,10.52,-3.71+s*1.45,.5,.32,.49)
            L(steel,(.48,10.5,-3.6),(.48,10.53,-4.63),.12)
            B(dark,0,10.66,-6.06,7.6,1.75,.33)
            rail(11.45,-5.89,3.62)
            grate(10.07,-9,4.1,8)
            if k in (2,6):
                for z in (-14,14):
                    B(dark,0,10.34,z,2.8,1.25,2)
                    L(copper,(0,10.92,z),(0,11.14,z),.88)
                    L(black,(0,11.14,z),(0,11.17,z),.66)
            grate(10,-18.6,3.59,11)
            B(orange,0,9.83,-21.64,8,.65,.58)
            for s in S:
                B(dark,s*2.35,5.1,28.4,.74,3.9,5.64)
                B(ivory,s*2.35,7.07,28.4,.62,.5,4.31)
                L(steel,(s*2.36,7.66,23),(s*2.36,6.88,28.4),.4)
            L(steel,(-3,4.6,28.4),(3,4.6,28.4),.49)
            root=group(root,P(0,4.6,28.4))
            for s in S:
                L(black,(s*.13,0,0),(s*1.87,0,0),1.4)
                L(orange,(s*1.87,0,0),(s*1.98,0,0),1.19)
                for j in range(4):B(steel,s,1.374*cos(j*pi/2),1.374*sin(j*pi/2),1.61,.13,.13)
            theta=0;d=48
            for j in range(round((DUR-12)*8)+1):
                t=12+j/8
                h=altitude(t)
                theta-=min((h-d)/1.4,1.52)
                key(root,'rotation_euler',(theta,0,0),t)
                d=h
        else:
            R=10*sqrt(2)
            def cyl(m,z,r,h):tube(m,P(0,R,z),r,h)
            for x in (-3.56,3.56):
                B(dark,x,10.22,7,.71,1,12.4)
                for z in (2,5.3,8.6,11.9):B(steel,x,10.89,z,.68,.61,.3)
                L(steel,(x,10.97,1.1),(x,10.97,12.62),.171)
                for r in (12,16):
                    L(steel,(x*.75,r,-16.32),(x*.6,r,-24.84),.18)
                    L(dark,(x*.75,r,-16.32),(x*.7,r,-21.81),.38)
                    L(orange,(x*.7,r,-21.31),(x*.7,r,-21.84),.41)
                L(steel,(x,11,4),(x,14,-5),.47)
                L(dark,(x,12.6,-.8),(x,15,-11),.62)
                L(copper,(x,13,-15),(x,13,-2.9),.18)
            grate(10,8,4.32,10)
            B(orange,0,10.14,11.38,4.3,.32,.78)
            B(dark,0,11,-11,6.71,5,16)
            for m,z,r,h in [(dark,-11,4,14),(steel,-17.2,4.14,.56),(orange,-15,4.06,.91),(ivory,-10.5,4.06,7.83),(dark,-18.57,3.2,2),(steel,-20,2.51,2.2),(rust,-22,2,3)]:
                cyl(m,z,r,h)
            for j in range(7):cyl(steel,-18.17-j*.48,3.27-j*.11,.15)
            panel(dark,17.93,10.21,-6,5,3.41,2.88,6)
            panel(ivory,18.22,10.29,-5,5.21,3.27,2.72)
            panel(orange,15.72,14.36,-1.72,.02,3.16,3)
            for s in S:
                L(steel,(s*2.76,18.22,-5),(s*2.41,10.48,5.23),.17)
                B(dark,s*2.19,17.95,-10.5,.64,.92,8.23)
                B(orange,s*2.19,18.45,-10.5,.47,.13,7.82)
                B(red,s*2.19,18.61,-6.62,.48,.22,.35)
            grate(18.17,-10.5,3.21,11)
            for z,r in [(-21.65,2.2),(-23,2.12),(-25,2.34),(-27.5,3.1),(-29.65,3.97)]:
                hoop(steel,P(0,R,z),r,.17)
            for j in range(16):
                u,v=cos(j*pi/8),sin(j*pi/8)
                def at(r,z):return r*u,R+r*v,z
                L(copper,at(3.26,-18.17),at(2.16,-21.86),.138)
                L(steel,at(2.16,-23.02),at(2.29,-25),.077)
                L(rust,at(2.29,-25),at(4,-30),.102)
            for m,profile in [(copper,[(2.14,-22.13),(2,-23.71),(2.26,-25.03),(3,-27.39),(4,-30),(3.76,-30)]),(rust,[(3.76,-30),(2.8,-27.39),(2,-25.03),(1.71,-23.71),(1.9,-22.13)])]:
                verts=[P(r*cos(i*pi/16),R+r*sin(i*pi/16),z) for r,z in profile for i in range(32)]
                mesh(m,verts,[(j+i,j+(i+1)%32,j+32+(i+1)%32,j+32+i) for j in range(0,len(verts)-32,32) for i in range(32)])
    root=None
vehicle()
def pad():
 global root
 root=ground
 R=random.Random(337); U=R.uniform; S=(-1,1)
 def rail(x,y,z,dx,dy,n):
    for h in (.57,1.12): beam(yellow,(x,y,z+h),(x+dx,y+dy,z+h),.053,6)
    for i in range(n+1): tube(yellow,(x+i*dx/n,y+i*dy/n,z+.55),.055,1.1,6)
 def girder(m,x,y,z,dx,dy,w,h,r,n,dz=0):
    d=V((dx,dy,dz))/n; up=V((0,0,h)); side=V((-dy,dx,0)).normalized()*w*.5
    for s in S:
      a=V((x,y,z))+side*s
      for u in [V((0,0,0)),up]:
        beam(m,a+u,a+u+n*d,r,8)
        for i in range(n+1): beam(m,a+u+i*d,a+u+i*d-side*2*s,r*.61,6)
      for i in range(n):
        p=a+i*d
        beam(m,p+up*(i%2),p+d+up*(1-i%2),r*.69,8)
        beam(m,p,p+up,r*.6,6)
      beam(m,a+n*d,a+n*d+up,r*.7,6)
 def cable(m,a,b,r,sag=0):
    p=V(a)
    for j in range(1,13):
      f=j/12;q=V(a).lerp(V(b),f)-V((0,0,sag*4*f*(1-f)))
      beam(m,p,q,r,8); p=q
 def deck(x,y,w,l):
    box(concrete,(x,y,3),(w,l,9))
    box(wet,(x,y,7.76),(w+.3,l+.3,.52))
 def slide(dt,t,u):
    global root
    root=group(ground)
    bake(root,"location",lambda v: V(dt)*(clamp_release(v) if t==CLAMP else 1-gantry_extension(v)),t,u,1)
 deck(0,70,170,100)
 girder(dark,-34,31,65,68,0,10,8,.92,10)
 girder(steel,-34,30,51,68,0,8,6,.55,12)
 for z in (57,73):
    box(dark,(0,30,z),(69,12,.55));rail(-34,24,z+.28,68,0,25)
    for x in range(-30,31,6):box(warm,(x,23.9,z),(1.3,.1,.23))
 slide((0,16,0),5.7,8)
 girder(orange,0,12,51,0,23,6,5,.44,5)
 box(steel,(0,23,53.6),(5.6,21,3));box(dark,(0,12,54),(7,2,5))
 for s in S:
    rail(3*s,12,56,0,22,8);cable(black,(3*s,12,53),(4*s,28,52),.28,5)
 root=ground
 for s in S:
    x=34*s
    deck(53*s,-16.2,64,72)
    for i in range(8):
      y=-48+i*9
      box(steel,(s*21,y,5),(1.6,8.85,9))
      box(dark,(s*20,y,5),(1.5,1,12))
      tube(rust,(s*20,y,10.5),1,1)
      tube(white,(s*20,y,11),.45,.32)
      box(yellow,(s*23,y,8.06),(.28,6,.06))
      for j in (26,37,48,59,70,81):
        if i==0:
          tube(dark,(s*j,-52,3),2.7,9)
          tube(rust,(s*j,-52,6),2.76,1.2)
    rail(22*s,-51,8,0,68,24)
    for j,m in enumerate([light,dark,copper,steel]):
      a=(24+j*1.6)*s
      beam(m,(a,-51,9),(a,25,9),.58)
      beam(m,(a,-51,9),(a,-53,3),.61)
      for y in range(-49,25,7):beam(dark,(a,y,9),(a,y+.32,9),.7)
    for y in range(-46,25,8): box(steel,(26*s,y,8.23),(7,1,.4))
    for y in (0,30):
      box(concrete,(x,y,10),(14,14,5))
      box(dark,(x,y,12.6),(15,15,.88))
    box(dark,(x,32,44),(5,8,71))
    for i,m in enumerate((steel,rust,light,steel)):
      tube(m,(x+s*(i*1.3-2),27,45),.58,69)
    for j in S:
      a=x+6*j
      for y in (24,36):
        box(steel,(a,y,45),(1.9,1.9,66))
        box(dark,(a,y-1,45),(.75,.15,66))
        tube(rust,(a,y,12),1.72,4)
        for z in range(13,77,8):
          if y==24:beam(light,(a,y,z),(a-12*j,y,z+8),.53,8)
          beam(steel,(a,y,z),(a,60-y,z+8),.41,8)
      beam(steel,(a,-5,13),(a,-4,50),1)
      beam(steel,(a,5,13),(a,24,50),1.28)
      beam(dark,(a,-5,31),(a,24,51),1.55)
      for z in (20,30,40):beam(rust,(x+6*j,-5,z-7),(x-6*j,-5,z+3),.55)
      for z in range(14,45,6):
        box(dark,(a,-5,z),(2.6,2.6,.72));box(warm,(a,-6.35,z),(.45,.2,.24))
      girder(steel,a,0,45,0,25,2.1,6,.51,4)
      cable(black,(a,-1,51),(a,24,76),.19,.7)
      tube(copper,(a+1.3*j,-5,30),.31,31)
      beam(steel,(a,-5,50),(a,-5,61),.12)
      tube(beacon,(a,-5,61),.24,.64)
    for i in range(9):
      z=13+8*i
      box(dark,(x,30,z),(16,15,1)); rail(x-8,22.5,z+.5,16,0,7)
      box(orange if i in (3,7,8) else steel,(x,22.4,z),(16,.27,.78))
      box(warm,(x,22.24,z),(3,.13,.21))
      if i<8:
        for j in (0,1):
          h=z+4*j
          a=x+s*(7.3+j)
          box(steel,(a,26+j*8,h),(3.5,3,.5))
          beam(yellow,(a+s,26,h+1+j*4),(a+s,34,h+5-j*4),.08,6)
          for k in range(16):box(light,(a,26+k*.5,h+j*4+(.25-.5*j)*k),(1.8,.57,.18))
    box(light,(x,30,78),(14,14,6));box(glass,(x,29,79),(14.2,14,2))
    for j in range(-6,7,2):box(steel,(x+j,21.98,79),(.15,.2,2))
    for i in range(3):
      h=6+i*3; a=x+s*(i*4-4)
      tube(steel,(a,32,81+h/2),.15,h);tube(beacon,(a,32,81+h),.32,.7)
    box(dark,(x,0,48),(13,13,8))
    for j in S:
      box(orange,(x+5*j,-6.6,48),(2,1,8))
      for y in (-2.8,2.8):
        z=48+j*2
        beam(dark,(s*31,y,z),(s*48,y,z),1.16)
        beam(rust,(s*30,y,z),(s*32,y,z),1.32)
    slide((s*16,0,0),7.5,9.5)
    girder(orange,14*s,0,46,17*s,0,5.6,4,.51,5)
    for j in S:
      for y in (-2.8,2.8): beam(light,(s*14,y,48+j*2),(s*31,y,48+j*2),.66)
      cable(black,(s*15,j*3,47),(s*29,j*3,46),.24,3)
    box(dark,(14*s,0,48),(4,8,7));box(steel,(11.5*s,0,48),(1,7,6))
    box(orange,(14*s,-4,48),(2,.4,7))
    box(white,(14*s,-4.24,48),(.38,.18,4))
    root=ground
 deck(0,164.3,460,88)
 deck(0,270,142,122.8)
 box(concrete,(-430,165,5),(410,26,5.7))
 box(wet,(-430,165,7.95),(410,24,.24))
 for y in (156,174):
    beam(steel,(-640,y,9),(-222,y,9),.86)
    for x in range(-630,-230,30):
      tube(dark,(x,y,1),3.5,11)
      box(yellow,(x,165,8.15),(19,.43,.14))
 for x,y,w,l in [(0,165,452,17),(0,264,16,123)]+[(66*s,51,16,207) for s in S]:
    box(black,(x,y,8.09),(w,l,.12))
    a=w>l
    for i in range(-int(max(l,w)/2),int(max(l,w)/2),9):
      box(light,(x+a*i,y+(1-a)*i,8.2),(4 if a else .44,.44 if a else 4,.12))
      if U(0,1)<.24:
        X=x+i*a+4*(1-a); Y=y+i*(1-a)+4*a
        box(R.choice((steel,rust,yellow)),(X,Y,9.5),(6 if a else 2.5,2.5 if a else 6,2.4))
        box(ivory,(X+4*a,Y+4*(1-a),9.15),(2.6,2.6,2))
        box(glass,(X+4*a,Y+4*(1-a),10.55),(2.3,2.3,.84))
 for s in S:
    for x,y,r,h in [(49,68,8,33),(32,68,5,27),(45,91,11,20),(18,98,12,22)]+[(a,b,13,26) for a in (88,122,156) for b in (134,191)]:
      x*=s
      tube(light,(x,y,8+h*.5),r,h,32)
      for z,m,f in [(9,dark,2),(h+5,rust,3),(h+8,steel,.6)]:
        tube(m,(x,y,z),r+.27,f,32)
      tube(steel,(x,y,h+9),r*.6,2)
      tube(white,(x,y,h+10),.57,.78)
      tube(dark,(x,y-r,9+h/2),.64,h+2)
      beam(dark,(x,y-r,h+10),(x,y,h+10),.64)
    for y in (240,295):
      x=42*s
      h=U(14,42)
      box(steel,(x,y,8+h/2),(50,49,h))
      box(light,(x,y,8+h),(52,51,1.3))
      for z in range(13,int(h+8),6):
        box(glass,(x,y,z),(50.3,49.4,2))
        for i in range(-19,20,8):box(warm,(x+i,y-24.8,z),(3,.25,.93))
      for j in range(5):box(dark,(x-16+8*j,y,h+10),(6,26,4))
    for x,y,h in [(79,76,42),(199,185,66)]:
      x*=s
      for z in range(8,h,7):
        for j in S:beam(orange,(x+3*j,y+5,z),(x-3*j,y+5,z+7),.57,8)
      for a in S:
        beam(rust,(x+9*a,y-4,8),(x+3*a,y,h),1.32)
        beam(steel,(x+3*a,y+5,8),(x+3*a,y,h+8),1.2)
      box(dark,(x,y,h+11),(11,13,6));box(orange,(x,y,h+15),(12,15,3))
      girder(yellow,x,y+15,h+16,10*s,-57,4,4,.4,12,8)
      beam(steel,(x,y,h+16),(x,y,h+32),.68)
      for j in S:
        beam(dark,(x,y,h+32),(x+10*s+j*1.7,y-42,h+28),.23)
        beam(dark,(x+j,y-28,h+23),(x+j,y-28,23),.11)
      box(orange,(x,y-28,22),(4,2,2));tube(beacon,(x,y,h+32),.46,1)
    for j in range(32):
      box(concrete,(s*318,U(230,237)+9*j,1),(U(16,28),12,U(4,8)),U(-.21,.21))
    for x,y in [(142,19),(264,-90),(172,296)]:
      root=group(ground,(x*s,y+U(-50,50),0),U(-2,2))
      box(black,(0,0,.8),(10,31,5))
      box(rust,(0,0,2),(10.2,31.2,1))
      box(light,(0,-7,5),(8,11,5))
      box(glass,(0,-7,7),(8.2,11.2,1.5))
      box(steel,(0,-7,8),(9,12,.71))
      tube(dark,(0,-8,11),.4,8)
      tube(red,(0,-8,15),.44,.54)
      for i in (1,8):box(R.choice((steel,rust,dark)),(0,i,4.3),(8,6,2))
 root=ground
pad()
root=group(ground,(-90,-130,0),radians(-35))
box(wet,(0,34,8),(15,89,2))
for j in (-1,1):
 for h in (9.6,10.2):beam(yellow,(j*7,-10,h),(j*7,78,h),.068)
 for i in range(-9,79,3):
  tube(steel,(j*7,i,9.6),.063,1.24)
  if i%12==0:
   tube(concrete,(j*5,i,3),1,11);tube(dark,(j*6.6,i,10.15),.145,2.3);tube(warm,(j*6.6,i,11.4),.145,.28)
  box(yellow,(j*2.6,i,9.014),(.13,2,.02))
 for i in range(3):beam([steel,copper,dark][i],(j*(4+i),-10,9.47),(j*(4+i),78,9.47),.42)
for j in (-1,1):
 l=lightobj('POINT',(j*22,-6,49),0,(1,.18,.015),1,ground)
 bake(l,'energy',lambda t:flash(t)*115,5,16,1)
root=None
for i in range(8):
 a=i*pi/4;u,v=cos(a),sin(a)
 for x,d,m in [(2.45,1,dark),(3.08,.23,steel)]:
  box(m,(u*x,v*x,0),(d,1.74 if x<3 else 1.15,240000),a)
 for j in (-1,1):tube(copper if i%2 else light,(u*2.75-v*j*.79,v*2.75+u*j*.79,0),.12,240000,8)
tube(black,(0,0,0),1.92,1150000,16)
for i in range(4):
 a=i*pi/2
 root=group(ground,(0,0,0),a)
 for z in range(111,5000,168):
  box(orange,(2.92,0,z),(.21,1.71,1.5));box(light,(2.94,0,z-1.7),(.2,1.71,.32))
def makegeo(name,m,verts,faces,parent,smooth=False,bevel=0):
 data=b.data.meshes.new(name);data.from_pydata(verts,[],faces);data.materials.append(m);o=obj(data,parent)
 if smooth:data.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
 if bevel:
  a=o.modifiers.new('Arris','BEVEL');a.width=bevel;a.segments=2;a.angle_limit=.65;a.harden_normals=True
 return o
def coast():
 global root
 sea=mat('Current');p=node('BsdfPrincipled');q=node('TexCoord').outputs['Object']
 phase=value(lambda t:t,0,30,30);dis=vm('ADD',q,out('CombineXYZ',phase,mul(-.5,phase),0))
 dist=node('CameraData').outputs[2]
 band=noise(vm('MULTIPLY',dis,(.38,1,1)),.59,4)
 wave=add(band,mul(.36,noise(vm('MULTIPLY',dis,(1,.4,1)),3.1,2)))
 setin(p,'Normal',out('Bump',ramp(dist,1600,60,.015,.42),.32,wave))
 setin(p,0,rgb(add(mul(.25,band),mul(.69,noise(q,.0015,5))),(.001,.033,.108,1),(.008,.288,.292,1)))
 setin(p,'Roughness',add(.11,mul(.14,band)));setin(p,'Metallic',.24)
 sh=out('MixShader',ramp(vm('LENGTH',q),12000,28700),fog(p.outputs[0]),out('BsdfTransparent'))
 root=ground;mesh(finish(sea,sh),[(i,j,0) for i,j in [(-34000,-34000),(34000,-34000),(34000,34000),(-34000,34000)]],[(0,1,2,3)])
 hill=mat('Forest');q=node('TexCoord').outputs['Object'];z=node('SeparateXYZ',q).outputs[2]
 forest=rgb(noise(q,.018,6,.64),(.003,.013,.009,1),(.086,.154,.039,1))
 col=rgb(ramp(z,0,14),(.45,.358,.245,1),forest)
 leaf=node('BsdfPrincipled',scalev(col,add(.25,noise(q,.13,4))))
 setin(leaf,'Normal',out('Bump',.58,3,noise(q,.18,4)))
 finish(hill,fog(leaf.outputs[0]))
 from mathutils.noise import fractal
 rng=random.Random(247)
 for X,Y,w,h,top in [(-8300,0,8400,15500,1380),(3800,6500,5850,4330,1110),(6800,-5400,4900,2600,580),(-2800,-5400,2900,1400,233)]:
  n=312 if top>900 else 138
  vv=[]
  for i in range(n):
   for j in range(n):
    u=i/(n-1)*2-1;v=j/(n-1)*2-1
    x=X+w*(u+rng.uniform(-.004,.004));y=Y+h*(v+rng.uniform(-.004,.004))
    f=fractal((x/2350,y/2350,32),.85,2.18,7)
    z=top*(1-u*u-v*v-.18+f*.55)*(1+.2*f)
    vv.append((x,y,min(z,hypot(x,y)*.34-179)))
  makegeo("Escarpment",hill,vv,[(i,i+n,i+n+1,i+1) for i in range(n*(n-1)) if i%n<n-1],ground,True)
 for i in range(46):
  a=rng.uniform(-2,2);d=rng.uniform(630,3600);root=group(ground,(d*cos(a),d*sin(a),0),a)
  for j in range(4):
   w=rng.uniform(13,34);h=rng.uniform(9,38);box(concrete,(j*40,0,h*.4),(w,53,h));box(light, (j*40,0,h*.9),(w,53,1))
  box(dark,(64,0,-1),(179,73,6))
coast()
def orb(m,xyz,axes,parent=None,sub=2):
 import bmesh
 bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
 me=b.data.meshes.new(m.name);bm.to_mesh(me);bm.free();me.materials.append(m)
 o=obj(me,parent,xyz);o.scale=axes;return o
def mist(density,lum=1):
 m=mat('Sea spray');q=out('TexCoord');d=vm('LENGTH',vm('SUBTRACT',q,(.5,.5,.5)))
 n=noise(q,6.25,5,.65);curl=noise(q,24,2)
 body=add(n,mul(.39,sub(curl,.5)))
 rho=mul(density,ramp(d,.485,.33),ramp(sub(body,mul(.91,d)),.154,.286))
 bounce=scalev((.51,.73,1),mul(rho,lum,add(.53,mul(.61,node('SeparateXYZ',q).outputs[2]))))
 return finish(m,None,out('AddShader',out('VolumeScatter',(.96,.98,1,1),rho,.39),emit(bounce)))
def puff(m,parent,path,start,end,rot=(0,0,0)):
 o=orb(m,(0,0,0),(1,1,1),parent,3);o.rotation_euler=rot
 for i,k in enumerate(('location','scale')):bake(o,k,lambda t:path(t)[i],start,end,1)
 key(o,"scale",(.001,)*3,start-.22);key(o,"scale",(.001,)*3,end+.43)
rng=random.Random(48123);U=rng.uniform
for j in range(2):
 cloud=mist([.0025,.00125][j],1.18)
 for i in range(19):
  a=(i+.38*j)*2.4;d=U(3000,11800);rad=U(1190,3470)
  o=orb(cloud,(cos(a)*d,sin(a)*d,U(4600,8800)+j*1800),(rad,rad*U(.49,1.17),U(1520,3550) if not j else U(710,1630)),ground,3)
  o.rotation_euler=(0,U(-.43,.43),a)
for i in range(14):
 m=mist(U(.00047,.00121),1.19)
 x=U(-1830,1830);y=U(-1970,1970);z=U(8110,12480)
 orb(m,(x,y,z),(U(1330,2660),U(1200,2300),U(610,1520)),ground,3).rotation_euler.y=U(-.32,.32)
spray=mist(.027,.76);thin=mist(.011,.85)
for i in range(15):
 t0=20.45+.247*i;x,y=U(-66,77),U(-60,69)
 puff(thin,None,lambda t:((x+13*(t-t0),y,380*(t0-t)),(87,53,22)),t0-.4,t0+.4,(.21,.27,i))
for j in (-1,1):
 for k in range(5):
  t0=5.7+k*.7+j*.11
  def purge(t):
   u=max(.001,t-t0);return (j*(11+6*u),-4*u,-1-u*4),(5*u,2*u,3*u)
  puff(spray,None,purge,t0,t0+1.4)
 for i in range(7):
  a=i*.5;start=10.91+i*.091
  def deluge(t):
   u=max(.001,t-start);v=u**.72
   return (j*(9+19*v+6*sin(a)),7-18*v*a,3+3*v),(17*v,13*v,8*v)
  puff(spray,ground,deluge,start,14,(.24,a*.3,a))
 for i in (-1,1):
  puff(thin,None,lambda t:((j*14,i*13,13-6*(t-17)),tuple(.001+v*ease(16.6,17.14,t)*(1-ease(17.16,18.08,t)) for v in (18,13,6))),16.5,18.2,(0,j*-.5,0))
def exhaust(jet=False):
 m=mat('Hydrogen');q=out('TexCoord');v=vm('SUBTRACT',q,(.5,.5,0));X,Y,Z=node('SeparateXYZ',v).outputs
 h=sub(1,Z);r=vm('LENGTH',out('CombineXYZ',X,Y,0))
 phase=value(lambda t:4*t,0,41,24);n=noise(vm('ADD',q,out('CombineXYZ',0,0,phase)),5,3)
 pressure=value(lambda t:exp(-altitude(t)/16100),12,32)
 cells=mul(pressure,M('SINE',mul(42,h,add(.63,mul(.37,pressure)))))
 rad=add(.129,mul(h,sub(.307,mul(.2,pressure))))
 edge=add(sub(rad,r),mul(.133,sub(n,.5)))
 outer=mul(ramp(edge,-.04,.06),ramp(h,1,.05))
 core=mul(ramp(add(edge,mul(.024,cells)),.01,.105),ramp(h,.75,.04))
 col=rgb(core,(.35,.68,1,1) if jet else (.074,.24,1,1),(.75,.96,1,1) if jet else (1,.48,.085,1))
 power=mul(outer,add(.18,mul(core,add(1.78,mul(1.37,cells)))),.65 if jet else 1.43)
 return finish(m,None,emit(col,power))
for i in range(4):
 x=10*(-1 if i&1 else 1);y=10*(-1 if i&2 else 1)
 def flame(t):
  f=engine_throttle(t,i);w=.005+f*(11+3*ease(22,31,t));h=.01+f*(29+1.5*sin(t*36+i))
  return (x,y,-29-h),(w,w,h)
 def plume(m,path,t0,t1,rotation=(0,0,0)):
  o=makegeo('Jet',m,[(a,d,e) for e in (-1,1) for a,d in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7)]+sides(4),None)
  o.rotation_euler=rotation
  for k,name in enumerate(('location','scale')):bake(o,name,lambda t:path(t)[k],t0,t1,1)
 plume(exhaust(),flame,10,32.5)
 l=lightobj('POINT',(x,y,-31),0,(1,.405,.107),3)
 bake(l,'energy',lambda t:engine_throttle(t,i)*(27500+55000*(1-ease(12,14,t))+3200*sin(44*t+i)),10,33,1)
 hot=lamp((1,.27,.055),lambda:value(lambda t:20*engine_throttle(t,i)+ease(29,32,t)*2*(1-ease(32,33.72+.2*i,t)),10,35,1))
 root=None;tube(hot,(x,y,-28.85),3.26,.34,48)
 j=x/10
 def jet(t):
  v=rcs_events(t,(i%2)^(i//2));h=.01+10*v;d=.01+4*v
  return (j*(11+h),0,14*y/10),(d,d,h)
 plume(exhaust(True),jet,32,40,(0,-j*pi/2,0))
def worldmap():
 n=1536;Z=np.zeros((n,n),np.float32);gen=np.random.default_rng(1901)
 y,x=np.mgrid[-1:1:n*1j,-1:1:n*1j].astype('f')
 z=np.sqrt(np.maximum(0,1-x*x-y*y))
 lon=np.degrees(np.arctan2(x,z))+9;lat=np.degrees(np.arcsin(y))
 def field(x,y,scale,octaves):
  f=Z.copy()
  for i in range(octaves):
   a=gen.standard_normal((512,512),dtype=np.float32)
   u=x*scale;v=y*scale;ix=np.floor(u).astype('i');iy=np.floor(v).astype('i')
   u-=ix;v-=iy;u=u*u*(3-2*u);v=v*v*(3-2*v)
   def row(j):return mix(a[j%512,ix%512],a[j%512,(ix+1)%512],u)
   f+=mix(row(iy),row(iy+1),v)*.62**i;scale*=2.1
  return f
 a=field(x,y,19,6);d=field(x+1,y,9,7)
 L=lon+.83*a;B=lat+.71*d
 land=Z.copy().astype(bool)
 for poly in [
 [(-17,15),(-15,24),(-9,30),(-6,36),(10,37),(12,33),(20,31),(24,32),(33,31),(35,24),(43,12),(51,11),(48,5),(42,-1),(40,-12),(35,-19),(35,-24),(26,-34),(18,-35),(12,-18),(14,-11),(9,0),(10,4),(0,5),(-9,4),(-16,11)],
 [(43,-25),(44,-16),(50,-12),(49,-23),(45,-26)],
 [(-10,36),(-9,44),(-2,44),(-5,48),(3,51),(10,55),(13,54),(21,57),(24,60),(14,57),(7,58),(4,61),(14,68),(29,71),(41,67),(74,75),(130,73),(126,23),(105,2),(91,22),(80,8),(70,22),(58,26),(50,30),(57,23),(52,16),(42,13),(34,30),(36,36),(29,36),(23,40),(24,34),(16,42),(11,45),(17,38),(13,37),(7,44),(3,42),(-1,37)],
 [(-6,50),(-4,59),(1,53),(1,51)],[(-11,51),(-7,55),(-6,52)],[(-25,64),(-14,66),(-14,64),(-22,63)],
 [(-80,10),(-64,10),(-50,2),(-35,-6),(-41,-18),(-48,-25),(-57,-38),(-66,-55),(-73,-53),(-76,-19),(-83,-5)],
 [(-77,8),(-96,15),(-110,22),(-130,50),(-103,69),(-66,66),(-52,46),(-70,40),(-82,28)],
 [(-54,59),(-73,80),(-24,83),(-20,70)],[(32,41),(35,45),(41,44),(41,42)],[(49,38),(53,37),(54,46),(48,46)]]:
  inside=land&False
  for (a0,b0),(a1,b1) in zip(poly,poly[1:]+poly[:1]):
   if b0!=b1:inside^=((B>b0)!=(B>b1))&(L<a0+(B-b0)*((a1-a0)/(b1-b0)))
  land^=inside
 u=x+.026*d;v=y+.045*a
 for xx,yy,k in [(-.64,.39,5),(.44,-.57,-4),(-.39,-.38,-4),(.27,.66,3),(-.19,.24,4),(.73,.18,4)]:
  dx=x-xx;dy=y-yy;t=k*np.exp(-43*(dx*dx+dy*dy))
  u+=dx*(np.cos(t)-1)-dy*np.sin(t);v+=dy*(np.cos(t)-1)+dx*np.sin(t)
 weather=field(u,v,13,7)+field(u,v,65,4)*.51+.56*np.cos(v*26)
 dry=np.clip(1.4-abs(abs(lat+3*d+2*a)-23)/12,0,1)
 storm=np.clip(.74*(weather+.03)-.46*dry*land,0,1)
 rgba=np.stack([land,dry,storm,1+Z],axis=-1).astype('f')
 im=b.data.images.new('Biosphere',n,n,alpha=False);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(rgba.ravel());im.pack()
 return im
atlas=worldmap()
def sphere(m,r):
 n=384
 verts=[(r*sin(a)*cos(d),r*sin(a)*sin(d),r*cos(a)) for a in np.linspace(.00001,pi/2+.2,124) for d in np.arange(n)*tau2/n]
 ob=makegeo('Gaia',m,verts,[f for i in range(123) for f in sides(n,n*i)],base,True)
 ob.visible_shadow=False
def globe(layer):
 m=mat('Strata');q=vm('NORMALIZE',node('TexCoord').outputs['Object'])
 cosi=M('MAXIMUM',0,vm('DOT_PRODUCT',q,solar_direction(0)));day=ramp(cosi,-.06,.25,.08,1)
 eye=vm('DOT_PRODUCT',q,node('NewGeometry').outputs['Incoming'])
 edge=ramp(eye,.57,0)
 if layer==2:
  glow=mul(ramp(eye,0,.126),ramp(eye,.185,.11),day,value(lambda t:ease(15500,99000,altitude(t)),24,31))
  return sphere(finish(m,out('MixShader',mul(glow,.9),out('BsdfTransparent'),emit(rgb(ramp(eye,.034,.126),(.009,.156,.92,1),(.043,.84,2.5,1)),add(.22,cosi)))),R+54400)
 uv=vm('ADD',scalev(q,.5),(.5,.5,0))
 land,sand,cloud=node('SeparateXYZ',out('TexImage',uv,image=atlas)).outputs
 detail=noise(q,142,6,.645);fine=noise(q,1490,4,.58)
 weather=mul(ramp(add(cloud,mul(.87,sub(detail,.52))),.05,.95),ramp(vm('LENGTH',vm('SUBTRACT',q,(0,0,1))),.002,.009))
 if layer:
  a=add(mul(.62,weather),mul(.8,ramp(add(detail,mul(.16,cloud)),.53,.698)))
  a=mul(a,value(lambda t:ease(11700,16600,altitude(t)),22,26),ramp(vm('LENGTH',vm('SUBTRACT',q,(0,0,1))),.0018,.007))
  bright=mul(add(.46,mul(2,fine)),add(.35,mul(2.41,cosi)),day)
  return sphere(finish(m,out('MixShader',a,out('BsdfTransparent'),emit((.82,.922,1,1),bright))),R+8800)
 soil=rgb(sand,(.067,.14,.084,1),(.66,.428,.204,1))
 terrain=scalev(soil,add(.29,mul(detail,1.15)))
 refl=vm('REFLECT',scalev(solar_direction(0),-1),q)
 glint=powr(M('MAXIMUM',0,vm('DOT_PRODUCT',refl,node('NewGeometry').outputs['Incoming'])),49)
 water=vm('ADD',rgb(detail,(.001,.024,.113,1),(.011,.145,.33,1)),scalev((1,.82,.56),mul(.76,glint)))
 col=rgb(land,water,terrain)
 surface=scalev(col,mul(sub(1,mul(.42,weather)),add(.085,mul(2.34,cosi))))
 color=vm('ADD',surface,scalev((.08,.41,1),mul(day,add(.064,mul(.84,powr(edge,4))))))
 sphere(finish(m,fog(emit(color))),R)
for i in range(3):globe(i)
hub=group()
def hubpos(t):
 d=G-altitude(t)
 return (0,0,116+d/(1+d/250000))
bake(hub,'location',hubpos,29,40,.25)
rotor=group(hub)
bake(rotor,'rotation_euler',lambda t:(0,0,station_rotation(t)),0,45,12)
root=hub
for z,w,r0,r1,m in [(-12,126,4,15,dark),(-37,46,14,22,steel),(-66,17,14,26,ivory),(-54,4,14,27,orange),(5,38,13,39,black),(5,27,17,46,steel),(50,53,10,22,ivory),(89,44,4,13,dark),(112,7,4,17,orange)]:
 ring(m,(0,0,z),r0,r1,w,64)
for i in range(16):
 a=i*pi/8;root=group(hub,rz=a)
 box(steel,(24,0,-40),(6,3,63))
 beam(orange,(26,0,-72),(26,0,-29),1.48)
 box(blue,(25,0,-75),(2,3,.61))
 box(light,(22,0,49),(6,6,48))
 for z in range(32,72,6):box(warm,(25.15,0,z),(.38,4,1.6))
 if i%2==0:
  root=group(root)
  bake(root,'location',lambda t:(7*(1-ease(38.9,40.4,t)),0,0),38,41)
  box(steel,(12,0,-77),(7,5,17));box(orange,(9,0,-83),(5,5,4));box(white,(10,0,-85.1),(2,4,.4))
root=rotor
for rad,w,z,h,m in [(45,13,3,52,dark),(158,9,0,6,steel),(469,12,0,7,dark),(538,17,0,48,steel),(572,55,0,34,black),(603,11,0,55,dark),(603,12,19,6,orange),(603,12,-19,6,orange),(617,6,0,6,steel)]:
 ring(m,(0,0,z),rad,rad+w,h,192)
solar=alloy('cells',(.022,.051,.178),.55,.21,False)
for i in range(48):
 a=pi*i/24;root=group(rotor,rz=a);z=U(6,14)
 for j in (-1,1):
  for k in range(3):
   x=553+21*k
   box(ivory if (i+k)%5 else orange,(x,0,22*j),(19,66,z))
   for y in [-24,0,24]:box(steel,(x,y,23*j),(20,2,z+2))
   box(dark,(x,0,(23+z/2)*j),(9,48,1.4))
   for y in range(-20,21,5):box(warm if rng.random()<.55 else blue,(x,y,(24+z/2)*j),(5,3,1.2))
  beam(light,(527,-34,j*21),(527,34,-j*21),2)
  box(light,(611,31*j,0),(25,9,61));box(orange,(619,31*j,0),(12,10,15))
  beam(steel,(625,28*j,0),(625,48*j,0),3)
 for j in range(-4,5):box(blue if j%2 else warm,(619,j*6,1),(7,2,3))
 for j in (-1,1):
  box(steel,(542,0,j*31),(13,76,2))
  box(dark,(541,0,j*33),(11,39,3))
  for k in (-1,1):
   box(orange,(534,k*22,j*27),(12,5,18))
   box(warm,(535,k*18,j*33),(6,2,2))
  beam(steel,(533,0,j*23),(452,j*59,0),2.1)
 if i%4==0:
  for j in (-1,1):
   for h in (-1,1):
    y=10*j;z=16*h
    beam(light,(39,y,z),(548,y,z),3.8)
    for k in range(12):
     x=46+41*k
     beam(steel,(x,y,z),(x+41,y,-z),2.6)
     beam(dark,(x,y,z),(x,-y,z),2.3)
     beam(orange if k%4==0 else steel,(x,y,z),(x+41,-y,z),1.53)
   for x in (121,261,417,509):
    box(dark,(x,0,0),(23,47,44));box(orange,(x,0,0),(12,49,46))
    box(white,(x,j*23,22),(15,4,2))
  for j in (-1,1):
   beam(copper,(188,j*8,0),(445,j*141,0),2)
   beam(steel,(325,j*10,0),(523,j*107,0),2.2)
  for x in range(87,488,58):beam(ivory,(x,0,0),(x+56,0,0),9,16)
 if i%6==0:
  for j in (-1,1):
   beam(steel,(609,j*19,0),(780,j*19,0),3)
   for k in range(5):
    x=643+30*k
    box(solar,(x,j*45,0),(27,83,3))
    for y in range(6,87,13):box(steel,(x,j*y,2),(27,1.2,.5))
    box(light,(x,j*3,0),(28,2,4))
  box(red,(782,0,0),(6,54,5))
 elif i%3==0:
  for k in range(6):box(light,(509,k*9-23,6),(65,6,4))
 if i%4==2:
  beam(dark,(569,0,15),(569,0,69),7)
  tube(orange,(569,0,56),11,6)
  for j in (-1,1):beam(light,(569,0,66),(569,j*32,43),2)
  tube(red,(569,0,70),3,4)
for j in (-1,1):
 l=lightobj("POINT",(j*19,-23,-83),22000,(.24,.66,1),4,hub)
root=ground
for j in range(6):
 for k in (-1,1):
  beam(steel,(k*(22+j*2),-43,8),(k*(22+j*2),-43,10),.28)
  beam(yellow,(k*(22+j*2),-43,10),(k*(21+j*2),-43,10.4),.25)
for (par,m),(verts,faces) in batches.items():
 makegeo(m.name,m,verts,faces,par,False,.022 if m in (ivory,light,steel,concrete,dark,orange,copper,glass) else 0)
for action in b.data.actions:
 for fc in action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1)
os.makedirs("build",exist_ok=True)
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('build/scene.blend'))
