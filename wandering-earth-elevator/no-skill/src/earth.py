from geometry import *
from materials import new
import geography,numpy as np
from mathutils import noise as perlin
def orb(root,m,r,name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=384,ring_count=192,radius=1)
    o=bpy.context.object;o.name=name;o.parent=root;o.location.z=-R;o.scale=(r,)*3
    o.data.materials.append(m);o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    o.visible_shadow=False;o.visible_diffuse=False
def coordinates(n,img):
    q=n.vec('NORMALIZE',n.node('TexCoord').outputs['Object'])
    g=n.node('NewGeometry');sky=n.vec('DOT_PRODUCT',q,g.outputs['Incoming'])
    sun=n.vec('DOT_PRODUCT',q,solar_direction(0))
    # Align geographic north along the long axis of the launch coast
    x=n.vec('DOT_PRODUCT',q,(.85,.52678,0));y=n.vec('DOT_PRODUCT',q,(-.52678,.85,0));z=n.node('SeparateXYZ',q).outputs[2]
    u=n.add(.525,n.mul(n.op('ARCTAN2',x,z),1/tau))
    v=n.add(.5,n.mul(n.op('ARCSINE',y),1/pi))
    uv=n.node('CombineXYZ',u,v,0).outputs[0]
    warp=n.vec('SUBTRACT',n.noise(q,23,5,.64,1),.5)
    uv=n.vec('ADD',uv,n.vec('MULTIPLY',warp,(.021,.042,0)))
    tx=n.node('TexImage',uv,image=img).outputs[0]
    return q,sky,sun,y,n.node('SeparateXYZ',tx).outputs
def build(root):
    img=geography.atlas()
    m,n=new('Atlantic basin')
    q,sky,sun,y,atlas=coordinates(n,img)
    detail=n.noise(q,145,5,.63)
    land=n.ramp(n.add(atlas[0],n.mul(.89,detail)),.86,1)
    shelf=n.ramp(atlas[0],.16,.59)
    water=n.mix(shelf,(.006,.045,.145),(.012,.21,.255))
    desert=n.mul(n.ramp(atlas[2],.17,.57),n.ramp(n.op('ABSOLUTE',n.sub(y,.37)),.27,.055))
    rock=n.mix(detail,(.018,.054,.03),(.26,.236,.113))
    soil=n.mix(desert,rock,n.mix(detail,(.446,.262,.105),(.65,.492,.319)))
    terrain=n.mix(land,water,soil)
    ground=n.mix(n.ramp(n.add(n.op('ABSOLUTE',y),n.mul(detail,.17)),1.,1.094),terrain,(.79,.86,.86))
    mu=n.ramp(sun,-.125,.15)
    key=n.mul(mu,n.add(.062,n.mul(n.op('MAXIMUM',0,sun),1.68)))
    # Ocean glint computed about the half-vector
    half=n.vec('NORMALIZE',n.vec('ADD',solar_direction(0),n.node('NewGeometry').outputs['Incoming']))
    sun_glint=n.power(n.op('MAXIMUM',0,n.vec('DOT_PRODUCT',q,half)),168)
    glitter=n.mul(n.sub(1,land),n.mul(sun_glint,n.add(.19,n.mul(detail,.56))))
    ground=n.vec('ADD',ground,n.scale((.63,.787,.87),glitter))
    ground=n.scale(ground,n.mul(key,n.sub(1,n.mul(atlas[1],.45))))
    rim=n.ramp(sky,.29,0)
    scatter=n.mix(rim,(.016,.066,.148),(.15,.536,1.0))
    col=n.vec('ADD',ground,n.scale(scatter,n.mul(mu,n.add(.32,n.mul(1.32,rim)))))
    n.finish(n.emit(col))
    orb(root,m,R-350,'Ocean • lithosphere')
    # Elevated cloud deck with finer object-space turbulence in low orbit.
    m,n=new('Frontal systems')
    q,sky,sun,y,atlas=coordinates(n,img)
    # Transport smaller scales towards the horizon as footprints grow
    D=n.node('CameraData').outputs['View Distance']
    field=n.noise(q,255,6,.65)
    sub=n.noise(q,1980,4,.63)
    base=n.mix(n.ramp(D,195000,1800000),n.add(.13,n.mul(.48,n.noise(q,80,4))),atlas[1])
    power=n.add(base,n.add(n.mul(.95,n.sub(field,.49)),n.mul(n.ramp(D,2900000,390000),n.mul(1.65,n.sub(sub,.51)))))
    cover=n.ramp(power,.283,.81)
    vis=n.mul(n.ramp(D,24000,105000),n.value(lambda t:smooth(8600,14200,altitude(t))))
    air=n.ramp(sky,.39,.015)
    lit=n.mul(n.ramp(sun,-.106,.097),n.add(.105,n.mul(2.68,n.op('MAXIMUM',sun,0))))
    shade=n.mix(air,n.mix(cover,(.41,.604,.798),(1.,.963,.893)),(.44,.735,1.15))
    cumulus=n.emit(shade,lit)
    n.finish(n.mixs(n.mul(n.ramp(sky,.053,.125),n.mul(cover,vis)),n.node('BsdfTransparent').outputs[0],cumulus))
    orb(root,m,R+7360,'Trade winds • upper cloud layer')
    # Finite path through a curved thin atmosphere, sun-dependent Rayleigh colour
    m,n=new('Exosphere')
    q=n.vec('NORMALIZE',n.node('TexCoord').outputs['Object'])
    sun=n.vec('DOT_PRODUCT',q,solar_direction(0))
    mu=n.vec('DOT_PRODUCT',q,n.node('NewGeometry').outputs['Incoming'])
    # For a tangent ray, cosine at the outer shell measures its minimum altitude.
    tangent=sqrt(1-(R/(R+102000))**2)
    band=n.mul(n.power(n.ramp(mu,-.022,tangent+.045),3.8),n.ramp(mu,.315,tangent))
    daylight=n.ramp(sun,-.35,.32)
    atten=n.mul(daylight,n.value(lambda t:smooth(98000,204000,altitude(t))))
    color=n.mix(n.ramp(mu,.09,tangent),(.008,.086,1.),(.062,.643,1.75))
    n.finish(n.node('AddShader',n.node('BsdfTransparent').outputs[0],n.emit(color,n.mul(atten,n.mul(2.82,band)))).outputs[0])
    orb(root,m,R+102000,'Ionization boundary')
    coast(root)
    import hinterland
    hinterland.build(root)
