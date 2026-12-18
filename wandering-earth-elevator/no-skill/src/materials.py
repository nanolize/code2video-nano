import bpy
from timing import *
class Nodes:
    def __init__(self,tree):self.tree=tree
    def set(self,node,key,val):
        s=node.inputs[key]
        if hasattr(val,'node'):self.tree.links.new(val,s)
        elif s.type=='RGBA':s.default_value=(*val,1) if isinstance(val,(tuple,list)) else (val,val,val,1)
        elif s.type=='VECTOR':s.default_value=val if isinstance(val,(tuple,list)) else (val,)*3
        else:s.default_value=val
        return node
    def node(self,typ,*vs,**opts):
        n=self.tree.nodes.new('ShaderNode'+typ)
        for k,v in opts.items():setattr(n,k,v)
        for i,v in enumerate(vs):
            if v is not None:self.set(n,i,v)
        return n
    def op(self,op,*vs):return self.node('Math',*vs,operation=op).outputs[0]
    def add(self,x,y):return self.op('ADD',x,y)
    def sub(self,x,y):return self.op('SUBTRACT',x,y)
    def mul(self,x,y):return self.op('MULTIPLY',x,y)
    def power(self,x,y):return self.op('POWER',x,y)
    def vec(self,op,*vs):return self.node('VectorMath',*vs,operation=op).outputs[1 if op in ('LENGTH','DOT_PRODUCT','DISTANCE') else 0]
    def mix(self,x,a,b):return self.node('MixRGB',x,a,b).outputs[0]
    def scale(self,a,s):return self.vec('SCALE',a,None,None,s)
    def ramp(self,x,a,b,c=0,d=1):return self.node('MapRange',x,a,b,c,d,interpolation_type='SMOOTHSTEP').outputs[0]
    def noise(self,x,s,d=3,rough=.58,col=0):
        n=self.node('TexNoise',x)
        for k,v in [('Scale',s),('Detail',d),('Roughness',rough)]:self.set(n,k,v)
        return n.outputs[col]
    def value(self,fn,start=0,end=45,step=5):
        from geometry import anim
        s=self.node('Value').outputs[0]
        anim(s,'default_value',fn,start,end,step)
        return s
    def emit(self,c,s=1):return self.node('Emission',c,s).outputs[0]
    def mixs(self,t,a,b):return self.node('MixShader',t,a,b).outputs[0]
    def finish(self,s,volume=False):
        n=self.node('OutputMaterial');self.set(n,int(volume),s)
    def aerial(self,s):
        n=self.node('Group',node_tree=air());self.set(n,0,s);return n.outputs[0]
def new(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();m.cycles.emission_sampling='NONE'
    return m,Nodes(m.node_tree)
def air():
    g=bpy.data.node_groups.get('Salt haze')
    if g:return g
    g=bpy.data.node_groups.new('Salt haze','ShaderNodeTree')
    for k in ['INPUT','OUTPUT']:g.interface.new_socket(name='Surface',in_out=k,socket_type='NodeSocketShader')
    n=Nodes(g)
    cam=n.node('CameraData')
    z=n.op('ABSOLUTE',n.node('SeparateXYZ',n.node('NewGeometry').outputs['Incoming']).outputs[2])
    grazing=n.power(n.sub(1,z),3.5)
    k=n.add(.00004,n.mul(.000145,grazing))
    d=n.op('MAXIMUM',0,n.sub(cam.outputs['View Distance'],34))
    optical=n.mul(k,n.mul(d,n.value(lambda t:(1+altitude(t)/5600)**-1.3*(1-smooth(33000,115000,altitude(t))))))
    T=n.power(e,n.mul(-1,optical))
    bg=n.mix(grazing,(.29,.52,.83),(1.1,1.37,1.6))
    l=n.node('LightPath')
    fac=n.mul(n.sub(1,T),n.add(l.outputs['Is Camera Ray'],l.outputs['Is Glossy Ray']))
    out=n.mixs(fac,g.nodes.new('NodeGroupInput').outputs[0],n.emit(bg))
    n.set(g.nodes.new('NodeGroupOutput'),0,out)
    return g
def glow(name,color,power=1):
    if name in bpy.data.materials:return bpy.data.materials[name]
    m,n=new(name);n.finish(n.aerial(n.emit(color,power)));return m
def mat(name,color,metal=.25,rough=.46,wear=1,edge=0):
    if name in bpy.data.materials:return bpy.data.materials[name]
    m,n=new(name);base=color
    p=n.node('BsdfPrincipled')
    if wear:
        q=n.node('TexCoord').outputs['Object']
        a=n.noise(n.vec('MULTIPLY',q,(1.,1.,.072)),1.2,2.5)
        b=n.noise(q,.163,3)
        dist=n.node('CameraData').outputs['View Distance']
        mask=n.mul(n.ramp(dist,3900,680),n.mul(n.ramp(a,.43,.73),n.ramp(b,.23,.64)))
        tint=n.mul(mask,.65*wear)
        base=n.mix(tint,color,tuple(x*c for x,c in zip(color,(.29,.185,.106))))
        rough=n.add(rough,n.mul(tint,.31))
        if edge:
            bevel=n.node('Bevel',edge,samples=2)
            bump=n.node('Bump')
            for k,v in [('Strength',.17),('Distance',.029),('Height',n.add(b,n.mul(a,.19))),('Normal',bevel.outputs[0])]:n.set(bump,k,v)
            n.set(p,'Normal',n.vec('NORMALIZE',bump.outputs[0]))
    for k,v in [('Base Color',base),('Metallic',metal),('Roughness',rough)]:n.set(p,k,v)
    n.finish(n.aerial(p.outputs[0]))
    return m
