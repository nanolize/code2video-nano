"""The shot clock, including the optical centre and the acoustic cue sheet."""
from math import *
FPS=24
FRAME_START=1
FRAME_END=1080
DURATION=45.
SEED=48123
R=6371000.
H=35786000.
BASE=57.
def seconds(f):return (f-1)/FPS
def smooth(a,b,t):
    x=max(0.,min(1.,(t-a)/(b-a)))
    return x*x*(3-2*x)
def curve(t,points):
    # Monotonic cubic Hermite interpolation with harmonic tangents
    if t<=points[0][0]:return points[0][1]
    if t>=points[-1][0]:return points[-1][1]
    i=0
    while t>points[i+1][0]:i+=1
    def slope(j):return (points[j+1][1]-points[j][1])/(points[j+1][0]-points[j][0])
    def tangent(j):
        if j==0 or j==len(points)-1:return 0.
        a,b=slope(j-1),slope(j)
        return 2*a*b/(a+b) if a*b>0 else 0.
    x,y=points[i];dx=points[i+1][0]-x;u=(t-x)/dx
    return y+(points[i+1][1]-y)*u*u*(3-2*u)+dx*u*(1-u)*((1-u)*tangent(i)-u*tangent(i+1))
# Ease into log scale and mirror around the transfer midpoint via log odds
def odds(h):return log(h/(H-50-h))
track=[(t,odds(h)) for t,h in [(12,57),(12.8,72),(13.6,132),(15,430),(17,1590),(20,4760),(22.5,8600),(25,15200),(27.5,33200),(29.8,99500),(31,337000),(32,1560000),(33,6650000),(33.9,20000000),(34.6,H-2300000),(35.5,H-39000),(36.6,H-1490),(37.5,H-460),(38.4,H-155),(39.3,H-67),(40,H-50.1),(40.3,H-50.00001)]]
def altitude(t):return (H-50)/(1+exp(-curve(t,track)))
def climb_velocity(t):return (altitude(t+.0001)-altitude(t-.0001))*5000
def solar_direction(t):return (-.8,-.331662479,.5)
def atmosphere(t):
    h=altitude(t)-BASE
    return exp(-h/8000),exp(-h/1300)
def engine_throttle(t,i=0):
    a=10.45+.092*i
    return smooth(a,a+.42,t)*(1-.22*smooth(29,31.5,t)-.78*smooth(31.5+.04*i,32.1+.04*i,t))
def clamp_release(t):return smooth(7.35,9.55,t)
def gantry_extension(t):return 1-smooth(5.75,8.85,t)
def station_rotation(t):return .046*(t-40)
JETS=(32.46,33.28,34.32,37.76,38.66,39.47)
def rcs_events(t,i=0):
    return sum(smooth(a,a+.055,t)*(1-smooth(a+.12,a+.41,t)) for j,a in enumerate(JETS) if j%2==i%2)
CUES=dict(warn=5.15,bridge=5.75,release=7.35,clear=9.55,ignition=10.45,launch=12.,cloud=21.1,breakout=24.4,cut=32.1,dock=39.9,fade=44.4)
def audio_cues(t):return {k:t-v for k,v in CUES.items()}
# Eye radius, azimuth, relative height, aim height, focal length, lateral framing offset
POSE=[(-2,194,-122,-39,-4,22,1),(0,171,-114,-35,-2,24,1),(2,143,-103,-23,1,26,-4),(5,115,-78,9,2,32,-6),(7,98,-64,8,2,39,0),(9,85,-53,1,0,46,5),(10.45,89,-56,-14,-19,36,4),(11.8,104,-66,-28,-21,33,0),(12.9,112,-79,-32,-10,30,-4),(15,113,-97,48,-12,28,-9),(17.65,68,-125,178,-118,32,-13),(20,96,-142,61,-4,34,-7),(22,98,-163,14,0,32,3),(24.5,104,-202,5,0,30,12),(26,113,-224,12,0,28,14),(29,126,-249,28,1,24,14),(30.5,130,-262,42,-4,24,10),(32,132,-279,112,-22,27,1),(33.95,58,-302,201,-53,33,-11),(35.1,81,-320,81,-7,37,-9),(36.5,99,-338,-62,19,33,2),(37.55,126,-350,-79,25,30,10),(38.5,158,-358,-67,65,27,6),(39.6,255,-364,-42,48,25,-6),(40.4,667,-371,10,48,25,-12),(41.6,1000,-384,1100,-200,26,-55),(43.4,1650,-413,5900,-7830,31,-165),(46,1820,-422,6560,-9150,32,-210)]
def camera_pose(t):
    r,a,z,k,l,off=[curve(t,[(p[0],p[i]) for p in POSE]) for i in range(1,7)]
    a=radians(a)
    return (r*cos(a),r*sin(a),z),(-off*sin(a),off*cos(a),k),l