def coast(root):
    m,n=new('Wind against current')
    p=n.node('BsdfPrincipled');q=n.node('TexCoord').outputs['Object']
    d=n.node('CameraData').outputs['View Distance']
    clock=n.value(lambda t:t,0,31,24)
    waves=0
    for k,a in enumerate([(.136,.04,1),(.38,-.14,1),(.006,.013,1)]):
        xyz=n.vec('ADD',n.vec('MULTIPLY',q,a),n.node('CombineXYZ',n.mul(clock,.26*(k+1)),n.mul(clock,.46),0).outputs[0])
        waves=n.add(waves,n.mul([.64,.26,2.5][k],n.noise(xyz,1,3)))
    depth=n.noise(q,.00067,5,.59)
    bump=n.node('Bump')
    for key,v in [('Distance',1.15),('Height',waves),('Strength',n.ramp(d,13000,520,.09,.58))]:n.set(bump,key,v)
    for key,v in [('Metallic',.24),('Roughness',n.ramp(d,200,6200,.175,.34)),('Normal',bump.outputs[0]),('Base Color',n.mix(n.ramp(depth,.31,.78),(.005,.049,.094),(.027,.294,.31)))]:n.set(p,key,v)
    fade=n.ramp(d,15500,64000)
    n.finish(n.mixs(fade,n.aerial(p.outputs[0]),n.node('BsdfTransparent').outputs[0]))
    b=Batch('Shoals',root);b.box((0,0,-4),(140000,140000,8),m)
    b.finish().visible_shadow=False
    # Ridged granite escarpments and forest along a fjord
    m,n=new('Marine forest')
    q=n.node('TexCoord').outputs['Object'];z=n.node('SeparateXYZ',q).outputs[2]
    slope=n.node('SeparateXYZ',n.node('NewGeometry').outputs['Normal']).outputs[2]
    c=n.mix(n.ramp(n.noise(q,.017,5),.32,.69),(.017,.039,.016),(.116,.189,.041))
    c=n.mix(n.ramp(slope,.89,.43),c,(.149,.146,.122))
    c=n.mix(n.ramp(z,10,1),c,(.47,.38,.22))
    p=n.node('BsdfPrincipled');n.set(p,0,c)
    tree=n.node('Bump')
    n.set(tree,'Height',n.noise(q,.09,3));n.set(tree,'Distance',3.8);n.set(tree,'Strength',.56)
    n.set(p,'Normal',tree.outputs[0]);n.finish(n.aerial(p.outputs[0]))
    size=301
    verts=[];faces=[]
    for j in range(size):
        y=(j-143)/150
        y=14000*y*abs(y)
        for i in range(size):
            x=(i-150)/150;x=14000*x*abs(x)
            k=perlin.fractal((x*.00048,y*.00048,17.2),.84,2.17,7)
            h=perlin.ridged_multi_fractal((x*.00061,y*.00061,3.74),1.,2.11,6,1.,1.86)
            coast=max(x-927+275*cos(y*.003),y-3150+780*cos(x*.0018),-x-6360+y*.15)
            sh=coast+k*min(1500,280+abs(coast)*.26)
            Z=-86+smooth(-370,260,sh)*86+smooth(-35,2350,sh)*(154+h*459)+sh*.036
            verts.append((x,y,Z))
            if i*j:
                p=j*size+i;faces.append((p-1-size,p-size,p,p-1))
    mesh=bpy.data.meshes.new('Bathymetry');mesh.from_pydata(verts,[],faces);mesh.materials.append(m)
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    link(bpy.data.objects.new('Rift coast',mesh),root,(0,0,0))
