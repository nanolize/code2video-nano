"""Independent analytical envelope review. Excludes secondary piping and trim."""
import sys,json
from pathlib import Path
sys.path.insert(0,'src')
from timing import *

def rectangle_intersection(a,b):
    x,y,sx,sy=a
    X,Y,wx,wy=b
    return max(0,min(x+sx/2,X+wx/2)-max(x-sx/2,X-wx/2))*max(0,min(y+sy/2,Y+wy/2)-max(y-sy/2,Y-wy/2))
def cylinder_gap(r,z,r1,r2,z0,z1):
    return hypot(max(0,r-r2,r1-r),max(0,z0-z,z-z1))
results={}
# A 22 x 22 m footing resting on each of the caisson deck boxes.
for x,y in [(-42,0),(38,0),(1,44)]:
    supports=[(75*s,-38,104,122) for s in (-1,1)]+[(0,85,254,124)]
    area=sum(rectangle_intersection((x,y,22,22),d) for d in supports)
    assert area==484 and 16-4/2==14
    results[f'footing_area_{x}_{y}_m2']=area
# The rotating guide contacts run along two polished faces per strand.
results['roller_to_rail_abs_m']=abs((3.8-1.10)-(2.53+.34/2))
results['bore_margin_m']=3.5-hypot(2.7,.41+.135/2)
results['exit_lip_to_tether_m']=15-3.83-.114-hypot(2.7,.41+.135/2)
results['launch_trench_side_clearance_m']=20-15/sqrt(2)-3.944
# Conservative X bounds on the released jaws, allowing for depth of their grips.
results['retracted_trunnion_margin_m']=30-20*cos(1.33)-3.52*sin(1.33)-20
results['west_gate_margin_m']=10.22+21-.185-20
results['carousel_to_body_margin_m']=38.6-6.4/2-20
results['carousel_to_fixed_main_barrel_m']=38.6-6.4/2-(29+12/2)
results['arrival_nose_axial_margin_m']=50-32.02-16.5
assert min(results.values())>=0 and results['roller_to_rail_abs_m']<1.e-6
closest={}
for i in range(35*240,45*240):
    t=i/240
    (x,y,z),_,_=camera_pose(t)
    h=z+altitude(t)-H
    r=hypot(x,y)
    # Wrap full annulus and spokes. Check the narrower solar fields separately.
    boxes=[('rim',515,605,-32,32),('spokes',51,515,-32,38),('hub',0,59,-55,275)]
    for name,r1,r2,low,high in boxes:
        clearance=cylinder_gap(r,h,r1,r2,low,high)
        closest[name]=min(closest.get(name,(1e12,0)),(clearance,t))
    for j in range(6):
        a=station_rotation(t)+radians(30+60*j)
        u=x*cos(a)+y*sin(a)
        v=y*cos(a)-x*sin(a)
        tilt=max(-.91,min(.91,(-.8*sin(a-station_rotation(t)+.18)+.33166*cos(a-station_rotation(t)+.18))*1.2))
        span=v*cos(tilt)+h*sin(tilt)
        norm=h*cos(tilt)-v*sin(tilt)
        gap=min(hypot(max(0,580-u,u-890),max(0,abs(v)-69),max(0,abs(h)-11)),
                hypot(max(0,603-u,u-877),max(0,abs(span)-110),max(0,abs(norm)-3)))
        closest['panels']=min(closest.get('panels',(1e12,0)),(gap,t))
assert min(closest.values())[0]>2
results['minimum_camera_envelope_gap_metres_and_time']=closest
results['scope']='Primary geometric envelopes and bearing-seat dimensions. Does not certify individual fasteners, pipework, or deformation.'
Path('out/qa/clearance.json').write_text(json.dumps(results,indent=2)+'\n')
