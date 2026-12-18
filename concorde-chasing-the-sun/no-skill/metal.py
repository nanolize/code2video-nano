from production import *
def mesh(n,vs,fs,m,parent=None,smooth=False,bevel=0,p=(0,0,0)):
 d=b.meshes.new(n);d.from_pydata(vs,[],fs);d.update()
 if m:d.materials.append(m)
 if smooth:d.polygons.foreach_set('use_smooth',[True]*len(fs))
 o=obj(n,d,p,parent)
 if bevel:
  a=o.modifiers.new('milled','BEVEL');a.width=bevel;a.segments=3;a.harden_normals=True;a.angle_limit=.65
 return o
def grid(n,rows,m,parent=None,loop=False,flip=False):
 w=len(rows[0]);fs=[]
 for j in range(len(rows)-1):
  for i in range(w if loop else w-1):
   a=j*w+i;c=j*w+(i+1)%w;fs.append((a,c,c+w,a+w)[::(-1 if flip else 1)])
 return mesh(n,sum(rows,[]),fs,m,parent,True)
def box(n,p,d,m,parent=None,bevel=0,rot=(0,0,0)):
 a,h,c=[x/2 for x in d];o=mesh(n,[(x,y,z) for z in (-c,c) for y in (-h,h) for x in (-a,a)],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(3,2,6,7),(2,0,4,6),(1,3,7,5)],m,parent,False,bevel,p);o.rotation_euler=rot;return o
def path(n,pts,w,m,parent=None):
 d=b.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=w;d.bevel_resolution=1;d.use_fill_caps=True
 sp=d.splines.new('POLY');sp.points.add(len(pts)-1);sp.points.foreach_set('co',[v for p in pts for v in (*p,1)])
 d.materials.append(m);return obj(n,d,parent=parent)
def rod(n,a,c,w,m,parent=None):return path(n,[a,c],w,m,parent)
def lathe(n,p,profile,m,parent=None,axis='Z',N=48):
 rows=[[(rad*cos(i*tau/N),rad*sin(i*tau/N),z) for i in range(N)] for rad,z in profile]
 o=grid(n,rows,m,parent,True);o.location=p
 if axis=='X':o.rotation_euler.y=pi/2
 if axis=='Y':o.rotation_euler.x=pi/2
 return o
def disk(n,p,r,h,m,parent=None,axis='Z',N=40):
 k=min(h*.18,r*.065)
 return lathe(n,p,[(0,-h/2),(r-k,-h/2),(r,k-h/2),(r,h/2-k),(r-k,h/2),(0,h/2)],m,parent,axis,N)
def ring(n,p,r,w,m,parent=None,axis='Z',N=48):
 return lathe(n,p,[(r+cos(i*tau/10)*w,sin(i*tau/10)*w) for i in range(11)],m,parent,axis,N)
def label(txt,p,size,m,parent=None,rot=(pi/2,0,0),stretch=1):
 d=b.curves.new(txt,'FONT');d.body=txt;d.align_x='CENTER';d.align_y='CENTER';d.size=size;d.space_character=1.09;d.resolution_u=5;d.materials.append(m)
 o=obj(txt,d,p,parent);o.rotation_euler=rot;o.scale.x=stretch;return o
def interp(x,L,k):
 j=next((i for i in range(len(L)-1) if L[i+1][0]>=x),len(L)-2)
 def slope(i):return (L[i+1][k]-L[i][k])/(L[i+1][0]-L[i][0])
 def deriv(i):
  if i==0:return slope(0)
  if i==len(L)-1:return slope(i-1)
  a,c=slope(i-1),slope(i)
  return 2*a*c/(a+c) if a*c>0 else 0
 a,c=L[j],L[j+1];h=c[0]-a[0];u=sat((x-a[0])/h)
 return a[k]+(c[k]-a[k])*u*u*(3-2*u)+h*u*(1-u)*((1-u)*deriv(j)-u*deriv(j+1))
white=mat('Alclad • lait','EBEAE6',.14,.245,coat=.36)
silver=mat('Aluminium','AFB6BD',.63,.31)
edge=mat('Satin chrome','DCE3E7',.84,.225)
blue=mat('Bleu','1B3B7A',.22,.26)
red=mat('Rouge','C8282B',.16,.26)
ink=mat('Noir','171C20',.22,.38)
joint=mat('Joint','68747C',.36,.45)
black=mat('Recess','08090D',.05,.69)
darksteel=mat('Inconel','514E4E',.8,.29)
steel=mat('Titanium','82796F',.81,.29)
glass=mat('Quartz','F6FBFF',.02,.042,glass=.98,coat=.19)
amber=mat('Tungsten','FFA14C',light=3)
nav=[mat('Port','FF1710',light=26),mat('Tail','FFFAEB',light=25),mat('Starboard','00FF7C',light=25)]
root=obj('F-WTSS / 001')
ports=[10,7.1,4.2,1.3,-1.6]
def noise(t,vec,scale,detail=4):
 n=node(t,'ShaderNodeTexNoise');link(t,n,0,vec);link(t,n,'Scale',scale);link(t,n,'Detail',detail);return n.outputs[0]
def mathn(t,op,*args):
 n=node(t,'ShaderNodeMath');n.operation=op
 for i,v in enumerate(args):link(t,n,i,v)
 return n.outputs[0]
def mix(t,fac,a,c):
 n=node(t,'ShaderNodeMixRGB');link(t,n,0,fac);link(t,n,1,rgb(a));link(t,n,2,rgb(c));return n.outputs[0]
def bump(m,fac,dist,strength):
 t=m.node_tree;n=node(t,'ShaderNodeBump')
 link(t,n,'Strength',strength);link(t,n,'Distance',dist);link(t,n,'Height',fac);link(t,bs(m),'Normal',n.outputs[0])
def tex(t,ob=None):
 n=node(t,'ShaderNodeTexCoord');n.object=ob;return n.outputs['Object']
for m,sz in [(white,3),(silver,14),(edge,130),(steel,65),(ink,27)]:
 t=m.node_tree;v=noise(t,tex(t,root),sz,3)
 link(t,bs(m),'Roughness',mathn(t,'ADD',.145,mathn(t,'MULTIPLY',v,.245 if m!=ink else .5)))
 bump(m,v,.002 if sz<10 else .00025,.18)
