import sys,os
sys.path.insert(0,os.getcwd())
os.environ['TIER']='probe'
from production import *
s.world=b.worlds.new('blue');s.world.color=(.12,.22,.4)
for i,m in enumerate([mat('t','EBEAE6',coat=.5),mat('n','998877',.9),mat('g','FFFFFF',glass=.96),mat('glint','FF7733',light=15)]):
 bpy.ops.mesh.primitive_uv_sphere_add(radius=.66 if i!=3 else .1,location=(i*1.5-1.5,0,0));o=bpy.context.object;o.data.materials.append(m)
l=lamp('key','AREA',350,(1,-2,3),'FFDFBA',1);look(l,(0,0,0));bake(l.data,'energy',[(1,350),(45,350),(60,0)])
bake(cam,'location',[(1,(-1,-8,0)),(30.25,(1,-8,0)),(30.75,(0,-7,2)),(60,(0,-7,.3))]);cam.rotation_euler.x=pi/2;cam.data.dof.focus_distance=8
save('proof.blend')
