import bpy
from timing import *
def configure(tier):
    s=bpy.context.scene
    r=s.render
    r.engine='CYCLES'
    c=s.cycles
    p=bpy.context.preferences.addons['cycles'].preferences
    for kind in ('CUDA','OPTIX','HIP','METAL'):
        try:
            p.compute_device_type=kind
            p.refresh_devices()
            if any(d.type==kind for d in p.devices):
                for d in p.devices:d.use=d.type==kind
                c.device='GPU'
                break
        except (TypeError,AttributeError,RuntimeError): pass
    else:c.device='CPU'
    s.frame_start=FRAME_START;s.frame_end=FRAME_END
    r.resolution_x,r.resolution_y,c.samples={'proof':(480,270,8),'draft':(640,360,3),'board':(960,540,3),'still':(1280,720,16),'preview':(960,540,6),'look':(1280,720,40),'final':(1920,1080,32)}[tier]
    r.resolution_percentage=100;r.fps=24;r.fps_base=1
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=15
    r.use_motion_blur=True;r.motion_blur_shutter=.5
    c.seed=SEED;c.use_animated_seed=False
    c.use_adaptive_sampling=True;c.adaptive_min_samples=8;c.adaptive_threshold=.052
    c.max_bounces=4;c.diffuse_bounces=1;c.glossy_bounces=2;c.transmission_bounces=3;c.transparent_max_bounces=10;c.volume_bounces=0
    c.volume_step_rate=6;c.volume_max_steps=16;c.sample_clamp_indirect=5
    c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE'
    if hasattr(c,'denoising_use_gpu'):c.denoising_use_gpu=True
    s.view_layers[0].cycles.use_denoising=True
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0;s.view_settings.gamma=1
    r.use_compositing=True
    r.use_persistent_data=True
    if hasattr(r,'compositor_device'):r.compositor_device='CPU'
    s.view_layers[0].use_pass_z=True
    s.use_nodes=True
    g=s.node_tree;g.nodes.clear()
    a=g.nodes.new('CompositorNodeRLayers')
    l=g.nodes.new('CompositorNodeGlare');l.glare_type='FOG_GLOW';l.quality='HIGH'
    print('compositor',list(l.inputs.keys()))
    if 'Threshold' in l.inputs:
        for key,value in [('Threshold',3.6),('Strength',.07),('Size',.32)]:l.inputs[key].default_value=value
    else:l.threshold=3.6;l.size=7;l.mix=-.93
    g.links.new(a.outputs[0],l.inputs[0]);g.links.new(l.outputs[0],g.nodes.new('CompositorNodeComposite').inputs[0])
    return s
