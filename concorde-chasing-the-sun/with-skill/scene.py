import bpy as B, os,sys
from math import *
from mathutils import Vector as V,Euler
sys.path.insert(0,os.getcwd())
sys.dont_write_bytecode=True
from timing import *
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene; D=B.data; r=sc.render
r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=H; r.resolution_percentage=100
sc.frame_start=1; sc.frame_end=N_FRAMES; r.fps=FPS
r.use_motion_blur=True; r.motion_blur_shutter=.5
r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGB'; r.image_settings.compression=15
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
p=B.context.preferences.addons['cycles'].preferences; cy=sc.cycles
for backend in ('OPTIX','CUDA','HIP','METAL'):
    if backend not in [u[0] for u in p.get_device_types(B.context)]:continue
    p.compute_device_type=backend;p.refresh_devices()
    if any(d.type==backend for d in p.devices):
        for d in p.devices:d.use=d.type==backend
        cy.device='GPU';break
cy.samples=48; cy.seed=SEED; cy.use_animated_seed=False
cy.use_adaptive_sampling=True;cy.adaptive_min_samples=8;cy.adaptive_threshold=.029
cy.max_bounces=8;cy.diffuse_bounces=3;cy.glossy_bounces=4;cy.transmission_bounces=6;cy.transparent_max_bounces=8;cy.volume_bounces=2
cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_use_gpu=cy.device=='GPU';sc.view_layers[0].cycles.use_denoising=True
R=radians; Z=(0,0,0); X=(pi/2,0,0); Y=(0,pi/2,0); rng=np.random.default_rng(SEED)
def obj(n,data=None,loc=Z,pa=None,rot=Z):
    o=D.objects.new(n,data);sc.collection.objects.link(o)
    o.parent=pa;o.location=loc;o.rotation_euler=rot
    return o
craft=obj('001 • Toulouse');field=obj('Gando');land=obj('Sahara')
def mesh(n,v,f,m,pa=craft,sm=True,b=0,loc=Z,rot=Z):
    d=D.meshes.new(n); d.from_pydata(v,[],f)
    o=obj(n,d,loc,pa,rot)
    if m:d.materials.append(m)
    if sm:d.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    if b:
        k=o.modifiers.new('Edge','BEVEL');k.width=b;k.segments=3;k.angle_limit=.65;k.harden_normals=True
    return o
def skin(n,rows,m,pa=craft,loop=True,caps=False,**kw):
    l=len(rows[0]);v=sum(rows,[]);f=[(i+j,i+(j+1)%l,i+l+(j+1)%l,i+l+j) for i in range(0,len(v)-l,l) for j in range(l if loop else l-1)]
    if caps:f+=[tuple(reversed(range(l))),tuple(range(len(v)-l,len(v)))]
    return mesh(n,v,f,m,pa,**kw)
def box(loc,d,m,b=.01,pa=craft,rot=Z,n='Panel'):
    x,y,z=[i/2 for i in d]
    return skin(n,[[(a,c,h) for a,c in ((-x,-y),(x,-y),(x,y),(-x,y))] for h in (-z,z)],m,pa,caps=True,b=b,sm=False,loc=loc,rot=rot)
def ring(l=48):return [(cos(t*tau/l),sin(t*tau/l)) for t in range(l)]
def lathe(loc,rings,m,rot=Z,pa=craft,n='Collar',l=48):
    return skin(n,[[(a*u,a*v,z) for u,v in ring(l)] for z,a in rings],m,pa,loc=loc,rot=rot)
def cyl(loc,a,d,m,rot=Z,pa=craft,b=.002,l=32):
    h=d/2;b=min(b,a*.3,h*.6)
    return lathe(loc,[(-h,0),(-h,a-b),(-h+b,a),(h-b,a),(h,a-b),(h,0)],m,rot,pa,l=l)
def tor(loc,a,b,m,rot=Z,pa=craft,l=48):
    return lathe(loc,[(b*v,a+b*u) for u,v in ring(12)+[(1,0)]],m,rot,pa,l=l)
def line(pts,b,m,pa=craft):
    d=D.curves.new('Conduit','CURVE');d.dimensions='3D';d.bevel_depth=b;d.bevel_resolution=2;d.materials.append(m)
    s=d.splines.new('POLY');s.points.add(len(pts)-1)
    for q,pt in zip(s.points,pts):q.co=(*pt,1)
    return obj('Line',d,Z,pa)
def label(txt,loc,h,m,rot=X,pa=craft,w=1):
    d=D.curves.new(txt,'FONT');d.body=txt;d.size=h;d.align_x='CENTER';d.align_y='CENTER';d.materials.append(m);d.resolution_u=6
    o=obj(txt,d,loc,pa,rot);o.scale.x=w;return o
def lamp(n,t,loc,c,E,size,pa=None):
    d=D.lights.new(n,t);d.energy=E;d.color=c
    if t=='SUN':d.angle=size
    elif t=='AREA':d.shape='DISK';d.size=size
    else:d.shadow_soft_size=size
    o=obj(n,d,loc,pa)
    if t!='POINT':o.rotation_euler=V(loc).to_track_quat('Z','Y').to_euler()
    return o
def rgb(h):
    if not isinstance(h,str):return h
    return tuple(((i/255+.055)/1.055)**2.4 if i>10 else i/3294.6 for i in bytes.fromhex(h))+(1,)
def node(k,*args,out=0,**props):
    a=tree.nodes.new('ShaderNode'+k)
    for k,y in props.items():setattr(a,k,y)
    for i,y in enumerate(args):
        if y!=None:link(a.inputs[i],y)
    return a if out==None else a.outputs[out]
def link(i,y):
    if isinstance(y,B.types.NodeSocket):tree.links.new(y,i)
    else:i.default_value=rgb(y)
def mat(n):
    global tree
    m=D.materials.new(n);m.use_nodes=True;m.cycles.emission_sampling='NONE'
    tree=m.node_tree;tree.nodes.clear()
    return m,node('OutputMaterial',out=None)
def math(k,*x):return node('Math',*x,operation=k)
def mul(a,b):return math('MULTIPLY',a,b)
def add(a,b):return math('ADD',a,b)
def sub(a,b):return math('SUBTRACT',a,b)
def power(a,b):return math('POWER',a,b)
def sat(x):return node('Clamp',x)
def sq(x):return mul(x,x)
def vec(x,y,z):return node('CombineXYZ',x,y,z)
def xyz(v):return node('SeparateXYZ',v,out=None).outputs
def vm(k,x,y):return node('VectorMath',x,y,operation=k,out=1 if k=='DOT_PRODUCT' else 0)
def mix(t,a,b,k='MIX'):return node('MixRGB',t,a,b,blend_type=k)
def noise(v,s,d=4,out=0):
    a=node('TexNoise',v,out=None);a.inputs['Scale'].default_value=s;a.inputs['Detail'].default_value=d
    return a.outputs[out]
def ramp(x,*colors):
    a=node('ValToRGB',x);c=a.node.color_ramp;c.elements.remove(c.elements[1])
    for i,(p,col) in enumerate(colors):
        e=c.elements.new(p) if i else c.elements[0];e.position=p;e.color=rgb(col)
    return a
def emit(c,i=1):return node('Emission',c,i)
def basic(c,me=0,ro=.35,glow=0,bump=0):
    m,o=mat(c);p=node('BsdfPrincipled',out=None);link(o.inputs[0],p.outputs[0])
    for k,a in [('Base Color',c),('Metallic',me),('Roughness',ro),('Coat Weight',.18),('Emission Color',c),('Emission Strength',glow)]:link(p.inputs[k],a)
    if bump:
        u=node('TexCoord',out='Object');v=noise(u,5,3)
        link(p.inputs['Normal'],node('Bump',.15,bump,v))
        link(p.inputs['Roughness'],add(ro-.09,mul(v,.18)))
        link(p.inputs[0],mix(mul(v,.12),c,'615954'))
    return m
