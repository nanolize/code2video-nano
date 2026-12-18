"""Load simple TrueType contours as geometry. GL does the scan conversion."""
from array import array
from pathlib import Path
from struct import unpack_from
import moderngl as gl

class Typeface:
    """Only the format 4 cmap and simple glyphs used by the film's ASCII titles."""
    def __init__(self, name):
        data = Path('/usr/share/fonts/truetype/liberation',name+'.ttf').read_bytes()
        self.u = u = lambda i: unpack_from('>H',data,i)[0]
        self.s = lambda i: unpack_from('>h',data,i)[0]
        self.data = data
        tables = {}
        for i in range(u(4)):
            key,_,offset,_ = unpack_from('>4sIII',data,12+16*i)
            tables[key] = offset
        self.units = u(tables[b'head']+18)
        self.loca = tables[b'loca']
        self.long = u(tables[b'head']+50)
        self.glyf = tables[b'glyf']
        self.metrics = tables[b'hmtx']
        cmap = tables[b'cmap']
        for i in range(u(cmap+2)):
            platform,encoding,start = unpack_from('>HHI',data,cmap+4+8*i)
            if (platform,encoding)==(3,1) and u(cmap+start)==4:
                self.map = cmap+start
                break

    def glyph(self, ch):
        u = self.u
        code = ord(ch)
        size = u(self.map+6)
        end = self.map+14
        while u(end)<code:
            end += 2
        start = end+size+2
        delta = u(start+size)
        k = start+2*size
        if u(k):
            code = u(k+u(k)+2*(code-u(start)))
        return (code+delta)&65535

    def paths(self, index):
        if self.long:
            a = self.glyf+unpack_from('>I',self.data,self.loca+4*index)[0]
        else:
            a = self.glyf+2*self.u(self.loca+2*index)
        count = self.s(a)
        assert count>0
        ends = unpack_from('>'+str(count)+'H',self.data,a+10)
        k = a+10+2*count
        k += 2+self.u(k)
        flags = []
        while len(flags)<=ends[-1]:
            f = self.data[k]
            k += 1
            flags.append(f)
            if f&8:
                flags.extend([f]*self.data[k])
                k += 1
        def coords(short,same):
            nonlocal k
            value = 0
            for f in flags:
                if f&short:
                    value += self.data[k]*(1 if f&same else -1)
                    k += 1
                elif not f&same:
                    value += self.s(k)
                    k += 2
                yield value
        x,y = list(coords(2,16)),list(coords(4,32))
        points = [complex(a,-b) for a,b in zip(x,y)]
        base = 0
        for end in ends:
            poly = []
            for i in range(base,end+1):
                p = points[i]
                if flags[i]&1:
                    poly.append(p)
                    continue
                # Consecutive off-curve points imply an on-curve midpoint.
                j,l = (i-1 if i>base else end),(i+1 if i<end else base)
                a = points[j] if flags[j]&1 else (points[j]+p)*.5
                b = points[l] if flags[l]&1 else (points[l]+p)*.5
                poly.extend(a+(2*(p-a)+(b-2*p+a)*t)*t for t in (0,.2,.4,.6,.8))
            base = end+1
            yield poly

def typeset(ctx, titles):
    serif = Typeface('LiberationSerif-Regular')
    sans = Typeface('LiberationSans-Bold')
    vertices = array('f')
    for i,name in enumerate(titles):
        for font,size,word,x,y,tracking in [
                (sans,12,f'0{i+1}    /    THREE HORIZONS',62,34,2.6),
                (serif,55,name,0,96,1.)]:
            scale = size/font.units
            for ch in word:
                index = font.glyph(ch)
                if ch!=' ':
                    for loop in font.paths(index):
                        for k in range(2,len(loop)):
                            for p in [loop[0],loop[k-1],loop[k]]:
                                vertices.extend([x+scale*p.real,i*128+y+scale*p.imag])
                x += font.u(font.metrics+4*index)*scale+tracking
    # Signed triangle fans accumulate winding numbers, including letter counters.
    program = ctx.program(vertex_shader="""#version 330
        in vec2 p;
        void main(){ gl_Position=vec4(p/vec2(320,192)-1.,0.,1.); }""",
        fragment_shader="""#version 330
        out float winding;
        void main(){ winding=gl_FrontFacing ? 1. : -1.; }""")
    buf = ctx.buffer(vertices)
    vao = ctx.vertex_array(program,[(buf,'2f','p')])
    atlas = ctx.texture((640*8,384*8),1,dtype='f2')
    fbo = ctx.framebuffer([atlas])
    fbo.use()
    fbo.clear()
    ctx.enable(gl.BLEND)
    ctx.blend_func = gl.ONE,gl.ONE
    vao.render()
    ctx.disable(gl.BLEND)
    atlas.build_mipmaps(0,3)
    return atlas
