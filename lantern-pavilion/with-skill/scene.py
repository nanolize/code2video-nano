import os, bpy as b, numpy as np, random, sys
from math import sin, cos, tau, atan, sqrt
from mathutils import Vector
W,H,FPS,DUR=1280,720,24,9
N_FRAMES=round(DUR*FPS)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
r=s.render
r.engine='CYCLES'
r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps=W,H,100,FPS
r.image_settings.file_format='TARGA_RAW'
r.image_settings.color_mode='RGB'
r.filepath=os.path.abspath('f')
s.frame_end=N_FRAMES
r.use_persistent_data=True
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='CUDA'
p.get_devices()
for d in p.devices: d.use=d.type=='CUDA'
assert any(d.use for d in p.devices)
c=s.cycles
c.device='GPU'
c.samples=8
c.debug_bvh_type="DYNAMIC_BVH"
c.use_denoising=True
c.denoiser='OPENIMAGEDENOISE'
c.denoising_use_gpu=True
c.use_adaptive_sampling=False
c.max_bounces=4
c.diffuse_bounces=1
c.glossy_bounces=2
c.seed=21
c.sample_clamp_indirect=8
s.view_settings.look='AgX - Medium High Contrast'
D=b.data
def obj(data,loc=(0,0,0),parent=None):
    o=D.objects.new('Pavilion',data)
    s.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    return o
def node(kind,*inputs):
    n=tree.nodes.new('ShaderNode'+kind)
    for i,v in enumerate(inputs):
        if isinstance(v,b.types.NodeSocket): tree.links.new(v,n.inputs[i])
        elif v!=None: n.inputs[i].default_value=v
    return n
def link(a,n,i): tree.links.new(a,n.inputs[i])
def mix(t,a,z): return node('MixRGB',t,a,z)
def rgba(a): return (*a,1)
def mul(a,k): return tuple(x*k for x in a)
def material(color,rough=.45,metal=0,grain=None,glow=0):
    global tree,bs,m
    m=D.materials.new('Finish')
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if grain:
        v=node('VectorMath',node('TexCoord').outputs['Object'],grain)
        v.operation='MULTIPLY'
        noise=node('TexNoise',v.outputs[0])
        noise.inputs['Scale'].default_value=1
        noise.inputs['Detail'].default_value=3
        fac=node('Math',noise.outputs[0],node('NewGeometry').outputs['Random Per Island'])
        fac.operation='MULTIPLY'
        tint=mix(fac.outputs[0],rgba(color),rgba(mul(color,.24)))
        link(tint.outputs[0],bs,0)
    else: bs.inputs[0].default_value=rgba(color)
    if glow:
        bs.inputs['Emission Color'].default_value=rgba(color)
        bs.inputs['Emission Strength'].default_value=glow
        m.cycles.emission_sampling='NONE'
    return m
def mesh(verts,faces,mat,loc=(0,0,0),parent=None):
    data=D.meshes.new('Detail')
    data.from_pydata(verts,[],faces)
    data.materials.append(mat)
    return obj(data,loc,parent)
groups={}
def batch(mat,V,F,bevel=0):
    v,f=groups.setdefault((mat,bevel),([],[]))
    j=len(v)
    v.extend(V)
    f.extend(tuple(j+i for i in face) for face in F)
def sides(n,j=0):
    return [(j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i) for i in range(n)]
def ends(n): return [tuple(reversed(range(n))),tuple(range(n,n*2))]+sides(n)
def box(mat,x,y,z,w,d,h,bv=0,a=0):
    C,S=cos(a),sin(a)
    batch(mat,[(x+u*C-v*S,y+v*C+u*S,z+k*h/2) for k in (-1,1)
        for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))],ends(4),bv)
def lathe(mat,x,y,profile,n=48,flute=0):
    v=[(x+R*cos(a),y+R*sin(a),z) for z,r in profile for i in range(n)
       for a in [i*tau/n] for R in [r-flute*abs(sin(12*a))]]
    f=[tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))]
    for j in range(0,len(v)-n,n): f.extend(sides(n,j))
    batch(mat,v,f)
def light(kind,pos,rgb,power,size):
    l=D.lights.new(kind,kind)
    l.color=rgb
    l.energy=power
    if kind=='SUN': l.angle=size
    else: l.shadow_soft_size=size
    return obj(l,pos)
