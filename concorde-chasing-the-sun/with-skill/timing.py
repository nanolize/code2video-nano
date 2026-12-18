from fractions import Fraction
import numpy as np
W,H,FPS,DUR,SR,SEED=1920,1080,24,105,48000,48123
N_FRAMES,N_SAMPLES=round(DUR*FPS),round(DUR*SR)
BEAT=Fraction(15,26)
def beat_sample(b): return round(b*BEAT*SR)
def frame_sample(f): return (f-1)*SR//FPS
SHOTS=[(1,167,0),(168,333,12),(334,499,24),(500,666,36),(667,887,48),(888,1109,64),(1110,1274,80),(1275,1441,92),(1442,1718,104),(1719,1995,124),(1996,2272,144),(2273,2520,164)]
assert [f for a,b,_ in SHOTS for f in range(a,b+1)]==list(range(1,N_FRAMES+1))
assert beat_sample(104)==frame_sample(1441)==2880000 and beat_sample(182)==N_SAMPLES
assert all(frame_sample(f)==n*1000 for f,n in [(1,0),(168,334),(194,386),(222,442),(334,666),(444,886),(550,1098),(562,1122),(652,1302),(667,1332),(709,1416),(888,1774),(998,1994),(1110,2218),(1275,2548),(1330,2658),(1390,2778),(1429,2856),(1441,2880),(1442,2882),(1663,3324),(1719,3436),(1829,3656),(1830,3658),(1996,3990),(2080,4158),(2106,4210),(2273,4544),(2501,5000),(2520,5038)])
def ease(a,b,f):
    x=(f-a)/(b-a)
    x=np.clip(x,0,1) if isinstance(x,np.ndarray) else min(1,max(x,0))
    return x**3*(10+x*(6*x-15))
def heat(f): return (f>=334)*(1-ease(472,521,f))+ease(629,649,f)*(1-ease(673,709,f))
