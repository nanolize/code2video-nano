import bpy
def device(s):
 p=bpy.context.preferences.addons['cycles'].preferences
 p.refresh_devices()
 found=[]
 for backend in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
  try:p.compute_device_type=backend
  except: continue
  g=p.get_devices_for_type(backend)
  found=any(d.type==backend for d in g)
  if found:
   for d in p.devices:d.use=d.type==backend
   break
 cy=s.cycles
 cy.device='GPU' if found else 'CPU'
 if hasattr(cy,'denoising_use_gpu'):cy.denoising_use_gpu=bool(found)
if __name__=='__main__':device(bpy.context.scene)
