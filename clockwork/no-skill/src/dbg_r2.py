import sys, os, numpy as np
sys.path.insert(0, 'src')
import render as RR
import moderngl as mgl
R = RR.Renderer(960, 540, 8)
ctx = R.ctx
def rd(tag):
    acc = np.frombuffer(R.f_acc.read(components=4, dtype='f4'), 'f4').reshape(540, 960, 4)
    print(tag, 'mean a', acc[..., 3].mean())
f = R.f_acc
f.use(); ctx.disable(mgl.DEPTH_TEST); ctx.disable(mgl.BLEND)
f.clear(0, 0, 0, 0, depth=1.0)
R.v_bg.render(); rd('plain (expect 1)')
ctx.enable(mgl.BLEND); ctx.blend_func = (mgl.ONE, mgl.ONE)
R.v_bg.render(); rd('blend no depth test (expect 2)')
ctx.enable(mgl.DEPTH_TEST); ctx.depth_func = '<='
R.v_bg.render(); rd('blend + depth<= (expect 3)')
f.depth_mask = False
R.v_bg.render(); rd('blend + depth<= + nomask (expect 4)')
f.depth_mask = True
f.color_mask = (False, False, False, False); f.clear(depth=1.0); rd('after depth-only clear (expect 4)')
f.color_mask = (True, True, True, True)
R.v_bg.render(); rd('again (expect 5)')

