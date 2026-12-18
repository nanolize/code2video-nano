"""Run with -b scene.blend -P landmarks.py. Pure read-only inspection of baked keys."""
import bpy,os,sys,json,csv,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,os.getcwd())
from timing import *
s=bpy.context.scene
root=bpy.data.objects['F-WTSS / 001']
def ray(f):
 s.frame_set(f)
 eye=s.camera.matrix_world.translation
 targets={'fin':(0,-19.3,8.03),'nose':(0,30,-.42),'hinge':(0,20,-.39),'right':(12.8,-15,-1.21),'left':(-12.8,-15,-1.21),'dial':(-.185,17.747,.26),'temperature':(.16,17.75,.281),'engine':(4.88,-17.5,-1.52)}
 for j in range(5):targets['quartz%d'%(j+1)]=(0,10-2.9*j,1.49)
 for k,p in targets.items():
  targets[k]=root.matrix_world@Vector(p)
 targets['Moon']=bpy.data.objects['Corona'].matrix_world.translation
 targets['nose']=bpy.data.objects['Droop hinge'].matrix_world@Vector((0,10,-.03))
 info=dict(frame=f,lens=round(s.camera.data.lens,2),focus=round(s.camera.data.dof.focus_distance,3),eye=[round(q,3) for q in eye],euler=[round(q,5) for q in s.camera.rotation_euler])
 for k,p in targets.items():
  a=world_to_camera_view(s,s.camera,p)
  info[k]=[round(q,4) for q in a]
 return info
frames=sorted(set(bench+cuts+[i-1 for i in cuts[1:]]+list(range(562,654,4))+list(range(1442,1719,6))))
rows=[ray(f) for f in frames]
with open('positions.json','w') as out:json.dump(rows,out,indent=1)
