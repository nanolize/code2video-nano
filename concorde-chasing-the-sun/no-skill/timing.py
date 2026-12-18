"""Common film time, mission time, physical actions and cue validation."""
from fractions import Fraction
from math import *
FPS,FIRST,LAST=24,1,2520
DURATION=Fraction(105)
BPM=104.
BEAT=Fraction(60,104)
BAR=4*BEAT
BEAT_S,BAR_S=float(BEAT),float(BAR)
SAMPLE_RATE,TOTAL_SAMPLES=48000,5040000
SEED=48123
def picture_time(frame): return (frame-1.)/FPS
def beat_time(beat): return Fraction(beat)*BEAT
def beat_sample(beat): return round(beat_time(beat)*SAMPLE_RATE)
def frame_sample(frame): return round(Fraction(frame-1,FPS)*SAMPLE_RATE)
starts=[1,168,334,500,667,888,1110,1275,1442,1719,1996,2273]
shots=list(zip(starts,[i-1 for i in starts[1:]]+[LAST]))
cuts=[1,168,266,334,500,556,667,888,998,1275,1442,1719,1812,1996,2273]
def shot(f):return sum(f>=a for a in starts)
def take(f):return max(a for a in cuts if a<=f)
def shutter(f):
 a=take(f);b=min(i for i in cuts+[2521] if i>f)-1
 return [(f+d,max(a,min(b,f+d))) for d in (-.25,0,.25)]
cues=dict(zip([1,168,194,222,334,444,550,562,652,667,709,888,998,1110,1275,1330,1390,1429,1441,1442,1663,1719,1829,1830,1996,2080,2106,2273,2501,2520],
'opening deck detent reheat ignition lift fog clear breath crack dry cruise rendezvous breakdown contact beads last rise crown orbit fill laboratory quartz race diamond gold release retreat closing black'.split()))
assert list(map(frame_sample,cues))==[0,334000,386000,442000,666000,886000,1098000,1122000,1302000,1332000,1416000,1774000,1994000,2218000,2548000,2658000,2778000,2856000,2880000,2882000,3324000,3436000,3656000,3660000-2000,3990000,4158000,4210000,4544000,5000000,5038000]
assert beat_sample(104)==2880000 and beat_sample(182)==TOTAL_SAMPLES
assert all(sum(a<=f<=b for a,b in shots)==1 for f in range(1,2521))
assert sorted(i for s in range(32) for i in range(s+1,2521,32))==list(range(1,2521))
def sat(x):return max(0.,min(1.,x))
def step(a,b,f):
 x=sat((f-a)/(b-a));return x*x*(3-2*x)
def ease(a,b,f):
 x=sat((f-a)/(b-a));return x**3*(10+x*(6*x-15))
def ramp(f,*pts):
 for (a,x),(b,y) in zip(pts,pts[1:]):
  if f<=b:return x+(y-x)*sat((f-a)/(b-a))
 return pts[-1][1]
def reheat(f):
 return (1-step(489,524,f))*(f>=334)+step(628,642,f)*(1-step(673,709,f))
def mach(f):
 return ramp(f,(334,0),(444,.26),(500,.43),(628,.95),(667,1),(709,1.7),(888,1.925))+ .125*ease(888,971,f)-.42*step(2310,2520,f)
def utc(f):
 return ramp(f,(1,602),(334,608),(667,619),(888,638),(1110,646),(1441,653),(1719,687),(1996,727),(2080,739),(2520,760))
def travel(f):
 t=max(0,(f-334)/24)
 return 9*t*t+12*t
def pitch(f):return radians(10*ease(416,461,f)-7.6*step(508,666,f)-1.5*step(670,890,f)-2*step(2273,2519,f))
def bank(f):return radians(-6*step(478,536,f)+12*step(585,715,f)-14*step(740,900,f)+23*step(972,1070,f)-18*ease(1070,1250,f)+8*step(1400,1700,f)-16*step(1812,1970,f)+19*step(2020,2200,f)-26*step(2260,2480,f))
def dark(f):return step(1050,1235,f)*(1-step(2000,2110,f))
def altitude(f):
 return 4.12+9*sin(pitch(f))+.21*step(439,459,f)+.007*max(f-448,0)**2
def droop(f):return radians(12.5-7.5*step(272,335,f)-5*ease(567,627,f))
def fold(f):return ease(473,538,f)
def visor(f):return ease(593,650,f)
def evaluate(f):
 return dict(take=take(f),shot=shot(f),sec=picture_time(f),utc_minutes=utc(f),mach=mach(f),pitch=pitch(f),bank=bank(f),jet=reheat(f),gear=fold(f),nose=droop(f),visor=visor(f),dusk=dark(f))
bench=list(map(int,'1 80 167 168 194 222 250 333 334 415 444 499 500 550 556 562 580 651 666 667 675 709 775 887 888 990 997 998 1060 1109 1110 1150 1190 1274 1275 1330 1360 1390 1429 1440 1441 1442 1500 1580 1663 1718 1719 1776 1829 1830 1850 1940 1995 1996 2030 2080 2106 2130 2272 2273 2390 2500 2501 2520'.split()))