def glass(c,trans):
    m,o=mat(c);p=node('BsdfGlass',c,.025,1.46)
    link(o.inputs[0],node('MixShader',trans,p,node('BsdfTransparent','FCFDFE')))
    return m
def glow(c,E):
    m,o=mat(c);s=emit(c,E);link(o.inputs[0],s)
    return m,s.node.inputs[1]
white=basic('EBEAE6',.16,.25,bump=.0012);al=basic('B2B5B6',.65,.34,bump=.001)
blue=basic('1B3B7A',.24,.26); red=basic('C8282B',.2,.28);black=basic('171C20',.17,.41,bump=.0005)
metal=basic('A4A8A9',.89,.21,bump=.0004);steel=basic('595961',.77,.33);rubber=basic('212027',.04,.63)
titan=basic('736051',.8,.29,bump=.001);dark=basic('090C10',.1,.55);panel=basic('414C50',.4,.4,bump=.0005)
window=basic('162936',.49,.145);quartz=glass('E2F4FF',.88);winds=glass('A6C9E0',.22)
cream=basic('FFE2AC',.2,.36,.66);amber=basic('FF9735',.17,.3,2);green=basic('67FF98',.22,.3,2)
beacon=[glow(c,8)[0] for c in ('FF1410','19FF67','FFFCEA')]
# Native curves hold shutter guard samples at each cut.
def key(id,k,points):
    path=id.path_from_id(k) if id!=id.id_data else k
    owner=id.id_data;ad=owner.animation_data_create()
    if not ad.action:ad.action=D.actions.new(owner.name)
    a=np.array([(f,*v) if isinstance(v,(tuple,list,V,Euler,np.ndarray)) else (f,v) for f,v in points])
    for j in range(1,a.shape[1]):
        if np.ptp(a[:,j])<1e-10 and a.shape[1]>2:
            getattr(id,k)[j-1]=a[0,j];continue
        c=ad.action.fcurves.new(path,index=j-1);p=c.keyframe_points;p.add(len(a))
        p.foreach_set('co',a[:,[0,j]].astype('f').ravel())
        for q in p:q.interpolation='CONSTANT' if k=='hide_render' else 'LINEAR'
        c.update()
        ad.action_slot=ad.action.slots[0]
def anim(o,k,a,b,fn,step=2):
    key(o,k,[(f,fn(f)) for f in list(range(a,b,step))+[b]])
def turn(o,i,a,b,degrees):
    anim(o,'rotation_euler',a,b,lambda f:tuple(R(degrees)*ease(a,b,f) if j==i else 0 for j in range(3)))
def spline(table,t):
    j=min(len(table)-2,max(0,sum(t>=v[0] for v in table)-1));u,v=table[j:j+2]
    a=table[max(0,j-1)];b=table[min(len(table)-1,j+2)];dt=v[0]-u[0];x=(t-u[0])/dt
    return [p+(q-p)*x*x*(3-2*x)+dt*x*(1-x)*((1-x)*(q-l)/(v[0]-a[0])-x*(r-p)/(b[0]-u[0])) for p,q,l,r in zip(u[1:],v[1:],a[1:],b[1:])]
stations=[(0,.028,.032,-.38),(1,.21,.24,-.34),(3,.57,.59,-.27),(6,.94,.97,-.18),(8,1.19,1.19,-.07),(9.4,1.34,1.38,.01),(11,1.425,1.48,.015),(13,1.44,1.5,0),(20,1.44,1.5,0),(36,1.44,1.5,0),(42,1.43,1.49,0),(45,1.34,1.38,.08),(48,1.09,1.13,.23),(52,.744,.74,.38),(55,.395,.41,.48),(56.24,.14,.135,.49)]
hinge=obj('Droop snoot',None,(0,24,-.23),craft)
anim(hinge,'rotation_euler',336,621,lambda f:(R(-12.5+7.5*ease(342,424,f)+5*ease(564,621,f)),0,0))
def hull(s,t):
    w,h,z=spline(stations,s)
    return w*sin(t)*(1-.035*max(0,-cos(t))),31-s,z+h*cos(t)
ports=[15,19,23,27,31]
def loft(a,b,pa=craft,skip=0):
    ts=np.linspace(skip,tau-skip,129)
    rows=[[V(hull(s,t))-pa.location for t in ts] for s in np.linspace(a,b,max(3,ceil((b-a)*4)+1))]
    o=skin('Pressure hull',rows,white,pa,False);d=o.data
    for m in [al,red,blue,black,winds]:d.materials.append(m)
    for q in d.polygons:
        x,y,z=q.center+pa.location;s=31-y
        q.material_index=1 if z<-.62 else 2 if .04<z<=.13 and 9<s<50 else 3 if .13<z<.49 and 10<s<49 else 0
        if 5.25<s<10.55 and z>.36:
            q.material_index=5 if 7.75<s<10.25 and .48<z<1.13 and abs(x)>.18 and abs(s-9)>.115 else 4
    k=o.modifiers.new('Skin','SOLIDIFY');k.thickness=-.032
loft(0,7,hinge);a=7
for s in ports:
    r0=.362;loft(a,s-r0);loft(s-r0,s+r0,skip=.252)
    for side in (-1,1):
        rows=[]
        for v in np.linspace(-r0,r0,65):
            ang=asin(sqrt(max(0,r0*r0-v*v))/1.44)
            rows.append([hull(s+v,side*t) for t in np.linspace(ang,.252,8)])
        skin('Coaming',rows,white,loop=False)
    a=s+r0;y=31-s
    lathe((0,y,1.5),[(-.135,.405),(-.15,.324),(-.13,.308),(.006,.317),(.036,.334),(.038,.38),(.012,.421),(-.046,.423)],metal)
    tor((0,y,1.514),.325,.013,black);tor((0,y,1.528),.384,.006,white)
    lathe((0,y,1.504),[(-.006,.326),(.002,.305),(.012,.18),(.014,0)],quartz)
    for u,v in ring(16):
        for z in (1.538,1.354):cyl((.357*u,y+.357*v,z),.012,.006,steel,l=8)
loft(a,56.24)
for s in [1.55,5.26,6.96,7.02,10.55,11.4,*range(13,46,2),47,49,51,54,55.8]:
    if s in ports:continue
    pa=hinge if s<7 else craft
    line([V(hull(s,t))-pa.location for t in np.linspace(0,tau,97)],.009 if s<8 else .005,steel if s<8 else al,pa)
visor=obj('Visiere',None,(0,.2,.51),hinge)
turn(visor,0,606,649,-19)
rows=[[V(hull(s,t))+V((0,.01,.025))-hinge.location-visor.location for t in np.linspace(-1.11,1.11,63)] for s in np.linspace(6.85,9.56,23)]
# Pivot below the windscreen while recessed.
for row in rows:
    for v in row:v.rotate(Euler((R(19),0,0)))
vis=skin('Slots',rows,black,visor,False);vis.data.materials.append(window)
for q in vis.data.polygons:
    if 9<=q.index//62<20 and 4<abs(q.index%62-30.5)<21:q.material_index=1
for t in (-1.1,0,1.1):
    line([hull(s,t) for s in np.linspace(7.5,10.5,13)],.028,black)
for side in (-1,1):
    rot=(pi/2,0,side*pi/2)
    for s in np.arange(16,42,.55):
        x=side*(hull(s,1.37)[0]+.01);y=31-s
        for mat0,a,dx in [(al,.142,0),(window,.118,.011)]:
            o=cyl((x+side*dx,y,.278),a,.018,mat0,Y,b=.004,l=20);o.scale.y=.68
    for s in (12.1,43):
        line([(side*1.446,31-s+u*.455,.08+v*1.02) for u,v in [(1,.92),(.86,1),(-.86,1),(-1,.92),(-1,-.92),(-.86,-1),(.86,-1),(1,-.92),(1,.92)]],.014,steel)
    label('CONCORDE',(side*1.425,14.2,.594),.7,blue,rot,w=1.54)
    label('AEROSPATIALE    •    BAC',(side*1.44,14.25,-.24),.244,black,rot)
    label('Eclipse 73',(side*1.452,17.42,.023),.28,blue,rot)
    cyl((side*1.46,18.43,.035),.36,.025,blue,Y)
    tor((side*1.49,18.43,.035),.289,.029,amber,Y)
    line([(side*1.52,18.8,.21),(side*1.52,18.07,-.13)],.033,white)
    for i in range(10):
        line([(side*1.425,17-i*2.04,z) for z in (-.35,.39)],.004,al)
