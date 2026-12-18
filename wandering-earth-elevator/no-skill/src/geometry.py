import bpy
from mathutils import Vector,Euler
from timing import *
from materials import mat,glow
def link(o,parent,loc):
    bpy.context.collection.objects.link(o)
    if parent:o.parent=parent
    o.location=loc
    return o
def empty(name,parent=None,loc=(0,0,0)):
    return link(bpy.data.objects.new(name,None),parent,loc)
def anim(obj,prop,fn,start=0,end=45,step=2):
    first=1+start*FPS;last=1+end*FPS
    for i in range(ceil((last-first)/step)+1):
        f=min(last,first+i*step)
        setattr(obj,prop,fn(seconds(f)))
        obj.keyframe_insert(data_path=prop,frame=f)
def linearize():
    for ac in bpy.data.actions:
        for fc in ac.fcurves:
            for key in fc.keyframe_points:key.interpolation='LINEAR'
            fc.update()
def basis(a,b):
    z=(Vector(b)-Vector(a)).normalized()
    x=Vector((0,0,1)).cross(z).normalized() if abs(z.z)<.99 else Vector((0,1,0)).cross(z).normalized()
    return x,z.cross(x),z
class Batch:
    def __init__(self,name,parent=None):
        self.name=name;self.parent=parent;self.v=[];self.f=[];self.indices=[];self.mats={};self.smooth=[]
    def add(self,p,faces,material,smooth=False):
        idx=self.mats.setdefault(material,len(self.mats))
        start=len(self.v);self.v.extend(tuple(q) for q in p)
        for f in faces:
            self.f.append(tuple(i+start for i in f));self.indices.append(idx)
            self.smooth.append(smooth and len(f)<=4)
    def face(self,points,material):self.add(points,[range(len(points))],material)
    def block(self,c,x,y,z,material):
        a=c-x-y;b=c+x-y;d=c-x+y;e=c+x+y
        self.add([a-z,b-z,e-z,d-z,a+z,b+z,e+z,d+z],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)
    def box(self,center,size,material,rot=None):
        a,b,c=(s*.5 for s in size)
        x=Vector((a,0,0));y=Vector((0,b,0));z=Vector((0,0,c))
        if rot is not None:
            R=Euler((0,0,rot) if isinstance(rot,(float,int)) else rot).to_matrix()
            x=R@x;y=R@y;z=R@z
        self.block(Vector(center),x,y,z,material)
    def beam(self,a,b,width,material,depth=None):
        x,y,z=basis(a,b)
        self.block((Vector(a)+Vector(b))*.5,x*(width/2),y*((depth or width)/2),(Vector(b)-Vector(a))*.5,material)
    def pipe(self,a,b,r,material,n=10,r2=None):
        x,y,z=basis(a,b);n=int(n)
        ring=[x*cos(tau*i/n)+y*sin(tau*i/n) for i in range(n)]
        self.add([Vector(a)+r*v for v in ring]+[Vector(b)+(r if r2==None else r2)*v for v in ring],[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[range(n-1,-1,-1),range(n,2*n)],material,n>=12)
    def revolve(self,center,material,n,m,fn,wrap):
        self.add([Vector(center)+Vector(fn(tau*i/n,j/m)) for j in range(m+int(not wrap)) for i in range(n)],[(j*n+i,j*n+(i+1)%n,((j+1)%(m+int(not wrap)))*n+(i+1)%n,((j+1)%(m+int(not wrap)))*n+i) for j in range(m) for i in range(n)],material,True)
    def ring(self,center,r,tube,material,n=64,m=6):
        self.revolve(center,material,n,m,lambda a,b:((r+tube*cos(b*tau))*cos(a),(r+tube*cos(b*tau))*sin(a),tube*sin(b*tau)),True)
    def ball(self,center,r,material,n=12,m=8):
        x,y,z=(r,r,r) if isinstance(r,(int,float)) else r
        self.revolve(center,material,n,m,lambda a,b:(x*sin(b*pi)*cos(a),y*sin(b*pi)*sin(a),-z*cos(b*pi)),False)
    def finish(self,bevel=0):
        me=bpy.data.meshes.new(self.name);me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.indices);me.polygons.foreach_set('use_smooth',self.smooth)
        me.update();o=link(bpy.data.objects.new(self.name,me),self.parent,(0,0,0))
        if bevel:
            b=o.modifiers.new('Weathered edges','BEVEL');b.width=bevel;b.segments=2;b.limit_method='ANGLE';b.angle_limit=.65;b.harden_normals=True
        return o
