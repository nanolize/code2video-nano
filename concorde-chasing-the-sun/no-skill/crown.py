from earth import *
import numpy as np
# Angular radiance atlas evaluated on a tangent plane at optical infinity.
def atlas():
 N=2048;im=b.images.new('Cycle 20 / negative',N,N,alpha=True,float_buffer=True)
 im.colorspace_settings.name='Non-Color'
 aa=np.ones((N,N,4),np.float32);rng=np.random.default_rng(SEED+136)
 seeds=rng.random((34,6))
 for j in range(0,N,64):
  y,x=np.mgrid[j:j+64,0:N].astype('f');x=(x+.5-N/2)*10/N;y=(y+.5-N/2)*10/N
  r0=np.hypot(x,y);r=np.maximum(r0,1);z=r-1;a=np.arctan2(y,x)
  def s(a):return np.sin(a)
  def c(a):return np.cos(a)
  def diff(x):return np.arctan2(s(x),c(x))
  def g(x):return np.exp(-x*x)
  th=a+.08*s(a*2+.3)*z/(1+z)+.012*s(a*6-.6)*z
  fine=.55+.19*s(142*th+.4*s(20*a)+z)+.11*s(387*th+1)+.096*s(723*th+3)+.122*s(79*th+2)
  light=(1.02+fine*.45+.24*c(8*a)+.11*s(13*a))*np.exp(-z*7)+.13*np.exp(-z*1.33)
  light+=2.36*np.exp(-z*38)+.36*fine**2/(1+z*2)**1.9
  for direction,w,l,tw,k in [(0,.23,2.83,.19,1),(-.51,.25,1.55,.32,.88),(.53,.18,1.37,-.23,.61),(2.6,.24,2.15,.25,.93),(3.16,.297,2.36,-.31,.97),(3.84,.226,1.39,-.24,.85),(1.31,.09,.62,-.14,.481),(4.75,.139,.95,.16,.5)]:
   da=diff(a-direction-tw*z/(z+1))
   stream=da*(1+.72*z)/w
   light+=k*(.45+fine)*(.47+.35*c(stream*7)+.18*s(stream*24))*g(stream)*g(z/l)/(1+z*1.54)
  for A,B,C,D,E,F in seeds:
   da=diff(th-A*tau+.093*z*(B-.5))
   light+=g(da/(.006+.023*C))*(.047+.27*D)*np.exp(-z/(.15+1.19*E))
  prominence=.97*np.exp(-z*109)
  for angle,h,w in [(.47,.109,.064),(.514,.046,.029),(2.4,.133,.058),(2.45,.064,.044),(3.55,.047,.027),(5.32,.073,.082),(5.39,.04,.053),(1.51,.038,.057)]:
   d=diff(a-angle)
   prominence+=g((np.hypot(d/w,z/h)-1)/.142)*3.8+g(d/w)*g(z/h)*.72
  aa[j:j+64,:,0]=light*np.clip(4.94-r,0,1)
  aa[j:j+64,:,1]=prominence
  aa[j:j+64,:,2]=.005*s(a*78+3)+.003*s(a*177)+.002*s(a*311+2)+.001*s(a*509)
 im.pixels.foreach_set(aa.ravel());im.pack();return im
def eclipse():
 m,t,out=material('Saros 136')
 tex=node(t,'ShaderNodeTexImage');tex.image=atlas();link(t,tex,0,node(t,'ShaderNodeTexCoord').outputs['Generated'])
 light,prom,rel=[comp(t,tex.outputs[0],i) for i in range(3)]
 v=node(t,'ShaderNodeTexCoord').outputs['Object']
 x=comp(t,v,0);y=comp(t,v,1)
 R=vec(t,'LENGTH',v)
 sep=val(t,lambda f:ramp(f,(1274,.118),(1330,.064),(1390,.036),(1441,.022),(1446,.013),(1500,0),(1950,-.012),(1996,-.023),(2040,-.063),(2080,-.221)),1190,2130,1)
 d=vec(t,'LENGTH',vec(t,'ADD',v,vec(t,'MULTIPLY',vec(t,'SCALE' if False else 'NORMALIZE',(.8,.6,0)),sep)))
 limb=sub(t,d,add(t,rel,1.032))
 outside=mp(t,limb,-.001,.002)
 bead=mul(t,mp(t,R,1.002,.998),outside)
 phase=val(t,lambda f:step(1200,1390,f)*(1-step(2045,2120,f)))
 flash=val(t,lambda f:.19*step(1360,1417,f)*(1-step(1441,1446,f))+.92*step(1429,1441,f)*(1-step(1441,1447,f))+.97*step(1994,1996,f)*(1-step(1996,2042,f)),1350,2060,1)
 point=val(t,lambda f:1 if f<1800 else -1,1700,1899)
 dist=vec(t,'DISTANCE',v,vec(t,'MULTIPLY',(.806,.605,0),point))
 ray=mul(t,flash,add(t,mul(t,470,mathn(t,'EXPONENT',mul(t,-897,mul(t,dist,dist)))),mul(t,29,mathn(t,'EXPONENT',mul(t,-8.8,dist)))))
 a=mul(t,light,phase)
 silver=vec(t,'MULTIPLY',(.784,.881,1.06),a)
 ruby=vec(t,'MULTIPLY',(6.35,.036,.135),prom)
 streamer=vec(t,'ADD',silver,ruby)
 hot=vec(t,'MULTIPLY',(1,.809,.594),add(t,ray,mul(t,bead,335)))
 warm=vec(t,'ADD',hot,vec(t,'MULTIPLY',streamer,outside))
 shader=emiss(t,vec(t,'ADD',warm,(.00094,.00087,.0029)))
 tr=node(t,'ShaderNodeBsdfTransparent').outputs[0]
 plus=node(t,'ShaderNodeAddShader');link(t,plus,0,tr);link(t,plus,1,emiss(t,warm))
 opacity=val(t,lambda f:step(1167,1270,f)*(1-step(2074,2112,f)))
 link(t,out,0,blend(t,opacity,tr,blend(t,outside,shader,plus.outputs[0])))
 ob=mesh('Corona',[(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)],[(0,1,2,3)],m)
 ob.scale=(283,)*3;ob.visible_shadow=False;ob.visible_diffuse=False
 anim(ob,'location',lambda f:solar(f)*4900,1100,2160)
 anim(ob,'rotation_quaternion',lambda f:(-solar(f)).to_track_quat('Z','Y'),1100,2160);ob.rotation_mode='QUATERNION'
 # sparse celestial points
 rng=random.Random(SEED)
 for i in range(107):
  a=rng.uniform(-.73,.73);z=rng.uniform(.09,1.5)
  pos=Vector((-cos(z)*cos(a),cos(z)*sin(a),sin(z)))
  if (pos-solar(1500)).length<.078:continue
  o=disk(['Venus','Mercury','Saturn'][i] if i<3 else 'Star',pos*6200,rng.uniform(2.4,5.3) if i>2 else 6,2,nav[0 if i%19==0 else 1],N=8)
  o.rotation_euler=pos.to_track_quat('Z','Y').to_euler()
  anim(o,'scale',lambda f:(.001+dark(f)*(.84 if i<3 else .51),)*3,1080,2110,14)