fin=[(1.04,38,54,.41),(1.55,39,53.3,.34),(2.17,41,52.84,.295),(6.9,48.65,52.2,.119),(7.15,49,52.21,.106)]
def foil(z,a,b,w,m):
    return [(w*sin(t),31-(a+b)/2+(b-a)*cos(t)/2,z) for t in np.linspace(0,tau,m,endpoint=False)]
skin('Vertical stabiliser',[foil(*f,84) for f in fin],white,caps=True)
for s in [-1,1]:
    for z,m in [(5.4,blue),(5.78,white),(6.16,red)]:
        rows=[]
        for h in (z-.191,z+.191):
            a,b,w=spline(fin,h)
            rows.append([(s*(x+.013),y,h) for x,y,h in foil(h,a,b,w,84)[:43]])
        skin('Tricolore',rows,m,loop=False)
    label('F-WTSS',(s*.28,-17.78,4.19),1.04,black,(pi/2,0,s*pi/2),w=1.18)
    line([(s*.2,-20,2),(s*.105,-20.5,7)],.016,steel)
    line([(s*.66,-18,.42),(s*.38,-24,.29)],.052,al)
cyl((0,-25.27,.5),.097,.12,beacon[2],X)
box((0,-20,-.45),(.62,3.5,.82),al,.25)
net=[(0,13.48,47.10),(1.44,19.58,47.1),(2.6,24.78,47.1),(4.4,30.98,47.1),(6.4,35.23,47.1),(8.8,39.08,47.1),(10.8,41.98,47),(12.2,43.68,46.5),(12.8,44.53,45.6)]
def wing(x,t,sg):
    a,b=spline(net,x);c=b-a;u=(1-cos(t))*.5
    return (x*sg,31-a-u*c,-.475-.24*(x/12.8)**4-.125*exp(-((x-9)/3)**2)*(1-u)+.007*c*sin(pi*u)+(.017*c+.039)*sin(t)*(1.25-.63*u))
for s in (-1,1):
    xs=np.linspace(1.018,12.8,129)
    skin('Ogive',[[wing(x,t,s) for t in np.linspace(0,tau,112,endpoint=False)] for x in xs],white,caps=True)
    for t in (.09,1.54,2.38,3.8,5.99):
        line([wing(x,t,s) for x in xs],.015 if t==.09 else .008,al if t!=2.38 else steel)
    for x in (3.3,5.75,8.55,10.6,12.16):
        line([wing(x,t,s) for t in np.linspace(0,tau,85)],.009,al)
    for x,l in [(3.36,3.5),(7.31,4.28),(10.9,2.68)]:
        a,b=spline(net,x);z=wing(x,pi,s)[2]
        e=obj('Elevon',None,(s*x,31-b+.11,z),craft)
        box((0,-.22,0),(l,.57,.083),white,.032,e)
        box((s*.29*l,-.03,-.115),(.19,1.3,.2),al,.074,e)
        anim(e,'rotation_euler',390,2450,lambda f:(R(-9*ease(390,440,f)+8*ease(447,515,f)+s*sin(f*.018)*2),0,0),12)
    cyl((s*12.766,-14.04,-.694),.085,.29,beacon[int(s>0)],X)
label('F-WTSS',(-8.44,-13.32,-.976),1.17,blue,(pi,0,0),w=1.4)
def powerkeys(s,k):
    key(s,'default_value',[(333.4,0)]+[(f,k*heat(f)) for f in range(334,710,3)])
core,hot=glow('FF8036',9);powerkeys(hot,3.4)
def flame(color,radius,energy):
    m,o=mat(color);u=node('TexCoord',out='Generated');x,y,z=xyz(u)
    a=noise(vm('MULTIPLY',u,(3,.8,3)),4)
    env=mul(power(y,1.55),mul(add(.99,math('SINE',add(mul(y,27),a))),a))
    s=node('Value');powerkeys(s.node.outputs[0],energy)
    link(o.inputs[0],node('AddShader',node('BsdfTransparent'),emit(color,mul(mul(s,env),radius))))
    return m
jets=[flame(c,a,4) for c,a in [('FF751D',.47),('2359FF',1.07)]]
for s in (-1,1):
    x=s*5.88
    for k in (-1,0,1):
        box((x+1.673*k,-10.8,-1.396),(.166,12.3,1.71),al,.063)
    for z in (-.67,-2.18):box((x,-10.8,z),(3.51,12.4,.2),white,.066)
    for z in (-.72,-2.128):box((x,-4.63,z),(3.51,.18,.204),metal,.05)
    for k in (-1,1):
        q=x+k*.833
        box((q,-7.21,-1.43),(1.61,.21,1.46),dark)
        ramp0=obj('Inlet ramp',None,(q,-4.72,-.83),craft)
        box((0,-1.16,0),(1.49,2.32,.12),steel,.023,ramp0);turn(ramp0,0,646,886,19)
        for y in (-8,-11,-14.5,-16.54):
            box((q,y,-2.278),(1.61,.032,.014),steel)
        box((q,-16.44,-1.42),(1.66,1.89,1.74),steel,.31)
        P=(q,-17.41,-1.44)
        for m,r0,h in [(dark,.781,.1),(steel,.732,.174),(black,.684,.204),(core,.575,.21)]:
            cyl(P,r0,h,m,X,b=.022,l=56)
        tor((q,-17.53,-1.44),.617,.038,titan,X)
        for i,(u,v) in enumerate(ring(24)):
            box((q+.727*u,-17.45,-1.44+.727*v),(.183,.61,.077),titan if i%2 else steel,.012,rot=(0,-atan2(v,u)-pi/2,0))
        for j in (-1,1):
            lid=obj('Clamshell',None,(q,-16.65,-1.44+j*.801),craft)
            skin('Titanium',[[((.818-.08*a)*sin(t),-a,j*((.82-.076*a)*cos(t)-.801)) for t in np.linspace(-.97,.97,31)] for a in (0,.97,1.11)],titan,lid,False)
            anim(lid,'rotation_euler',331,725,lambda f:(R(j*(5-10*heat(f))),0,0))
        for i,m in enumerate(jets):
            rows=[];phase=q*9
            for a in np.linspace(0,1,73):
                h=(.615-i*.193)*(1-a**1.7)*(.875+.135*cos(phase+a*35))
                rows.append([(q+h*u,-17.54-a*(7.4+.56*sin(phase)-i*1.77),-1.44+h*v+.1*a*sin(phase+18*a)) for u,v in ring(22)])
            o=skin('Reheat',rows,m);o.visible_shadow=False
            key(o,'hide_render',[(1,1),(333.5,0),(521,1),(629,0),(709,1)])
        a=lamp('Combustion','POINT',(q,-18.44,-1.4),(1,.22,.058),95,.52,craft)
        key(a.data,'energy',[(333.5,0)]+[(f,110*heat(f)*(1+.13*sin(q+f*2))) for f in range(334,710)])
def pitch(f):return R(10*ease(395,452,f)-7*ease(493,613,f)-2*ease(627,779,f))
def bank(f):return R(5*ease(480,555,f)-16*ease(614,760,f)+12*ease(763,890,f)-16*ease(990,1092,f)+20*ease(1095,1257,f)-14*ease(1400,1680,f)+20*ease(1838,1942,f)-24*ease(1960,2200,f)+23*ease(2270,2470,f))
anim(craft,'rotation_euler',390,2521,lambda f:(pitch(f),bank(f),0))
def runway(f):return -(.57+4.43*cos(pitch(f))+5*sin(pitch(f))+.23*ease(431,450,f)+.0046*max(0,f-446)**2)
def dist(f):return .018*max(f-330,0)**2
anim(field,'location',330,550,lambda f:(0,-dist(f),runway(f)))