s.world=D.worlds.new('Evening')
s.world.use_nodes=True
s.world.cycles.sampling_method="NONE"
tree=s.world.node_tree
bg=tree.nodes.get('Background')
def sky(n):
    w=2048
    a=np.linspace(tau/2,-tau/2,w,endpoint=False,dtype='f')
    h=np.linspace(-tau/4,tau/4,w//2,dtype='f')[:,None]
    t=np.exp(-np.maximum(h,0)*6.5)
    hot=np.maximum(np.cos(a-.94),0)**8
    top,horizon,sunlight=(((.052,.21,.43), (2.55,1.09,.47),(2.6,1.19,.36)),
        ((.004,.011,.06),(.121,.239,.665),(.49,.125,.085)))[n]
    rgb=(1-t[:,:,None])*top+t[:,:,None]*(np.array(horizon)+hot[:,None]*sunlight)
    rng=np.random.default_rng(82)
    def wave(q): return np.interp(np.arange(w),np.linspace(0,w,q),rng.standard_normal(q))
    clouds=sum(wave(k)*.72**i for i,k in enumerate((18,36,72,144,288,576)))
    streak=np.sin(135*h+clouds)+.58*np.sin(214*h+clouds*.6)+.45*np.sin(427*h+clouds)
    rgb+=np.maximum(0,streak[:,:,None]-1.12)*np.exp(-abs(h[:,:,None]-.24)*8)*np.array((.48,.26,.10))*(1-.94*n)
    if n:
        stars=np.random.default_rng(12)
        rgb[tuple(stars.integers([w//4+45,0],[w//4+170,w],size=(395,2)).T)]+=stars.uniform(.24,1.9,(395,1))
    else:
        dist=(1-np.cos(a-.94))*2+(h-.142)**2
        rgb+=np.exp(-dist[:,:,None]*44)*(6,3,.9)+np.clip(3-dist[:,:,None]*20000,0,1)*(70,52,20)
    for j,color in enumerate(((.86,.68,.53),(.34,.39,.41),(.139,.24,.28),(.042,.118,.124))):
        ridge=sum(wave(16*2**i)*.54**i for i in range(8))
        height=(.084-.021*j)+.022*np.cos(a*7+j*2)+.016*ridge
        tint=np.array(color)*((.13,.29,.76) if n else (1,1,1))
        haze=hot[:,None]*np.array(sunlight)*(.26-.062*j)
        rgb=np.where((h<height)[:,:,None],tint+haze,rgb)
    im=D.images.new('Horizon',w,w//2,float_buffer=True)
    im.pixels.foreach_set(np.concatenate((rgb,np.ones((w//2,w,1))),2).astype('f').ravel())
    e=node('TexEnvironment')
    e.image=im
    return e.outputs[0]
dusk=mix(0,sky(0),sky(1))
link(dusk.outputs[0],bg,0)
sun=light('SUN',(0,0,10),(1,.63,.32),9,.028)
sun.rotation_euler=Vector((-1,.76,-.32)).to_track_quat('-Z','Y').to_euler()
water=material((.02,.092,.105),.032,.53)
bs.inputs['IOR'].default_value=1.335
v=node('VectorMath',node('TexCoord').outputs['Object'],(1,3.4,1))
v.operation='MULTIPLY'
wave=node('TexNoise',v.outputs[0])
wave.inputs['Scale'].default_value=1.38
wave.inputs['Detail'].default_value=2
bump=node('Bump',.29,.009,wave.outputs[0])
link(bump.outputs[0],bs,'Normal')
box(water,0,0,-.05,500,500,.1)
stone=material((.52,.445,.345),.34,0,(3,3,3))
ash=material((.215,.21,.196),.42,0,(5,5,9))
ink=material((.032,.037,.04),.34,.45)
brass=material((.82,.435,.115),.26,.74)
cedar,beam,oak=[material((.33,.104,.029),.39,0,g) for g in ((.8,24,19),(23,1,22),(24,24,1))]
roof=material((.041,.078,.088),.36,.45)
strip=material((1,.35,.055),glow=3)
paper=material((1,.44,.105),glow=3)
core=material((1,.535,.145),glow=4.5)
silk=material((1,.49,.15),glow=1.25)
box(ash,0,0,.14,18,8.9,.44,.045)
box(ink,0,0,.44,17,8.1,.2)
box(strip,0,0,.527,17.1,8.18,.038)
box(ash,0,0,.64,17.6,8.6,.19,.025)
for i in range(16):
    for j in range(8):
        box(stone,(i-7.5)*1.1,(j-3.5)*1.075,.795,1.093,1.068,.13,.009)
for j in range(4):
    box(stone,0,-4.48-.42*j,.695-.164*j,4.6+.22*j,.52,.165,.018)
for j in range(19):
    box(ash,.049*j*j,-6.76-.93*j,.005,2.25,.8,.29,.036,atan(.097*j))
X=[-7.5+3*i for i in range(6)]
Y=(-3.15,0,3.15)
for x in X:
    for y in Y:
        if not y and abs(x)<2: continue
        box(ash,x,y,.962,.69,.69,.204,.018)
        lathe(brass,x,y,[(1.064,.31),(1.11,.31),(1.14,.265),(1.19,.265)])
        lathe(stone,x,y,[(1.19,.266),(1.28,.266),(4.22,.232),(4.32,.232)],168,.023)
        lathe(brass,x,y,[(4.32,.238),(4.405,.24),(4.46,.325)])
        for j in range(3):
            box(cedar,x,y,4.51+j*.112,.71+j*.39,.57+j*.15,.11,.009)
        box(beam,x,y,4.83,.365,1.85,.17,.012)
    box(beam,x,0,4.99,.37,9.54,.35,.012)
    for k in (-1,1): box(brass,x,4.78*k,4.99,.36,.035,.34,.008)
for y in Y: box(cedar,0,y,4.73,17.45,.36,.36,.015)
for j,(w,d,z) in enumerate(((20,11.25,5.4),(16.8,8.15,6.28))):
    for i in range(-32,33):
        box(beam,i*(w-.35)/64,0,z-.14,.118,d-.14,.23,.007)
    box(cedar,0,0,z,w,d,.13,.015)
    box(brass,0,0,z+.081,w+.03,d+.03,.035)
    box(ink,0,0,z+.16,w+.08,d+.08,.13,.01)
    width=w/2
    depth=d/2
    def hip(a,h): return [(-width+a,-depth+a,h),(width-a,-depth+a,h),(width-a,depth-a,h),(-width+a,depth-a,h)]
    batch(roof,hip(0,z+.22)+hip(1.68+j*1.56,z+.54+j*.39),ends(4))
    if not j:
        box(silk,0,0,6,13,5,.44)
        for i in range(-36,37): box(oak,i*.18,0,6,.067,5.12,.47)
    else: box(ink,0,0,7.23,10.5,2,.135,.028)
for i in range(-25,26):
    x=i*.165
    gap=sqrt(max(0,1.715**2-x*x))
    for k in (-1,1):
        box(oak,x,0,2.72+k*(1.86+gap)/2,.128,.25,1.86-gap,.005)
for k in (-1,1):
    verts=[(r*cos(a),k*.157,2.72+r*sin(a)) for r in (1.66,1.738) for a in (i*tau/128 for i in range(128))]
    batch(brass,verts,sides(128))
for x in (-6,6):
    box(silk,x,3.15,2.72,2.88,.08,3.72)
    for i in range(-6,7): box(oak,x+i*.216,3.15,2.72,.039,.16,3.72)
    for i in range(-3,4): box(cedar,x,3.15,2.72+i*.5,2.91,.17,.04)
swings=[]
lamps=[]
def flush(parent=None):
    for (mat,bv),(v,f) in groups.items():
        o=mesh(v,f,mat,parent=parent)
        if bv:
            mod=o.modifiers.new('Edge','BEVEL')
            mod.width=bv
            mod.segments=2
        if parent: o.visible_shadow=False
    groups.clear()
flush()
lantern=obj(None)
lathe(ink,0,0,[(-.79,.012),(0,.012)],10)
for end in (-1,1):
    z=-1.15+.442*end
    lathe(ink,0,0,[(z-.051,.162),(z+.051,.162)])
    lathe(brass,0,0,[(z-.025,.165),(z-.008,.165)])
for j in range(18):
    z=(j-9)*.045
    def rib(u): return .305*sqrt(1-(u/.465)**2)
    lathe(brass,0,0,[(z-1.153,rib(z)),(z-1.15,rib(z))],32)
    lathe(core if 4<=j<14 else paper,0,0,[(z+u-1.15,rib(z+u)+dr) for u,dr in ((0,0),(.023,.005),(.041,0))],32)
lathe(brass,0,0,[(-1.83,.034),(-1.67,.012),(-1.6,.021)],12)
flush(lantern)
parts=list(lantern.children)
for i,(x,y) in enumerate([(x,y) for y in (-1.57,1.57) for x in X]+[(x,-3.15) for x in (-6,-3,3,6)]):
    root=obj(None) if i else lantern
    root.location=(x,y,4.56 if y==-3.15 else 4.81)
    if i:
        for child in parts:
            o=obj(child.data,parent=root)
            o.visible_shadow=False
    swings.append(root)
    l=light('POINT',(0,0,-1.15),(1,.39,.092),90,.34)
    l.parent=root
    lamps.append(l.data)
bark=material((.073,.038,.019))
rock=material((.088,.117,.122),.58,0,(3,4,6))
moss=material((.162,.194,.069))
leaf=[material(rgb) for rgb in ((.024,.096,.064),(.055,.153,.079),(.132,.218,.079),(.48,.047,.007),(.81,.112,.009),(.95,.266,.016))]
U=random.Random(82).uniform
def lump(mat,x,y,z,w,d,h):
    n=9
    v=[(x+w*r*cos(a),y+d*r*sin(a),z+h*(k+U(-.19,.19))) for k,R in ((-.85,.68),(0,1),(.67,.8),(.91,.35))
       for i in range(n) for a,r in [(tau*i/n+k*.23,R*U(.78,1.18))]]
    batch(mat,v,[tuple(range(3*n,4*n))]+sum([sides(n,i*n) for i in range(3)],[]))
def branch(start,end,r):
    v=Vector(end)-Vector(start)
    X=v.orthogonal().normalized()
    Y=v.normalized().cross(X)
    batch(bark,[Vector(p)+R*(cos(i*tau/7)*X+sin(i*tau/7)*Y) for p,R in ((start,r),(end,.65*r)) for i in range(7)],ends(7))
def tree_form(x,y,H,red):
    p=(x,y,.52)
    for i in range(1,7):
        q=(p[0]+U(-.14,.14)*H,p[1]+U(-.06,.06)*H,.52+H*i/6)
        branch(p,q,H*(.04-.004*i))
        if i>1:
            for j in range(3):
                a=i*1.7+j*2.1
                length=H*(7.7-i)*U(.052,.093)
                e=(q[0]+length*cos(a),q[1]+length*sin(a),q[2]+H*U(.02,.19))
                branch(p,e,H*.012)
                for _ in range(7):
                    xx,yy,zz=e[0]+H*U(-.145,.145),e[1]+H*U(-.13,.13),e[2]+H*U(-.044,.044)
                    mat=leaf[red*3+int(U(0,2.99))]
                    size=H*U(.094,.175)
                    lump(mat,xx,yy,zz,size,size,size*.39)
                    for t in range(38):
                        ang=U(0,tau)
                        u,v,f=xx+size*cos(ang)*U(.64,1.22),yy+size*sin(ang)*U(.64,1.22),zz+U(-.34,.34)*size
                        batch(mat,[(u-.084,v,f),(u+.065,v+.056,f+.089),(u+.04,v-.064,f-.055)],[(0,1,2)])
        p=q
for x,y,H,red in [(-13,1,5,0),(12,2,4.6,1),(-15,5,6,0),(16,7,5,0),(-11,14,3,1),(7,18,3,0),(22,-8,4,0),(-17,-10,3,0)]:
    lump(moss,x,y,0,3.5,3,.74)
    tree_form(x,y,H,red)
    for j in range(26):
        a=j*2.4
        R=U(2.25,3.55)
        w=U(.31,1.46)
        lump(rock,x+cos(a)*R,y+sin(a)*R,0,w,w*.81,U(.25,1)*w)
for x,y in [(-6,-12),(6,-7),(-4,-16),(11,-6),(10,-1),(-9,-5),(1,-20)]:
    for j in range(32):
        u,v=x+U(-1.46,1.46),y+U(-.82,.82)
        R=U(.065,.233)
        batch(moss,[(u+R*cos(a),v+R*sin(a),.012+U(0,.015)) for a in np.arange(10)*.59], [tuple(range(10))])
flush()
cam=s.camera=obj(D.cameras.new('Lens'))
cam.data.clip_end=450
def approach(t): return (-9+7*t,-34+9*t,3.15-t),(0,0,1.38)
def passage(t):
    x=-8.9+5.85*t
    return (x,-1.67,1.66),(x+7,-2.27,2.11)
def orbit(t):
    a=.21+.73*t
    d=30-4*t
    return (d*sin(a),-d*cos(a),9.8-5.1*t),(0,0,2.38)
shots=[(approach,33),(passage,21),(orbit,34)]
def frame(sc):
    f=sc.frame_current-1
    if f%180==0: print("Rendering",f+1,"/",N_FRAMES,file=sys.stderr)
    shot,u=divmod(f,72)
    t=u/71
    move,cam.data.lens=shots[shot]
    pos,target=move(t+.04*sin(t*tau+tau/2))
    cam.location=pos
    cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    a=min(1,t*1.22) if shot==2 else 0
    k=a*a*(3-2*a)
    if shot==2: dusk.inputs[0].default_value=k
    sun.data.energy=9*(1-k)
    for i,o in enumerate(swings):
        o.rotation_euler=(.054*sin(f*.066+i*2),.094*sin(f*.072+i*.84),0)
        lamps[i].energy=62+168*k
    if shot!=2: return
    for mat,power in ((paper,3),(core,4.5),(silk,1.25),(strip,3)):
        mat.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=power*(1+k)

b.app.handlers.frame_change_pre.append(frame)
