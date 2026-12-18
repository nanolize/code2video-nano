import bpy,sys,os
sys.path.insert(0,os.path.abspath('src'))
import optics,world,launch,station,carriage
from geometry import *
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
tier=os.getenv('TIER','preview' if os.getenv('PREVIEW')=='1' else 'final')
s=optics.configure(tier)
def cam(t):
    a,b,l=camera_pose(t)
    v=Vector(b)-Vector(a)
    yaw=atan2(-v.x,v.y)
    approx=radians(curve(t,[(p[0],p[2]) for p in POSE]))+pi/2
    yaw+=tau*round((approx-yaw)/tau)
    return a,(pi/2+atan2(v.z,hypot(v.x,v.y)),0,yaw),l,v.length
c=bpy.data.cameras.new('Flight lens')
c.clip_start=.24;c.clip_end=95000000;c.sensor_width=36;c.dof.use_dof=True;c.dof.aperture_fstop=11
s.camera=o=link(bpy.data.objects.new('Meridian',c),None,(0,0,0))
anim(o,'location',lambda t:cam(t)[0],step=.25)
anim(o,'rotation_euler',lambda t:cam(t)[1],step=.25)
anim(c,'lens',lambda t:cam(t)[2],step=2)
anim(c.dof,'focus_distance',lambda t:cam(t)[3],step=2)
world.make(s)
world.tether()
sea=empty('Mean sea level')
anim(sea,'location',lambda t:(0,0,-altitude(t)),11.9,41,.25)
hub=empty('Geosynchronous transfer')
anim(hub,'location',lambda t:(0,0,H-altitude(t)),12,41,.25)
for a,p in [(carriage,()),(launch,(sea,)),(station,(hub,))]:
    print('Building',a.__name__,flush=True)
    a.build(*p)
import earth,clouds
earth.build(sea)
clouds.build(sea)
linearize()
s.frame_set(1)
s.render.filepath='//out/frames/frame_'
print('Total',len(s.objects),'objects',sum(len(m.polygons) for m in bpy.data.meshes),'base faces',flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('scene.blend' if tier=='final' else 'preview.blend'),compress=True)