for s in (-1,0,1):
    main=abs(s);a=.57 if main else .405;w=.32 if main else .225
    x=s*3.48;y=-5 if main else 19;z=-.61 if main else -.73
    d=5+z-a;piv=obj('Trunnion',None,(x,y,z),craft)
    anim(piv,'rotation_euler',461,533,lambda f:(R((-19 if main else -90)*ease(462,528,f)),R(92*s*ease(472,534,f)),0))
    box((x-s*.97,y,z-.19),((3.25 if main else .83),2.59 if main else 3.8,.29),dark,.095)
    cyl((0,0,-1.33),.153,2.61,al,pa=piv)
    cyl((0,0,-2.76),.106,1.77,metal,pa=piv)
    for h in (.55,1.95,2.54,2.98,3.46):cyl((0,0,-h),.181,.108,steel,pa=piv)
    for u in (-1,1):
        line([(0,u*.93,0),(0,u*.66,-1.2),(.01,0,-2.59)],.081,al,piv)
        line([(.127*u,0,0),(.174*u,.16,-2.74),(.197*u,.29,-3.09),(u*.115,.07,-d)],.023,rubber,piv)
    truck=obj('Bogie',None,Z,piv)
    anim(truck,'location',389,525,lambda f:(0,0,-d-.23*ease(431 if main else 395,450 if main else 424,f)+.53*ease(469,525,f)))
    if main:anim(truck,'rotation_euler',391,505,lambda f:(-pitch(f)*(1-ease(451,502,f)),0,0))
    box((0,0,.06),(.26,1.6 if main else .28,.268),steel,.059,truck)
    for v in ((-.65,.65) if main else (0,)):
        cyl((0,v,0),.119,.87 if main else .56,al,Y,truck)
        for j in (-1,1):
            wheel=obj('Wheel',None,(j*(w+.018),v,0),truck)
            lathe(Z,[(w*u,a*h) for u,h in [(-.49,.44),(-.52,.78),(-.39,.95),(-.22,1),(.22,1),(.39,.95),(.52,.78),(.49,.44)]],rubber,Y,wheel)
            for h in (-.21,0,.21):tor((w*h,0,0),a-.003,.008,black,Y,wheel)
            cyl(Z,a*.523,w*1.08,al,Y,wheel,b=.028)
            tor((j*w*.56,0,0),a*.362,a*.062,steel,Y,wheel)
            cyl((j*w*.59,0,0),a*.158,.092,metal,Y,wheel)
            for u,k in ring(8):cyl((j*w*.55,a*.231*u,a*.231*k),.031,.023,black,Y,wheel,l=8)
            anim(wheel,'rotation_euler',330,536,lambda f:(-(dist(min(f,446))+4.176*max(f-446,0))/a,0,0),1)
    for j in (-1,1):
        w0=1.45 if main else .479
        door=obj('Gear door',None,(x-.99*s+j*w0,y-(0 if main else 1.71),-1.028 if main else -1.38),craft)
        box((-j*w0*.5,0,0),(w0,2.77 if main else 4.31,.088),al,.025,door)
        for v in (-.8,.8):box((-j*w0*.5,v,.06),(.76*w0,.069,.065),steel,.014,door)
        anim(door,'rotation_euler',515,549,lambda f:(0,R(-j*83*(1-ease(520,549,f))),0))
