import bpy,os,sys,math,random
from mathutils import Vector,Euler,Matrix
from timing import *
from device import device
b=bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
r=s.render
tier=os.getenv('TIER','final')
r.engine='CYCLES'
s.frame_start=1;s.frame_end=2520
r.resolution_x,r.resolution_y,ns=dict(board=(960,540,3),preview=(960,540,6),still=(1280,720,16),look=(1280,720,40),final=(1920,1080,48),test=(576,324,3),probe=(320,180,3))[tier]
r.resolution_percentage=100;r.fps=24;r.fps_base=1.
r.use_motion_blur=True;r.motion_blur_shutter=.5;r.use_compositing=True
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=15
r.filepath='//out/frames/frame_####'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
cy=s.cycles
cy.samples=ns;cy.seed=SEED;cy.use_animated_seed=False
cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';s.view_layers[0].cycles.use_denoising=True
cy.use_adaptive_sampling=ns>10;cy.adaptive_min_samples=min(8,ns);cy.adaptive_threshold=.033
cy.max_bounces=8;cy.diffuse_bounces=3;cy.glossy_bounces=4;cy.transmission_bounces=6;cy.transparent_max_bounces=12;cy.volume_bounces=2
if hasattr(r,'compositor_device'):r.compositor_device='CPU'
r.use_persistent_data=True
device(s)
s.use_nodes=True
nt=s.node_tree;nt.nodes.clear()
def node(t,name):
 n=t.nodes.new(name);n.location=(len(t.nodes)%9*210,-len(t.nodes)//9*280);return n
def put(t,a,c):
 if isinstance(c,bpy.types.NodeSocket):t.links.new(c,a)
 else:a.default_value=c
def link(t,n,i,c):put(t,n.inputs[i],c)
rl=node(nt,'CompositorNodeRLayers');gl=node(nt,'CompositorNodeGlare')
gl.glare_type='FOG_GLOW';gl.quality='HIGH'
if gl.inputs.get('Threshold'):
 for k,v in [('Threshold',3.6),('Strength',.072),('Size',.35)]:gl.inputs[k].default_value=v
else:gl.threshold=3.6;gl.mix=-.93;gl.size=8
link(nt,gl,0,rl.outputs[0]);link(nt,node(nt,'CompositorNodeComposite'),0,gl.outputs[0])
def obj(name,d=None,p=(0,0,0),parent=None):
 o=b.objects.new(name,d);s.collection.objects.link(o);o.parent=parent;o.location=p;return o
cam=obj('Angenieux',b.cameras.new('35 mm'));s.camera=cam
cam.data.clip_start=.012;cam.data.clip_end=100000;cam.data.sensor_width=36;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=7
def rgb(c):
 if not isinstance(c,str):return c
 return tuple(((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1.,)
def material(name):
 m=b.materials.new(name);m.use_nodes=True;m.cycles.emission_sampling='NONE'
 t=m.node_tree;t.nodes.clear()
 return m,t,node(t,'ShaderNodeOutputMaterial')
def mat(name,c,metal=0,rough=.34,light=0,coat=0,glass=0):
 m,t,out=material(name);p=node(t,'ShaderNodeBsdfPrincipled');link(t,out,0,p.outputs[0])
 for key,v in [('Base Color',rgb(c)),('Metallic',metal),('Roughness',rough),('Emission Color',rgb(c)),('Emission Strength',light),('Coat Weight',coat),('Transmission Weight',glass),('IOR',1.46)]:link(t,p,key,v)
 return m
def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def lamp(name,kind,p,loc,col,size,parent=None):
 d=b.lights.new(name,kind);d.energy=p;d.color=rgb(col)[:3]
 if kind=='AREA':d.shape='DISK';d.size=size
 elif kind=='SUN':d.angle=size
 else:d.shadow_soft_size=size
 return obj(name,d,loc,parent)
def look(o,q):o.rotation_euler=(Vector(q)-o.location).to_track_quat('-Z','Y').to_euler()
def bake(owner,path,keys):
 keys=list(keys)
 if not keys:return
 root=owner.id_data
 if owner!=root:path=owner.path_from_id(path)
 if not root.animation_data:root.animation_data_create()
 if not root.animation_data.action:root.animation_data.action=b.actions.new(root.name+' film')
 a=root.animation_data.action
 if isinstance(keys[0][1],(int,float)):keys=[(f,(v,)) for f,v in keys]
 for i in range(len(keys[0][1])):
  fc=a.fcurves.new(data_path=path,index=i)
  fc.keyframe_points.add(len(keys));fc.keyframe_points.foreach_set('co',[z for f,v in keys for z in (f,v[i])])
  for k in fc.keyframe_points:k.interpolation='LINEAR'
  fc.update()
 if hasattr(a,"slots"):root.animation_data.action_slot=a.slots[0]
def anim(o,path,fn,lo=1,hi=2520,stride=2):
 times=set(range(lo,hi,stride))|{hi}
 for f in cuts:
  if lo<f<=hi:times.update([f-.75,f+.0,f-.25,f-1])
 bake(o,path,[(t,fn(round(t))) for t in sorted(times)])
def save(file='scene.blend'):
 s.frame_set(1);bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(file),compress=False)
