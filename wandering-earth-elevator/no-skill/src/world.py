from geometry import *
from materials import Nodes,new

def make(s):
    sun=bpy.data.lights.new('Azimuth • 247','SUN');sun.angle=radians(.58)
    d=solar_direction(0)
    ob=link(bpy.data.objects.new('Helios',sun),None,(0,0,0))
    ob.rotation_euler=Vector(tuple(-x for x in d)).to_track_quat('-Z','Y').to_euler()
    anim(sun,'energy',lambda t:6.7-1.65*atmosphere(t)[0],step=8)
    anim(sun,'color',lambda t:(1,.945-.149*atmosphere(t)[0],.89-.32*atmosphere(t)[0]),step=8)
    s.world=w=bpy.data.worlds.new('Marine sky')
    w.use_nodes=True;w.node_tree.nodes.clear()
    w.cycles.sampling_method='MANUAL';w.cycles.sample_map_resolution=256
    n=Nodes(w.node_tree)
    v=n.node('TexCoord').outputs[0]
    z=n.node('SeparateXYZ',v).outputs[2]
    density=n.value(lambda t:exp(-(altitude(t)-BASE)/12600))
    haze=n.value(lambda t:exp(-(altitude(t)-BASE)/4650))
    h=n.value(lambda t:sin(acos(R/(R+altitude(t)))))
    zen=n.ramp(n.add(z,h),-.02,.49)
    sky=n.mix(zen,n.mix(haze,(.25,.68,1.52),(1.64,1.91,2.15)),n.mix(haze,(.026,.115,.56),(.145,.46,1.03)))
    cosine=n.op('MAXIMUM',0,n.vec('DOT_PRODUCT',v,d))
    aureole=n.add(n.mul(n.power(cosine,12),1.42),n.mul(n.power(cosine,280),4))
    sky=n.scale(n.vec('ADD',sky,n.scale((1,.82,.55),aureole)),density)
    lp=n.node('LightPath')
    glossy=lp.outputs['Is Glossy Ray'];eye=lp.outputs['Is Camera Ray']
    direct=n.add(glossy,eye)
    disk=n.mul(n.ramp(cosine,.999985,.999991),n.mul(42,direct))
    stars=n.mul(eye,n.mul(n.value(lambda t:.48*smooth(30000,95000,altitude(t))),n.ramp(n.noise(v,480,0),.829,1)))
    backdrop=n.vec('ADD',sky,n.scale((1,.91,.77),n.add(disk,stars)))
    fill=n.mix(density,(.24,.423,.74),(.41,.57,.82))
    color=n.vec('ADD',backdrop,n.scale(fill,n.add(n.mul(.37,glossy),lp.outputs['Is Diffuse Ray'])))
    n.node('OutputWorld',n.node('Background',color).outputs[0])

def tether():
    a=mat('Niobium',(.19,.23,.25),.68,.34,0)
    b=mat('Carbon roving',(.028,.035,.042),.39,.48,0)
    rail=mat('Bronze',(.54,.24,.064),.6,.38,0)
    q=Batch('Eight longitudinal guide rails')
    for i in range(8):
        ang=i*pi/4;x,y=cos(ang),sin(ang)
        for z,Z in [(-15000,-220),(-220,220),(220,15000)]:
            q.box((2.4*x,2.4*y,(z+Z)/2),(.5,.87,Z-z),b,ang)
            for k in [-1,1]:
                q.box((2.53*x-k*.41*y,2.53*y+k*.41*x,(z+Z)/2),(.34,.135,Z-z),a if k==1 else rail,ang)
    q.pipe((0,0,-14500),(0,0,14500),1.07,b,12)
    q.finish()
    for k in [-1,1]:
        q=Batch('Vanishing span');q.pipe((0,0,0),(0,0,1),2.3,a,12)
        o=q.finish();o.location.z=k*14990
        o.scale.z=k*36000000
    # A moving sequence of splice fittings passes through the interior of the guide.
    q=Batch('Torsion ferrules')
    for j in range(115):
        z=j*22
        q.pipe((0,0,z-.16),(0,0,z+.16),2.23,a,16)
        q.ring((0,0,z),2.23,.085,rail,16,5)
    o=q.finish();anim(o,'location',lambda t:(0,0,18-altitude(t)),11.9,19,.5)