bumper=obj('Bumper',None,(0,-19.6,-.68),craft);turn(bumper,0,473,521,-87)
cyl((0,0,-.49),.09,.98,metal,pa=bumper);cyl((0,0,-1),.23,.25,rubber,Y,bumper)
deck=obj('Flight deck',None,(0,20.53,0),craft)
box((0,.12,0),(2.54,.21,.93),panel,.044,deck)
box((0,.04,.481),(2.39,.38,.064),black,.029,deck)
def screw(p,pa):cyl(p,.008,.009,metal,X,pa,l=8)
def gauge(x,z,a,title,nums,idx,pa=deck):
    base=obj(title,None,(x,0,z),pa)
    box(Z,(a*2.12,.041,a*2.18),black,.021,base)
    for i in (-1,1):
        for j in (-1,1):screw((a*.901*i,-.024,a*.923*j),base)
    for rad,width,y,m in [(.966,.055,-.037,steel),(.89,.038,-.045,metal),(.846,.036,-.048,black),(.826,.021,-.05,amber)]:tor((0,y,0),rad*a,width*a,m,X,base)
    cyl((0,-.038,0),.822*a,.026,dark,X,base)
    n=len(nums)-1
    for i in range(5*n+1):
        t=R(-132+264*i/(n*5));u,v=sin(t),cos(t)
        major=i%5==0
        box((u*a*.733,-.052,v*a*.733),(a*(.026 if major else .011),.002,a*(.126 if major else .066)),amber if i>4.53*n else cream,0,base,(0,t,0))
        if major:label(str(nums[i//5]),(u*a*.557,-.053,v*a*.557),a*(.147 if n>6 else .172),cream,X,base)
    label(title,(0,-.052,-.306*a),a*.146,cream,X,base)
    arm=obj('Needle',None,(0,-.059,0),base)
    line([(0,0,-a*.153),(0,0,.67*a)],.018*a,cream,arm)
    box((0,0,a*.568),(a*.037,.003,a*.142),amber,0,arm)
    cyl((0,-.062,0),a*.111,.011,metal,X,base)
    cyl((0,-.069,0),a*.068,.006,black,X,base)
    lathe(Z,[(-.065,.86*a),(-.075,.676*a),(-.077,0)],quartz,(-pi/2,0,0),base)
    def dial(f):
        m=.95*ease(334,650,f)+.75*ease(647,709,f)+.19*ease(709,876,f)+.16*ease(881,955,f)
        val=(m/2.5 if idx==0 else (26+101*(m/2.05)**2)/150 if idx==1 else .46+.27*sin(idx+f*.003))
        return (0,R(-132+264*val),0)
    anim(arm,'rotation_euler',1,995,dial,12)
    if idx in (0,1):
        box((0,-.052,-a*.508),(.545*a,.003,.177*a),panel,.002,base)
        for txt,vis in zip([('0.00','2.05'),('026','127')][idx],(0,1)):
            o=label(txt,(0,-.055,-a*.507),a*.18,amber,X,base)
            key(o,'hide_render',[(1,vis),(941,1-vis)])
gauge(0,.144,.176,'MACH',['0','.5','1','1.5','2','2.5'],0)
gauge(.353,.144,.135,'T° C',[0,25,50,75,100,125,150],1)
for i,(x,z) in enumerate([(-.369,.154),(-.692,.132),(.674,.132),(-.654,-.18),(.66,-.182)]):
    gauge(x,z,.143,['KNOTS','FEET','RPM','CLIMB','P.S.I.'][i],list(range(10)),i+3)
for i in range(26):
    x=.079*(i-12.5)
    box((x,-.015,.376),(.072,.043,.046),black,.005,deck)
    box((x,-.039,.376),(.056,.005,.025),[amber,panel,red,black,green,panel][i%6],.003,deck)
    for j in range(2):cyl((x,-.053,-.345-j*.054),.018,.085,steel,X,deck)
for j in (-1,1):
    box((.79*j,-1.29,-.48),(.53,.64,.219),rubber,.1,deck)
    box((.79*j,-1.57,.01),(.598,.208,.978),black,.094,deck)
    for k in [-1,1]:box((.79*j+.146*k,-1.445,.05),(.062,.037,.84),steel,.017,deck)
box((0,-.261,-.427),(.466,.56,.373),steel,.05,deck)
for i in range(4):
    x=(i-1.5)*.093
    box((x,-.274,-.237),(.045,.443,.01),dark,.004,deck)
    a=obj('Olympus 593',None,(x,-.263,-.328),deck)
    box((0,0,.143),(.028,.031,.26),metal,.006,a)
    box((0,0,.255),(.086,.084,.075),black,.024,a)
    label(str(i+1),(0,-.043,.253),.049,cream,X,a)
    anim(a,'rotation_euler',177,256,lambda f:(R(26-55*ease(180+i,251+i,f)),0,0))
    x=(.28+i*.058)
    cyl((x,-.021,-.14),.025,.044,metal,X,deck)
    sw=obj('Reheat',None,(x,-.045,-.14),deck)
    cyl((0,-.037,0),.009,.075,metal,X,sw)
    box((0,-.071,0),(.027,.019,.03),red,.006,sw)
    t=194+28*(i//2);anim(sw,'rotation_euler',t-5,t+3,lambda f:(R(39-78*ease(t-4,t+2,f)),0,0),1)
    box((x,-.019,-.246),(.044,.018,.021),amber,.004,deck)
label('R E H E A T',(.363,-.019,-.068),.035,cream,X,deck)
for i in range(3):
    for j in range(5):cyl((-.46+.068*i,-.028,-.057-.054*j),.019,.077,metal if i==1 else black,X,deck)
def point(n,loc,E,a,pa,c=(1,.42,.139)):return lamp(n,'POINT',loc,c,E,a,pa)
point('Map',(-.41,-.44,.32),5,.198,deck)
point('Amber',(.427,-.38,.1),4,.164,deck)
point('Glareshield',(0,0,.538),8,.25,deck)
light=point('Glass',(-1,-.78,.64),4,.093,deck,(.48,.73,1))
anim(light,'location',167,997,lambda f:(.79*sin(.026*f),-.83,.538),6)
lab=obj('CNRS',None,Z,craft)
box((0,8,-1.056),(2.22,22,.159),panel,pa=lab)
for j in (-1,1):box((.59*j,8,-.966),(.078,21,.073),metal,pa=lab)
for y in np.arange(-.5,18,1):
    tor((0,y,0),1.399,.048,al,X,lab)
    for j in (-1,1):
        box((1.098*j,y,.659),(.123,1,.118),steel,.013,lab)
        box((1.026*j,y,.626),(.022,.75,.045),amber,.01,lab)
for i,s in enumerate(ports):
    y=31-s;side=(-1)**i
    for rad,h,z,m in [(.21,1.02,-.04,steel),(.221,.07,.397,metal),(.25,.099,.501,black),(.23,.062,.578,al),(.198,.02,.611,window),(.268,.235,-.431,al)]:
        cyl((0,y,z),rad,h,m,pa=lab)
    for z in np.arange(-.25,.251,.079):tor((0,y,z),.214,.009,titan,pa=lab)
    for j in (-1,1):
        box((.311*j,y,-.225),(.054,.115,1.51),metal,.012,lab)
        box((.305*j,y,-.933),(.214,.349,.092),al,.013,lab)
        cyl((.267*j,y,.176),.089,.174,metal,Y,lab)
        for z in np.arange(-.85,.5,.105):screw((.311*j,y-.06,z),lab)
        line([(.31*j,y,-.49),(.38*j,y-.13,-.527),(.409*j,y-.474,-.862),(j*.667,y-.79,-.92),(j*.96,y-1.043,-.22)],.019,rubber,lab)
    tor((0,y,1.342),.351,.039,titan,pa=lab)
    P=obj('Telemetrie',None,(side*.843,y-1.16,-.25),lab,(0,0,-side*.46))
    box(Z,(.677,.491,1.441),steel,.025,P)
    for j in range(6):
        z=-.58+.23*j
        box((0,-.252,z),(.64,.041,.214),panel,.012,P)
        if j==4:
            box((0,-.283,z),(.343,.045,.201),black,.042,P)
            box((0,-.308,z),(.295,.015,.169),basic('164838',.37,.26,.43),.029,P)
            line([(.135*t,-.324,z+.026*sin(14*t+i)+.027*cos(4*t)) for t in np.linspace(-1,1,72)],.002,green,P)
        for a in range(8):
            if j==4 and 0<a<7:continue
            x=(a-3.5)*.078
            cyl((x,-.296,z-.027),.027,.049,metal if j%2 else black,X,P)
            box((x,-.281,z+.042),(.031,.011,.019),amber if (a*j+i)%4 else red,.003,P)
    for h,a,z,m in [(.77,.251,-.48,metal),(.066,.271,-.29,titan),(.065,.272,-.742,titan),(.136,.156,-.056,metal),(.129,.077,.056,blue)]:
        cyl((-side*.72,y+.45,z),a,h,m,pa=lab,b=.031)
    line([(-side*.72,y+.45,.122),(-side*.69,y+.35,.308),(-side*.414,y+.243,.295),(0,y,.19)],.031,black,lab)
    point('Work lamp',(.537,y-.667,.43),15,.19,lab)
    point('Scope',(-.498,y-1.62,.572),7,.23,lab)
    point('Quartz',(.066,y,.974),3,.164,lab,(.46,.682,1))
def drive(points):
    v=node('Value');key(v.node.outputs[0],'default_value',points);return v
def night(f):return ease(1012,1250,f)-ease(1996,2142,f)
def skyphase():return drive([(f,night(f)) for f in range(1000,2151,6)])
def height():return drive([(1,0),(438,0),(516,.085),(556,.27),(660,.64),(790,1),(2272,1),(2520,.79)])
def direction(f):
    t=R(58+3*ease(1,1300,f)+1.7*ease(1500,2200,f))
    a=-1.24+.06*ease(900,2240,f)
    return V((sin(a)*cos(t),cos(a)*cos(t),sin(t)))
sun=lamp('Sol','SUN',(-4,1,7),(1,.801,.563),5,R(.59))
anim(sun,'rotation_euler',1,2520,lambda f:direction(f).to_track_quat('Z','Y').to_euler(),36)
key(sun.data,'energy',[(1,6),(500,6),(817,5.2),(990,5),(1100,3.4),(1152,.09),(1996,.09),(2038,2.45),(2080,5.9),(2520,4.5)])
for p,c,e in [((-11,-4,12),(.55,.707,1),1.37),((12,4,-6),(1,.417,.186),.352),((7,12,-5.1),(.485,.729,1),1.82)]:
    l=lamp('Limb','SUN',p,c,e,.42)
    key(l.data,'energy',[(1,.21),(910,.266),(1158,e),(1996,e),(2080,.22)])
def zen(x,h,n):
    d=sat(add(x,mul(h,.073)))
    return mix(n,mix(h,ramp(d,(0,'FFEAC6'),(.081,'FDBB79'),(.26,'82B7D9'),(1,'21488C')),ramp(d,(0,'FFE0AB'),(.016,'F5CE8D'),(.044,'67BBD2'),(.102,'1E65AB'),(.24,'122F6B'),(.64,'0E1644'),(1,'0E1942'))),ramp(d,(0,'F87529'),(.014,'E55D33'),(.033,'AF4951'),(.058,'6A4979'),(.095,'433769'),(.19,'231E48'),(.48,'171734'),(1,'13102C')))
world=sc.world=D.worlds.new('Airglow');world.use_nodes=True;world.cycles.sampling_method='MANUAL';world.cycles.sample_map_resolution=256
tree=world.node_tree;tree.nodes.clear()
v=node('TexCoord',out='Generated');vx,vy,vz=xyz(v);h=height();n=skyphase()
lightpath=node('LightPath',out=None).outputs
sky=zen(vz,h,n)
cir=vm('MULTIPLY',v,(5,5,18))
ribbon=sat(mul(4.7,sub(noise(cir,1.33,6),.522)))
sky=mix(mul(sub(1,n),mul(.46,mul(ribbon,sat(mul(6,sub(.26,vz)))))),sky,'FFE6C2')
stars=node('TexVoronoi',v,out=None);stars.inputs['Scale'].default_value=32
dots=mul(n,mul(sat(mul(91,sub(.025,stars.outputs[0]))),sat(mul(7,sub(vz,.25)))))
sky=mix(1,sky,mix(dots,(0,0,0,1),(1.5,1.34,1.18,1)),'ADD')
def dot(v,w):return vm('DOT_PRODUCT',v,w)
def axis(k):
    def basis(f):
        d=direction(f);ri=V((d.y,-d.x,0)).normalized()
        return [d,ri,ri.cross(d)][k]
    return vec(*[drive([(f,basis(f)[i]) for f in range(1,2550,36)]) for i in range(3)])
dp=dot(v,axis(0));ds=math('DIVIDE',1,math('MAXIMUM',.001,dp))
enlarge=drive([(1,.00463),(1240,.00463),(1274,.066),(1357,.081),(1441,.083),(1442,.078),(1719,.075),(1996,.072),(2080,.061),(2140,.00463)])
def unit(k):return math('DIVIDE',mul(dot(v,axis(k)),ds),enlarge)
u,w=unit(1),unit(2)
def distance(x,y):return math('SQRT',add(sq(x),sq(y)))
rad=distance(u,w)
N=1536
a=np.linspace(-5,5,N,dtype='f');xx,yy=np.meshgrid(a,a);rr=np.hypot(xx,yy);th=np.arctan2(yy,xx)
def bell(x):return np.exp(-x*x)
t=np.maximum(rr-1,0)
def brush(a,lo,count):
    return sum(np.sin(a*rng.integers(lo,lo*3)+rng.random()*tau) for i in range(count))/sqrt(count)
ridge=.006*brush(th,24,13)+.003*brush(th,89,20)
bri=(1.21+.24*brush(th,7,10)+.139*brush(th,64,22))
K=(4.4*np.exp(-13*t)+.67*np.exp(-3.75*t))*bri
for al0,w0,h0,bend in [(.11,.32,1.5,.11),(-.41,.217,1.21,.19),(.72,.17,.8,-.24),(2.74,.21,1.42,.18),(3.26,.34,1.84,-.17),(3.69,.17,1.07,-.2)]:
    A=np.sin(th-al0-bend*t/(.6+t))*(1+.51*t)
    K+=np.maximum(.05,.825+.24*brush(A,40,12)+.114*brush(A,111,11))*bell(A/w0)*np.exp(-2.44*t/h0)*(np.cos(th-al0)>0)
K+=.23*bell(np.cos(th)*2)*np.maximum(0,1+.6*brush(th+np.sin(2*th)*t*.111,71,18))*np.exp(-2.86*t)
prom=3.6*bell((rr-1.047)/.014)*np.maximum(.03,1+.68*brush(th,10,17))
for angle,d in [(.95,.062),(2.21,.088),(2.37,.04),(-1.85,.086),(-.24,.104),(-.34,.049),(-2.79,.058)]:
    rho=np.hypot(xx-1.046*cos(angle),yy-1.046*sin(angle))
    prom+=2.8*bell((rho-d)/.009)+.75*bell((rho-.78*d)/.021)
image=D.images.new('K corona',N,N,float_buffer=True)
image.colorspace_settings.name='Non-Color'
image.pixels.foreach_set(np.stack([K,prom,ridge+.5,np.ones_like(t)],axis=-1).astype('f').ravel());image.pack()
tex=node('TexImage',vec(add(.5,mul(.1,u)),add(.5,mul(.1,w)),0),image=image,extension='EXTEND')
k,p,top=xyz(tex)
def color(c,t):return mix(t,(0,0,0,1),c)
def plus(a,b):return mix(1,a,b,'ADD')
crown=plus(color((.697,.819,1,1),mul(k,.806)),color((1,.006,.027,1),mul(p,3.1)))
delta=drive([(1,3),(1130,2),(1256,.205),(1328,.086),(1364,.055),(1390,.04),(1441,.034),(1447,.017),(1573,0),(1995,-.018),(1996,-.033),(2010,-.045),(2037,-.075),(2080,-.256),(2134,-2)])
q=add(mul(u,-.81),mul(w,.586))
moon=add(1.044,sub(top,.5))
outer=sat(mul(162,sub(rad,moon)))
photo=sat(mul(307,sub(1,math('SQRT',math('MAXIMUM',0,add(sq(rad),mul(delta,sub(delta,mul(2,q)))))))))
ph=drive([(1,0),(1160,0),(1275,.22),(1410,.77),(1441,1),(1996,1),(2050,.51),(2115,0)])
star=drive([(1,0),(1280,.28),(1378,.4),(1415,.81),(1429,1.15),(1441,4.74),(1446,0),(1995,0),(1996,3.8),(2002,4.39),(2016,1.56),(2070,.9),(2110,0)])
sign=drive([(1,1),(1750,1),(1960,-1)])
dd=distance(add(u,mul(.849,sign)),sub(w,mul(.612,sign)))
spark=math('DIVIDE',star,add(.002,mul(82,sq(dd))))
limb=plus(color((42,28,14,1),photo),crown)
limb=mix(outer,'070612',limb)
sky=plus(sky,color((.793,.52,.24,1),mul(sub(1,n),power(math('MAXIMUM',0,dp),17))))
sky=mix(mul(sat(mul(60,sub(dp,.85))),ph),sky,plus(limb,color(sky,outer)),'MIX')
sky=plus(sky,color((1,.84,.61,1),mul(add(spark,mul(star,math('EXPONENT',sub(3,mul(283,sq(dd)))))),sat(mul(3,dp)))))
sky=plus(sky,color((24,20,15,1),mul(sub(1,ph),mul(math('GREATER_THAN',dp,.9999893),math('LESS_THAN',enlarge,.005)))))
for pos,L in [((-.769,.241,.592),5),((-.324,-.421,.866),2.3),((-.282,.464,.84),2)]:
    sky=plus(sky,color((L,L,L*.91,1),mul(n,sat(mul(3e5,sub(dot(v,V(pos).normalized()),.999996)))) ))
sky=mix(lightpath['Is Diffuse Ray'],sky,mix(n,(.371,.465,.644,1),(.119,.151,.254,1)))
link(node('OutputWorld',out=None).inputs[0],node('Background',sky,1.07))
# Directional edge through the airframe
block=box((0,0,0),(360,262,.03),dark,0,None)
for k0 in ['camera','glossy','diffuse','transmission','volume_scatter']:setattr(block,'visible_'+k0,False)
key(block,'location',[(f,(-39,y+13,72)) for f,y in [(1,-322),(1037,-288),(1085,-169),(1110,-134),(1146,-93),(1360,0),(1996,89),(2038,146),(2080,244),(2520,444)]])
def air(shader,c,d):
    lp=node('LightPath',out=None).outputs
    ext=math('EXPONENT',mul(-1/d,math('MAXIMUM',0,sub(lp['Ray Length'],35))))
    return node('MixShader',mul(lp[0],sub(1,ext)),shader,emit(c))
def surface(color,rough=.68,normal=None):
    a=node('BsdfPrincipled',out=None);link(a.inputs[0],color);link(a.inputs['Roughness'],rough)
    if normal:link(a.inputs['Normal'],normal)
    return a.outputs[0]
tarmac,o=mat('Beton')
p0=node('TexCoord',out='Object');x0,y0,_=xyz(p0)
def stripe(a,step,width):return sat(sub(1,mul(math('ABSOLUTE',math('SINE',mul(a,pi/step))),step/(pi*width))))
rub=add(stripe(sub(x0,3.5),7,1.61),stripe(x0,14,.89))
dirt=mul(noise(vm('MULTIPLY',p0,(5,.3,1)),1),rub)
a=mix(noise(p0,1,6),'83715F','D6BE93')
a=mix(add(add(stripe(x0,6,.032),stripe(y0,8,.041)),dirt),a,'373033')
a=mix(noise(p0,32),a,'726866','MULTIPLY')
link(o.inputs[0],air(surface(a,.72,node('Bump',.33,.005,noise(p0,61,2))),'E8CCA9',9300))
box((0,0,-.153),(49,5200,.3),tarmac,0,field)
soil=basic('916D51',0,.86);paint=basic('E2D6BD');sea=basic('398794',.23,.31)
box((0,0,-.45),(920,5500,.71),soil,0,field);box((0,0,-4),(50000,50000,5),sea,0,field)
for i in range(-8,83):
    y=i*34
    box((0,y,.001),(.86,16,.008),paint,0,field)
    for j in (-1,1):
        box((j*22,y,.004),(.23,34,.009),paint,0,field)
        cyl((j*23,y,.115),.126,.23,steel,pa=field,l=12)
        cyl((j*23,y,.24),.096,.113,amber,pa=field,l=12)
for j in range(25):
    y=j*104-225;x=-rng.uniform(276,683)
    box((x,y,5),(49,68,10),al,.45,field)
    for i in [-1,1]:box((x+24.5,y+14*i,4.58),(.23,23,9),panel,.09,field)
    for k0 in range(8):
        box((x+24.55,y-31+k0*9,7),(.38,.48,11.5),steel,.032,field)
        box((x+24.7,y-31+k0*9,8),(.23,6.5,1.44),window,.03,field)
    box((x,y,10.21),(52,71,.73),panel,.094,field)
    if j%7==1:
        box((x+22,y+46,13),(7,7,26),paint,.34,field)
        box((x+22,y+46,26),(14,14,5.6),window,.85,field)
        box((x+22,y+46,29),(16,16,.64),white,.12,field)
rock,o=mat('Caldera')
link(o.inputs[0],air(surface(mix(noise(node('TexCoord',out='Object'),.037),'483534','BD7044'),.95),'E7A974',2107))
for x0 in (0,1,2):
    skin('Basalt',[[(-t*921-1002-620*x0,22*i,-21+sin(pi*t)*max(62,90+54*x0+92*sin(i*.094+x0)+36*cos(i*.271)+rng.normal()*12)) for i in range(-247,281)] for t in np.linspace(0,1,12)],rock,field,False)
key(field,'scale',[(548,(1,1,1)),(549,(.00001,.00001,.00001))])
def terrain(cloud):
    m,o=mat('Alto' if cloud else 'Reg')
    h=height();n=skyphase();g=node('NewGeometry',out=None).outputs
    x,y,z=xyz(g['Position']);co=node('TexCoord',out='Object')
    yc=drive([(1,-394000),(989,-182000),(1036,-145000),(1084,-132000),(1110,-125000),(1150,-78000),(1274,-42600),(1441,-48000),(1718,18000),(1870,58000),(1996,128000),(2080,161000),(2273,272000),(2520,428000)])
    radius=distance(mul(.837,add(x,mul(.467,z))),sub(add(y,mul(-.17,z)),yc))
    shadow=ramp(mul(.000005,radius),(0,'FFFFFF'),(.607,'FFFFFF'),(.637,'DDE1FE'),(.667,'120D23'),(.91,'000000'))
    large=noise(co,.000062,6)
    uv=vm('ADD',co,vm('MULTIPLY',noise(co,.000128,5,1),(2430,3561,513)))
    ridge=noise(vm('MULTIPLY',uv,(1,.37,.42)),.003,5)
    stone=ramp(large,(.17,'5C3427'),(.348,'85513B'),(.42,'BE7346'),(.542,'E0A560'),(.595,'E9C895'),(.62,'BA7742'),(.784,'E5C997'))
    crest=math('SINE',add(mul(xyz(uv)[0],.036),mul(ridge,27)))
    relief=mix(sat(add(sub(mul(ridge,2.6),.8),mul(crest,.109))),'672D1A','FFE4B6')
    sand=mix(.81,stone,relief,'MULTIPLY')
    base=mix(sat(mul(5,sub(h,.56))),'1A617A',sand)
    if cloud:
        field1=noise(uv,.000213,6);base=mix(field1,'A3A2BA','FFEDCC')
    light=mix(shadow,base,mix(ridge,'101225','24213D'))
    inc=xyz(g['Incoming'])[2]
    att=math('EXPONENT',mul(-.0000059,node('LightPath',out='Ray Length')))
    haze=mix(math('MAXIMUM',n,mul(.94,shadow)),'DAA77D',ramp(inc,(0,'FE9A49'),(.078,'F99F4A'),(.099,'933C43'),(.14,'30254A'),(.23,'1E1B35'),(.75,'121227')))
    color1=mix(att,haze,light)
    shader=emit(color1,1.24)
    if cloud:
        fac=mul(sat(mul(12,sub(add(mul(.67,large),field1),.965))),sat(mul(14,sub(inc,.075))))
        shader=node('MixShader',fac,node('BsdfTransparent'),shader)
    else:
        normal=node('Bump',.6,136,ridge)
        shader=node('MixShader',mul(mul(att,.314),sub(1,shadow)),shader,surface(base,.82,normal))
    link(o.inputs[0],shader)
    return m
earth=terrain(False);cirrus=terrain(True)
for i,m in enumerate((earth,cirrus)):
    rows=[]
    for t in np.linspace(.0001,1,117 if i else 235):
        d=680000*t**2.64
        rows.append([(d*x,d*y,sqrt(6371000**2-d*d)-6371000+(0 if i else 83*sin(d*x*.00074+1.3*cos(d*y*.00027))*cos(d*y*.00048)+rng.normal()*21)) for x,y in ring(384)])
    o=skin('Geoid',rows,m,land,loc=(0,0,0 if not i else 3420))
    o.visible_shadow=False
def ground(f):return (0,(1470-f)*24.85,-3650-1190*ease(470,555,f)-12660*ease(553,795,f)+2160*ease(2270,2520,f))
anim(land,'location',1,2520,ground,6)
shimmer,o=mat('Jet wash')
normal=node('Bump',.19,.004,noise(node('TexCoord',out='Object'),3,2))
link(o.inputs[0],node('BsdfRefraction','FFFFFF',.001,1.012,normal))
wash=box((0,0,0),(44,.12,2.87),shimmer,0,None)
wash.visible_shadow=False
anim(wash,'location',1,500,lambda f:(sin(f*.131),-23+1.6*sin(f*.023),-1.019+cos(f*.196)*.145))
key(wash,'hide_render',[(1,1),(334,0),(497,1)])
def visible(o,a,b):
    key(o,'hide_render',[(1,1),(a-.5,0),(b+.5,1)])
def mist(name,fog,shock=False):
    m,o=mat(name)
    uv=node('TexCoord',out='Generated')
    if shock:
        x,y,z=xyz(node('TexCoord',out='Object'))
        a=distance(x,z)
        t=drive([(666,-1),(667,0),(672,1),(685,12),(701,28)])
        gap=math('ABSOLUTE',sub(add(add(y,t),mul(a,.865)),mul(noise(uv,8),9)))
        den=mul(sat(mul(1.4,sub(1.63,gap))),sat(mul(.34,sub(10,a))))
        density=mul(mul(den,noise(uv,9)),drive([(666,.14),(667,.389),(672,.604),(684,.292),(700,0)]))
    else:
        rr=node('VectorMath',uv,(.5,.5,.5),operation='DISTANCE',out=1)
        body=sub(noise(uv,5.8),add(.267,mul(1.05,rr)))
        field=add(body,mul(.54,sub(noise(uv,21,2),.5)))
        density=mul(fog,mul(sat(mul(12,sub(.48,rr))),sat(mul(13.6,field))))
    s=node('VolumePrincipled',out=None)
    for k,y in [('Density',density),('Color','FFFAF4'),('Anisotropy',.32),('Emission Strength',mul(density,.65)),('Emission Color','E9DECE')]:link(s.inputs[k],y)
    link(o.inputs[1],s.outputs[0]);m.cycles.volume_step_rate=.51
    return m
vapor=mist('Mach',1,True)
cone=box((0,-9,0),(24,43,24),vapor,0);visible(cone,667,700)
cloud=mist('Cumulus',.046);fog=mist('Whiteout',2.86)
B.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.5)
base=B.context.object;base.data.materials.append(cloud)
for i in range(18):
    o=base if not i else obj('Tower',base.data)
    a,b,d=rng.uniform(-254,-66),rng.uniform(-150,120),rng.uniform(-67,49)
    o.scale=(rng.uniform(129,245),rng.uniform(94,224),rng.uniform(88,167))
    key(o,'location',[(f,(a,b+(555-f)*4.7,d+(555-f)*.62)) for f in (490,570)])
    visible(o,500,562)
def look(yaw,tilt):
    a,b=R(yaw),R(tilt);return V((-cos(b)*sin(a),cos(b)*cos(a),sin(b)))
# Eye, sight point, focal length in millimetres
takes=[
(1,[(1,64,103,-4.46,0,9,.044,102),(64,98,72,-2.57,0,8,.17,88),(103,73,39,.43,0,11,.49,85),(167,28,27,7.7,0,16,.42,87)]),
(168,[(168,-.152,19.28,.251,-.028,20.51,.102,45),(209,-.002,19.144,.311,.121,20.48,.039,45),(263,.278,19.354,.248,.205,20.432,-.006,45)]),
(264,[(264,-.31,4.96,.138,.36,7.34,.058,39),(291,-.324,5.75,.266,.098,8,.376,37),(333,-.161,6.89,.529,0,8,1.496,39)]),
(334,[(334,4.69,-33.31,-1.363,0,-16.3,-.794,24),(384,10.61,-38.9,-.98,0,-11,.481,25),(432,17,-42.4,-.709,0,-10,1.06,25),(469,20.51,-42,1.28,0,-7,.468,26),(499,27.4,-43.3,4.04,0,-5,1.42,27)]),
(500,[(500,44,35,-9.89,0,6,.259,29),(555,35,23.1,-3.61,0,10,.34,32)]),
(556,[(556,20,21,-1.01,0,23.3,.23,44),(595,20,24,-.519,0,24,.21,45),(666,23,29.1,-.623,0,23.5,.524,47)]),
(667,[(667,36,-42,2,0,-4,-.13,35),(724,54,-25,9,0,.99,.31,35),(798,67,6,38,0,3,.851,37),(887,63,27,2.93,0,4,.9,36)]),
(888,[(888,.21,19.52,.185,.182,20.5,.147,46),(956,.117,19.576,.197,.152,20.5,.143,47),(997,.069,19.596,.202,.137,20.5,.142,47)]),
(998,[(998,57,89,53,0,-4,6,38),(1061,57,55,26,0,1,4,37),(1110,59,19,9.6,0,3,1.64,36),(1164,64,-3,2.54,0,3,1.83,36),(1274,60,-19,-2,0,1,2.6,35)]),
(1275,[(1275,.664,-2.97,2.21,0,6,1.783,35),(1308,1.65,-2.61,1.89,0,4,2.58,35),(1358,3.63,-1.59,1.48,-2.11,1.57,7.016,35),(1405,5.65,-1,1.6,-.865,1.99,11.28,35),(1441,6.69,-.24,1.88,.41,1.88,12.16,35)]),
(1442,[(1442,78,52.6,54,0),(1508,89,53.1,58,0),(1586,103,56.6,61,0),(1646,110,58,63,0),(1718,112,-5,64,0)]),
(1719,[(1719,.342,6.46,.005,0,8,.859,37),(1753,.183,7.327,.556,0,8,1.447,37),(1782,.039,7.942,1.121,0,8,1.5,37),(1801,0,8,1.65,0,8.04,2.15,37),(1829,.288,4.1,3.71,0,10.21,1.51,34),(1850,3,-8,12,0,9,1,32),(1903,25,-28,61,0,1,0,32),(1950,49,-32,42,0,3,0,34),(1995,56,-23,6,0,3,4,36)]),
(1996,[(1996,72,54.7,65,0),(2050,87,55.4,70,0),(2080,94,56,73,0),(2149,101,-4,81,0),(2216,70,-19,94,0),(2272,36,-9,107,0)]),
(2273,[(2273,165,-234,31,0,1,1,135),(2364,202,-468,52,0,4,-5,135),(2450,244,-821,84,0,5,-11,135),(2520,269,-1041,96,0,6,-18,135)])]
def camera(i,tbl,f):
    v=spline(tbl,f)
    if i in (1442,1996):
        yaw,tilt,d,_=v
        l=30 if i==1442 else 36
        sep=(5.87 if i==1442 else 5.32)*(1-ease(1644 if i==1442 else 2070,1710 if i==1442 else 2161,f))
        eye=V((0,1,0))-look(yaw,tilt-sep)*d
        dest=eye+look(yaw,tilt)*d
    else:
        eye=V(v[:3]);dest=V(v[3:6]);l=v[-1]
        if i==1719 and f<1829:
            if f>1753:
                x=ease(1753,1791,f);b=ease(1793,1839,f)
                eye.y=7.327+.673*x-3.9*min(1,max(0,(f-1794)/35))**2
                eye.x=.183*(1-x)+.288*b
                eye.z=.556+.0302*(f-1753)-.0086*max(f-1780,0)+.00237*max(f-1808,0)**2
                if f>1817:eye.z+=(3.71-3.354)*ease(1817,1829,f)
            yaw=13+42*ease(1741,1784,f)-52.41*ease(1796,1829,f)
            tilt=29+41*ease(1719,1781,f)-6*ease(1781,1797,f)-84*ease(1797,1829,f)
            dest=eye+look(yaw,tilt)*max(.151,(V((0,8,1.497))-eye).length+4.572*ease(1800,1829,f))
        if i in (168,264,888,1719) and f<1863:
            M=Euler((pitch(f)*(1-ease(1829,1863,f)),bank(f)*(1-ease(1829,1863,f)),0)).to_matrix()
            eye=M@eye;dest=M@dest
        if i==1275:
            dr=dest-eye
            dest=eye+look(13+58*ease(1284,1392,f),-3+63*ease(1284,1410,f))*dr.length
        if i==334:
            eye.z+=.026*sin(2.1*f);eye.x+=.025*cos(f*1.592)
            if f<449:eye.z+=runway(f)+5
    dr=dest-eye;tilt=atan2(dr.z,hypot(dr.x,dr.y));yaw=atan2(-dr.x,dr.y)
    return eye,(pi/2+tilt,0,yaw),l,dr.length
cam=obj('Eastbound',D.cameras.new('35mm'));sc.camera=cam;cd=cam.data;cd.sensor_fit='HORIZONTAL';cd.sensor_width=36;cd.clip_start=.012;cd.clip_end=1.45e6
dof=cd.dof;dof.use_dof=True;dof.aperture_blades=8
pts=[]
for j,(first,tbl) in enumerate(takes):
    end=takes[j+1][0]-1 if j+1<len(takes) else N_FRAMES
    rot=None
    for f in [first-.25,*range(first,end+1),end+.25]:
        eye,ang,l,d=camera(first,tbl,min(max(first,f),end))
        e=Euler(ang)
        if rot:e.make_compatible(rot)
        rot=e
        pts.append((f,eye,e,l,d,11 if first in (168,888,1719,264) else 7.1))
for k,(id,name) in enumerate([(cam,'location'),(cam,'rotation_euler'),(cd,'lens'),(dof,'focus_distance'),(dof,'aperture_fstop')]):
    key(id,name,[(p[0],p[k+1]) for p in pts])
for j in range(2):
    o=obj('Mist',base.data.copy());o.data.materials[0]=fog;o.scale=(27,27,27)
    key(o,'location',[(f,eye+V((0,(555.5-f)*1.42,0))) for f,eye,*_ in pts if 540<=f<=574])
    visible(o,547,564);o.rotation_euler.z=j*1.847
sc.use_nodes=True;tree=sc.node_tree;tree.nodes.clear()
layers=tree.nodes.new('CompositorNodeRLayers')
gl=tree.nodes.new('CompositorNodeGlare');gl.glare_type='FOG_GLOW';gl.quality='HIGH'
for name,val in [('Threshold',3.44),('Strength',.074),('Size',.353)]:gl.inputs[name].default_value=val
link(gl.inputs[0],layers.outputs[0]);link(tree.nodes.new('CompositorNodeComposite').inputs[0],gl.outputs[0])
sc.frame_set(1)
B.ops.wm.save_as_mainfile(filepath=os.path.abspath('build/scene.blend'))
