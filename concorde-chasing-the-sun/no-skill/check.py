import sys,os
sys.path.insert(0,os.getcwd())
from aircraft import *
plane()
s.world=b.worlds.new('w');s.world.color=(.45,.52,.7)
sun=lamp('sun','SUN',5,(0,0,0),'FFEFD9',.01);sun.rotation_euler=(.8,.7,0)
for i,eye in enumerate([(85,31,2),(4,-38,-2),(19,-8,56),(12,24,2)]):
 cam.location=eye;look(cam,(0,18,0) if i==3 else (0,0,0));cam.data.lens=[51,26,35,35][i];cam.data.dof.use_dof=False
 s.frame_set([1,391,801,600][i])
 r.filepath=os.path.abspath('out/review/air%d.png'%i);bpy.ops.render.render(write_still=True)
