"""Extract system font *outlines* only. Winding fill, antialiasing,
animation and compositing are done entirely on the GPU."""
import ctypes as ct
import numpy as np

P=ct.c_void_p
I=ct.c_int
D=ct.c_double
B=ct.c_char_p
class Segment(ct.Union):
    _fields_=[('header',I*2),('point',D*2)]
class Path(ct.Structure):
    _fields_=[('status',I),('data',ct.POINTER(Segment)),('count',I)]
lib=ct.CDLL('libcairo.so.2')
def api(name,ret,*args):
    f=getattr(lib,'cairo_'+name)
    f.restype=ret
    f.argtypes=args
    return f

def letters(act):
    surface=api('recording_surface_create',P,I,P)(0x3000,None)
    cr=api('create',P,P)(surface)
    api('set_tolerance',None,P,D)(cr,.05)
    move=api('move_to',None,P,D,D)
    text=api('text_path',None,P,B)
    extents=api('text_extents',None,P,B,ct.POINTER(D))
    bounds=(D*6)()
    def line(msg,font,size,bold,x,y,tracking):
        api('select_font_face',None,P,B,I,I)(cr,font,0,bold)
        api('set_font_size',None,P,D)(cr,size)
        for ch in msg:
            move(cr,x,y)
            text(cr,ch.encode())
            extents(cr,ch.encode(),bounds)
            x+=bounds[4]+tracking
    line('ABYSSAL BLOOM',b'Nimbus Sans',13,1,18,22,3.35)
    line('ACT '+('I','II','III')[act],b'Nimbus Sans',13,1,238,22,3.2)
    line(('Sunlit Coral Canyon','Jellyfish Bloom','Abyssal Cathedral')[act],b'P052',46,0,16,79,.54)
    path=api('copy_path_flat',ct.POINTER(Path),P)(cr)
    vertices=[]
    k=0
    while k<path.contents.count:
        data=path.contents.data
        op,n=data[k].header
        if op==0:
            anchor=prev=tuple(data[k+1].point)
        if op==1:
            point=tuple(data[k+1].point)
            vertices.extend((anchor,prev,point))
            prev=point
        k+=n
    api('path_destroy',None,ct.POINTER(Path))(path)
    api('destroy',None,P)(cr)
    api('surface_destroy',None,P)(surface)
    return np.array(vertices,'f4')
