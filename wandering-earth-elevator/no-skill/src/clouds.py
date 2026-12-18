"""Water phase effects. All boundaries closed, density tapers to zero before the hull."""
from geometry import *
from materials import new
import random
def mist(name,strength,tint,velocity=0,burst=False):
    m,n=new(name)
    uv=n.node('TexCoord').outputs['Generated']
    q=n.vec('SUBTRACT',uv,.5)
    r=n.vec('LENGTH',q)
    clock=n.value(lambda t:t*velocity,step=24)
    ph=n.node('ObjectInfo').outputs['Random']
    wind=n.node('CombineXYZ',clock,ph,ph).outputs[0]
    field=n.vec('ADD',q,wind)
    large=n.noise(field,5.3,3,.56)
    curl=n.noise(field,18.9,2,.58)
    body=n.add(n.sub(large,n.mul(r,.95)),n.mul(.62,n.sub(curl,.5)))
    mask=n.mul(n.ramp(body,.146,.345),n.ramp(r,.468,.35))
    rho=n.mul(mask,strength)
    # Exhaust displaces water in the core of the ascent corridor. Thin
    # the giant vessels here, retaining the small high-frequency wisps.
    if name in ('Silver banks','Shear layers'):
        xy=n.vec('MULTIPLY',n.node('NewGeometry').outputs['Position'],(1,1,0))
        rho=n.mul(rho,n.ramp(n.vec('LENGTH',xy),0,210,.21,1.))
    scatter=n.node('VolumeScatter',(.947,.964,.992),rho,.37).outputs[0]
    # Soft shadow fill varies across the top and leading edge
    light=n.vec('DOT_PRODUCT',q,solar_direction(0))
    gradient=n.ramp(n.add(light,n.mul(.42,large)),.055,.57,.14,1.21)
    if burst:
        throttle=n.value(lambda t:smooth(10.45,11.1,t)*(1-smooth(12,14,t)),10,14)
        tint=n.mix(throttle,tint,(2.9,1.34,.53))
    emission=n.emit(tint,n.mul(gradient,rho))
    n.finish(n.node('AddShader',scatter,emission).outputs[0],True)
    return m
def build(root):
    rng=random.Random(SEED+813)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
    mesh=bpy.context.object.data
    bpy.data.objects.remove(bpy.context.object,do_unlink=True)
    shapes={}
    def puff(m,par,loc,r,angle=0):
        if m.name not in shapes:
            data=mesh.copy();data.materials.append(m);shapes[m.name]=data
        o=link(bpy.data.objects.new(m.name,shapes[m.name]),par,loc)
        o.scale=r;o.rotation_euler.z=angle;o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
        return o
    cirrus=mist('Trade cumulus',.0022,(.97,1.21,1.46),.0025)
    tops=mist('Silver banks',.0031,(1.14,1.36,1.53),.0067)
    for i in range(27):
        a=i*2.399
        r=rng.uniform(4500,19700)
        x,y=r*cos(a),r*sin(a)
        h=rng.uniform(4300,8900)
        puff(cirrus,root,(x,y,h-850),(rng.uniform(4200,8500),rng.uniform(2400,4100),rng.uniform(1250,2860)),a*.28)
        if i%2==0:puff(cirrus,root,(x,y,h+650),(2490,2700,rng.uniform(2100,3700)),a)
    for x,y,z,dx,dy,dz in [(2540,1200,7400,2900,3870,3650),(2360,-1800,8200,2400,1990,3800),(1300,-840,9250,1510,940,1890),(1130,490,7700,1240,1100,2100),(910,1260,9750,1400,930,2300),(-1430,2010,10300,2300,1450,2050),(-1970,1210,11400,2060,1260,1840),(550,-530,11600,1300,1380,2030),(-1260,-2440,11630,1920,1130,1900)]:
        puff(tops,root,(x,y,z),(dx,dy,dz))
    for i in range(13):
        a=i*.53
        puff(cirrus,root,(8700*cos(a),11000*sin(a),rng.uniform(8550,11250)),(2560,2700,rng.uniform(1650,3250)),a)
    misty=mist('Shear layers',.003,(.68,.91,1.17),.066)
    for i,z in enumerate([6500,6950,7470,7980,8490,8680,9200,9900,10140,10840,11500,12100,12600,13150]):
        puff(misty,root,(rng.uniform(-300,270),rng.uniform(-190,190),z),(rng.uniform(330,640),490,rng.uniform(170,560)),i*.56)
    # Delta pressure sheds a pair of transient wisps from the vehicle
    wake=mist('Compression',.019,(.85,1.2,1.56),.68)
    for i in range(8):
        a=i*tau/8
        x,y=15*cos(a),15*sin(a)
        body=puff(wake,None,(x,y,5),(14,17,16),a)
        def size(t):
            k=.0001+smooth(16.15,16.88,t)*(1-smooth(17.12,17.95,t))+.38*smooth(20.38,21,t)*(1-smooth(23.45,24,t))
            return (12*k,18*k,33*k)
        anim(body,'scale',size,16,24)
    spray=mist('Backwash',.049,(.71,.92,1.12),.15,True)
    for i in range(18):
        a=i*2.399
        start=10.56+rng.random()*.43
        r0=rng.uniform(6,18);r1=rng.uniform(50,125)
        body=puff(spray,root,(0,0,0),(1,1,1),a)
        def pos(t):
            s=smooth(start,start+5,t);r=r0+r1*s
            return (r*cos(a),r*sin(a),12+30*s)
        def size(t):
            s=smooth(start,start+3.75,t)+.001
            return (65*s**.62,42*s**.61,31*s**.7)
        anim(body,'location',pos,10,17);anim(body,'scale',size,10,17)
    purge=mist('Flash evaporation',.088,(.61,.77,.97),.095)
    for i in range(14):
        side=(-1)**i;a=(5.56 if side<0 else 7.24)+rng.uniform(-.85,1.86)
        x=rng.uniform(11,14)*side;y=rng.uniform(-6,-1)
        body=puff(purge,root,(x,y,57),(3,4,8))
        def pos(t):
            s=smooth(a,a+6,t)
            return (x+16*s,y-6*s,57-30*s)
        def size(t):
            s=.002+smooth(a,a+1.46,t)*(1-smooth(a+2,a+6,t))
            return (6*s,4*s,11*s)
        anim(body,'location',pos,3,16);anim(body,'scale',size,3,16)
