import os,sys,bpy
sys.path.insert(0,os.path.abspath('src'))
from optics import *
bpy.ops.wm.read_factory_settings(use_empty=True)
s=configure('proof')
s.world=bpy.data.worlds.new('sky');s.world.color=(.23,.39,.6)
bpy.ops.object.camera_add(location=(0,-10,2),rotation=(1.35,0,0));s.camera=bpy.context.object
bpy.ops.object.light_add(type='SUN',rotation=(.5,-.56,0));bpy.context.object.data.energy=3
bpy.ops.mesh.primitive_plane_add(size=50,location=(0,0,-1))
for i in range(4):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.83,location=(2*i-3,0,0))
    o=bpy.context.object;m=bpy.data.materials.new('test');m.use_nodes=True;o.data.materials.append(m)
    n=m.node_tree.nodes.get('Principled BSDF').inputs
    n['Metallic'].default_value=float(i==1);n['Coat Weight'].default_value=float(i==2)
    n['Roughness'].default_value=.12 if i else .7;n['Base Color'].default_value=(.8,.27,.04,1)
    if i==3:n['Emission Color'].default_value=(1,.4,.1,1);n['Emission Strength'].default_value=7
    o.keyframe_insert('location',frame=1);o.location.z+=1;o.keyframe_insert('location',frame=5)
bpy.ops.mesh.primitive_cube_add(location=(0,-1,0))
m=bpy.data.materials.new('mist');m.use_nodes=True;bpy.context.object.data.materials.append(m)
g=m.node_tree;v=g.nodes.new('ShaderNodeVolumeScatter');v.inputs['Density'].default_value=.2;out=g.nodes['Material Output'];g.links.remove(out.inputs[0].links[0]);g.links.new(v.outputs[0],out.inputs[1])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('proof.blend'))
