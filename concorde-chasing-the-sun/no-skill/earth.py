from metal import *
def val(t,fn,lo=1,hi=2520,stride=5):
 v=node(t,'ShaderNodeValue').outputs[0];anim(v,'default_value',fn,lo,hi,stride);return v
def vec(t,op,a,c=None):
 n=node(t,'ShaderNodeVectorMath');n.operation=op;link(t,n,0,a)
 if c!=None:link(t,n,1,c)
 return n.outputs[1 if op in ('DOT_PRODUCT','LENGTH','DISTANCE') else 0]
def comp(t,v,i):
 q=node(t,'ShaderNodeSeparateXYZ');link(t,q,0,v);return q.outputs[i]
def mp(t,x,a,c,y=0,z=1):
 n=node(t,'ShaderNodeMapRange')
 for i,u in enumerate([x,a,c,y,z]):link(t,n,i,u)
 return n.outputs[0]
def palette(t,x,st):
 q=node(t,'ShaderNodeValToRGB');a=q.color_ramp;a.elements.remove(a.elements[1])
 for i,(u,c) in enumerate(st):
  k=a.elements.new(u) if i else a.elements[0];k.position=u;k.color=rgb(c)
 link(t,q,0,x);return q.outputs[0]
def emiss(t,c,strength=1):
 n=node(t,'ShaderNodeEmission');link(t,n,0,c);link(t,n,1,strength);return n.outputs[0]
def blend(t,v,a,c):
 n=node(t,'ShaderNodeMixShader')
 for i,j in enumerate([v,a,c]):link(t,n,i,j)
 return n.outputs[0]
def add(t,x,y):return mathn(t,'ADD',x,y)
def mul(t,x,y):return mathn(t,'MULTIPLY',x,y)
def sub(t,x,y):return mathn(t,'SUBTRACT',x,y)
def power(t,x,y):return mathn(t,'POWER',x,y)
def solar(f):
 u=step(420,1200,f);v=step(1960,2300,f)
 az=radians(118-181*u+8*v);el=radians(23+46*u-14*v)
 return Vector((cos(el)*sin(az),cos(el)*cos(az),sin(el)))
def sky():
 w=b.worlds.new('Tropopause');s.world=w;w.use_nodes=True
 w.cycles.sampling_method='MANUAL';w.cycles.sample_map_resolution=256
 t=w.node_tree;t.nodes.clear()
 v=node(t,'ShaderNodeTexCoord').outputs['Generated'];z=comp(t,v,2)
 f=val(t,dark);h=val(t,lambda a:step(490,855,a));q=mp(t,z,-.076,1)
 day=palette(t,q,[(0,(2.4,1.9,1.05,1)),(.068,(2.48,1.56,.759,1)),(.16,(.68,.934,1.14,1)),(.44,(.229,.456,.87,1)),(1,'234979')])
 high=palette(t,q,[(0,(1.55,1.57,1.64,1)),(.038,(.41,.857,1.23,1)),(.119,'4489CA'),(.28,'194A96'),(.54,'0D275D'),(1,'091332')])
 total=palette(t,q,[(0,(2.5,.56,.115,1)),(.009,(1.58,.228,.064,1)),(.027,'C44A49'),(.052,'804971'),(.091,'453269'),(.18,'211D43'),(.42,'151432'),(1,'121127')])
 evening=palette(t,q,[(0,(3,1.51,.41,1)),(.031,(1.879,1.065,.41,1)),(.067,(.383,.812,1.05,1)),(.168,'2976A9'),(.42,'164681'),(1,'111735')])
 col=mix(t,f,mix(t,h,day,high),total)
 col=mix(t,val(t,lambda a:step(2070,2320,a)),col,evening)
 lp=node(t,'ShaderNodeLightPath')
 skyfill=mix(t,h,(.364,.49,.71,1),(.26,.45,.85,1))
 up=mp(t,z,-.14,.31)
 bounce=mix(t,up,(.274,.178,.092,1),skyfill)
 low=mix(t,up,(.163,.144,.233,1),(.177,.221,.412,1))
 fill=mix(t,f,bounce,low)
 gl=mix(t,mp(t,z,-.07,-.36),col,mix(t,f,(.36,.32,.25,1),(.124,.107,.192,1)))
 light=mix(t,lp.outputs['Is Glossy Ray'],fill,gl)
 c=mix(t,mathn(t,'MAXIMUM',lp.outputs['Is Camera Ray'],lp.outputs['Is Transmission Ray']),light,col)
 bg=node(t,'ShaderNodeBackground');link(t,bg,0,c);link(t,node(t,'ShaderNodeOutputWorld'),0,bg.outputs[0])
 sun=lamp('Soleil','SUN',5,(0,0,40),'FFECCC',radians(.59))
 anim(sun,'rotation_quaternion',lambda f:(-solar(f)).to_track_quat('-Z','Y'),1,2520,6);sun.rotation_mode='QUATERNION';sun.visible_transmission=False
 anim(sun.data,'energy',lambda f:5.68*(1-.906*step(1072,1165,f)*(1-step(1996,2071,f))),1,2520,3)
 anim(sun.data,'color',lambda f:tuple(x+(y-x)*dark(f) for x,y in zip((1,.734,.45),(.61,.777,1))),1,2520,5)
 # local moving boundary in direct illumination
 m,t,o=material('Lunar terminator')
 x=comp(t,tex(t),1)
 a=node(t,'ShaderNodeBsdfTransparent')
 link(t,a,0,mix(t,mp(t,x,-9,9),(.032,.047,.113,1),(1,1,1,1)));link(t,o,0,a.outputs[0])
 p=mesh('Penumbra',[(-121,-120,0),(121,-120,0),(121,120,0),(-121,120,0)],[(0,1,2,3)],m)
 p.visible_camera=False;p.visible_glossy=False;p.visible_transmission=False;p.visible_diffuse=False
 anim(p,'location',lambda f:(-25,ramp(f,(1020,-260),(1070,-47),(1110,13),(1141,80),(1210,260),(1930,260),(1996,90),(2035,-26),(2100,-260)),70),1000,2110)
 # grazing silver from corona
 rim=lamp('K corona','SUN',.87,(0,0,0),'BDDAFF',.13);look(rim,(.66,-1,-.37))
 fill=lamp('Earthshine','SUN',.83,(0,0,0),'BDD7FF',.30);look(fill,(-.76,.58,.61))
 anim(fill.data,'energy',lambda f:.087+.95*dark(f)+.52*step(2020,2090,f),1,2520)
 anim(rim.data,'energy',lambda f:1.02*dark(f),1010,2160)
def runway():
 runway=obj('Gando / 03L')
 anim(runway,'location',lambda f:(0,-travel(f),-altitude(f)),1,555,1)
 bake(runway,'location' if False else 'scale',[(1,(1,1,1)),(555.25,(1,1,1)),(555.75,(.00001,)*3)])
 m=mat('Paving','989180',0,.682);t=m.node_tree;v=tex(t,runway)
 dust=noise(t,v,3.9);bump(m,dust,.012,.52)
 base=mix(t,noise(t,v,.19),'786B59','CEBFA7')
 for i,k in enumerate([6,5.6]):
  x=comp(t,v,i);u=mathn(t,'FRACT',mul(t,x,1/k))
  base=mix(t,mp(t,u,.984,.999),base,'51483E')
 x=mathn(t,'ABSOLUTE',comp(t,v,0))
 rubber=mul(t,mp(t,mathn(t,'ABSOLUTE',sub(t,x,3.14)),.31,1.95,.76,0),noise(t,vec(t,'MULTIPLY',v,(6,.042,.1)),2))
 scuff=noise(t,vec(t,'MULTIPLY',v,(.42,.053,.21)),4.5,6)
 base=mix(t,mp(t,scuff,.454,.821,0,.36),base,'544037')
 link(t,bs(m),'Base Color',mix(t,rubber,base,'26272A'))
 box('Threshold',(0,780,-.134),(73,2700,.266),m,runway)
 dirt=mat('Lava','876648')
 t=dirt.node_tree;dv=tex(t,runway);bump(dirt,noise(t,dv,2.56),.021,.91)
 link(t,bs(dirt),'Base Color',mix(t,noise(t,dv,.059,7),'392E22','C29351'))
 box('Apron',(0,670,-.6),(6500,7000,1),dirt,runway)
 for d in [-1,1]:
  box('Shoulder',(32*d,730,.008),(.35,2500,.014),white,runway)
  for j in range(42):
   y=j*46-126
   box('Edge',(d*33,y,.077),(.36,.46,.17),ink,runway,.05)
   disk('Beacon',(d*33,y,.188),.116,.103,amber,runway)
  for j in range(10):
   y=150*j-238
   box('Hangar',(d*179,y,6.3),(75,91,12.8),joint,runway,.3)
   box('Roof',(d*179,y,12.8),(78,95,.98),silver,runway,.21)
   for k in (-1,1):box('Hangar door',(d*141,y+21*k,4.99),(.65,38,10),slatepaint,runway)
   rod('Antenna',(d*199,y,11),(d*199,y,36),.24,red,runway)
  for j in range(32):
   y=70*j-180
   box('Piano',(d*11,y,.009),(2.1,21,.012),white,runway)
 for j in range(45):box('Stripe',(0,44*j-124,.011),(.94,25,.015),white,runway)
 box('Tower',(-98,86,14),(11,11,28),silver,runway,.55)
 box('Control',(-98,86,28),(16,16,5),ink,runway,.7)
 box('Cap',(-98,86,31),(18,18,1),white,runway)
 mount=mat('Hamada','74513D',light=.34)
 t=mount.node_tree;rock=noise(t,tex(t,runway),.014,7)
 link(t,bs(mount),'Base Color',mix(t,rock,'563D35','BF8B69'));bump(mount,rock,43.4,.9)
 for d in (-1,1):
  rows=[]
  for j in range(35):
   row=[]
   for y in range(-1600,3200,6):
    h=51+28*sin(y/312)+17*sin(y/57)+6*sin(y/12)+4*cos(y/6.33)
    row.append((d*(620+18*j),y, h*sin(pi*j/34)*(1+.16*sin(j*.3+y/52))+.9*sin(j+y/4)-2))
   rows.append(row)
  grid('Basalt',rows,mount,runway)
  for j in range(7):
   Y=150*j-238
   for k in range(13):
    box('Facade',(d*141.8,Y-40+k*6.6,10.99),(.73,5.3,1.17),ink,runway,.08)
   for k in range(8):
    box('Pier',(d*140.42,Y-42+k*12,5),(.62,.21,10),silver,runway)
    box('Bollard',(d*128,Y-43+k*12,1),(.5,.5,2),red,runway,.05)
   box('Apron truck',(d*113,Y,1.14),(2.9,8,1.75),joint,runway,.27)
   box('Cab',(d*113,Y+2,2.18),(2.82,2.4,1.19),ink,runway,.23)
   for k in (-1,1):disk('Road wheel',(d*113,Y+k*2.4,.53),.53,3,black,runway,'X',16)
 # Turbulent grazing air in front of the distant hangars.
 m,t,out=material('Runway thermal')
 air=node(t,'ShaderNodeBsdfRefraction');link(t,air,'IOR',1.009);link(t,air,'Roughness',.009)
 v=tex(t,runway);drift=obj('Warm layers',None,(0,0,0),runway)
 anim(drift,'location',lambda f:(0,.07*f,.037*f),1,499,4)
 noise0=noise(t,vec(t,'MULTIPLY',tex(t,drift),(.64,.34,1.84)),1.35,4)
 bumpy=node(t,'ShaderNodeBump');link(t,bumpy,'Distance',.122);link(t,bumpy,'Strength',.62);link(t,bumpy,'Height',noise0);link(t,air,'Normal',bumpy.outputs[0])
 falloff=mp(t,comp(t,v,2),.08,4.5,.86,0)
 link(t,out,0,blend(t,falloff,node(t,'ShaderNodeBsdfTransparent').outputs[0],air.outputs[0]))
 o=mesh('Mirage',[(-39,-495,0),(-39,2430,0),(-39,2430,5),(-39,-495,5)],[(0,1,2,3)],m,runway)
 o.visible_shadow=False;o.visible_glossy=False;o.visible_diffuse=False
 # The opening long-lens dolly passes through the starboard apron.
 # Offset that apron on the establishing setup, with a shutter-guarded reset.
 for item in list(s.objects):
  if item.parent==runway and 85<item.location.x<235:
   home=item.location.copy()
   clear=home+Vector((132,0,0))
   bake(item,'location',[(1,clear),(167.25,clear),(167.75,home),(168,home)])
slatepaint=mat('Doors','494645')
def planet():
 # optical scale 1:100
 drift=obj('Sahara motion')
 anim(drift,'location',lambda f:(0,-(f-1110)*.25-2*sin(.018*f),0),1,2520,4)
 shadow=obj('Shadow centre')
 anim(shadow,'location',lambda f:(60,ramp(f,(904,-2910),(998,-1388),(1110,-1245),(1260,-85),(1800,100),(1900,549),(1996,1220),(2250,2159),(2520,3450)),-170),890,2520,3)
 for clouds in [0,1]:
  m,t,out=material('Cirrus' if clouds else 'Sahara')
  v=tex(t,drift);lv=node(t,'ShaderNodeLightPath').outputs['Ray Length']
  tc=tex(t,shadow)
  dist=vec(t,'LENGTH',vec(t,'MULTIPLY',tc,(1,.97,0)))
  edge0=mp(t,dist,1180,1340)
  relief=noise(t,v,.034,7);warp=noise(t,vec(t,'MULTIPLY',v,(.6,1.88,.55)),.16,6)
  if clouds:
   n=add(t,noise(t,v,.017,6),mul(t,warp,.433))
   opacity=mp(t,n,.837,.914,0,.93)
   gold=mix(t,mp(t,n,.832,.937),'8D8390',(1.9,1.689,1.47,1))
   cool=mix(t,relief,'21203D','414466')
  else:
   v2=vec(t,'MULTIPLY',v,(1,2.29,.25))
   dune=noise(t,v2,.71,5)
   rock=noise(t,v,.008,7)
   sand=palette(t,add(t,mul(t,.73,rock),mul(t,.27,relief)),[(.23,'614137'),(.42,'B97441'),(.54,'EDB46E'),(.615,'FFE4AF'),(.71,'967453')])
   ridge=mathn(t,'SINE',add(t,add(t,mul(t,comp(t,v,0),1.62),mul(t,warp,14)),mul(t,relief,58)))
   texture=add(t,mul(t,warp,.52),add(t,mul(t,dune,.4),mul(t,ridge,.099)))
   gold=mix(t,mp(t,texture,.185,.758,.52,0),sand,'552E28')
   gold=vec(t,'SCALE' if False else 'MULTIPLY',gold,(1.43,1.18,.96))
   gold=mix(t,val(t,lambda f:step(707,831,f)),mix(t,relief,'123451','287490'),gold)
   cool=mix(t,mp(t,texture,.2,.7),'0D1026','34304B')
  night=val(t,dark)
  col=mix(t,edge0,cool,mix(t,mul(t,.81,night),gold,'542F47'))
  h=mp(t,lv,240,6050)
  night=val(t,dark)
  haze=mix(t,night,(.56,.83,1.16,1),'593659')
  col=mix(t,sub(t,1,mathn(t,'EXPONENT',mul(t,-2.8,h))),col,haze)
  col=mix(t,mp(t,lv,2800,4450),col,mix(t,night,(1.43,1.55,1.67,1),(1.55,.427,.104,1)))
  evening=val(t,lambda f:step(2080,2350,f))
  if clouds:
   opacity=mathn(t,'MAXIMUM',opacity,mul(t,evening,mp(t,n,.727,.855,0,.99)))
   col=mix(t,evening,col,mix(t,mp(t,n,.731,.865),(.37,.404,.585,1),(2.517,2.284,2.148,1)))
  col=mix(t,evening,vec(t,'MULTIPLY',col,(1,1,1)),vec(t,'MULTIPLY',col,(1.75,1.04,.51)))
  e=emiss(t,col)
  if clouds:e=blend(t,opacity,node(t,'ShaderNodeBsdfTransparent').outputs[0],e)
  link(t,out,0,e)
  rows=[]
  for j in range(180):
   R=63710;rad=5650*(j/179)**2
   z=sqrt(R*R-rad**2)-R-(125 if clouds else 175)
   rows.append([(rad*cos(i*pi/180),rad*sin(i*pi/180),z) for i in range(360)])
  o=grid('Limb',rows,m,None,True)
  o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
  bake(o,'location',[(1,(0,0,-5400)),(555.25,(0,0,-5400)),(555.75,(0,0,0))])
def mist():
 def volume(cone=False):
  m,t,out=material('Prandtl–Glauert' if cone else 'Cumulus')
  v=vec(t,'SUBTRACT',node(t,'ShaderNodeTexCoord').outputs['Generated'],(.5,.5,.5))
  r0=vec(t,'LENGTH',v)
  n=noise(t,v,5.8,4.5);curl=noise(t,v,21,2.5)
  if not cone:
   body=sub(t,sub(t,n,.267),mul(t,r0,1.05))
   density=mul(t,mp(t,r0,.48,.397),mp(t,add(t,body,mul(t,.54,sub(t,curl,.5))),0,.074))
   rho=mul(t,density,.098)
  else:
   q=vec(t,'LENGTH',vec(t,'MULTIPLY',v,(1,0,1)))
   edge=add(t,sub(t,q,mul(t,sub(t,.356,comp(t,v,1)),.523)),mul(t,sub(t,n,.5),.316))
   density=mul(t,mp(t,r0,.48,.284),mul(t,mp(t,mathn(t,'ABSOLUTE',edge),.057,.009),mp(t,curl,.31,.64)))
   rho=mul(t,density,val(t,lambda f:.379*(f>=667)*(1-step(675,700,f)),660,705,1))
  vol=node(t,'ShaderNodeVolumePrincipled');link(t,vol,'Density',rho);link(t,vol,'Anisotropy',.32);link(t,vol,'Color',(.92,.966,1,1))
  link(t,vol,'Emission Strength',mul(t,rho,add(t,.059,mul(t,n,.62))));link(t,vol,'Emission Color',(1,.893,.778,1));link(t,out,1,vol.outputs[0])
  return m
 def cloud(m):
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.5)
  o=bpy.context.object;o.data.materials.append(m);o.name=m.name;return o
 o=cloud(volume(True))
 anim(o,'location',lambda f:(0,1.8-.531*(f-667),0),660,704,1)
 anim(o,'scale',lambda f:tuple((1 if 667<=f<700 else .00001)*z*(1+.02*(f-667)) for z in (45,27,40)),666,703,1)
 m=volume()
 rng=random.Random(SEED)
 for j in range(13):
  o=cloud(m)
  p=(rng.uniform(-115,115),rng.uniform(40,120),rng.uniform(-29,32));v=(rng.uniform(64,132),89,rng.uniform(59,126))
  if j==0:p=(26,-6,3);v=(93,84,86)
  if j==1:p=(16,21,3);v=(94,76,86)
  def pos(f):
   x,y,z=p
   if j<2:return (x,y-(f-555)*7.63,z)
   return (x,y-(f-530)*3.5,z-(f-549)*.78)
  anim(o,'location',pos,492,627,2)
  anim(o,'scale',lambda f:tuple(max(.00001,step(496,500,f)*(1-step(560,565,f)))*a for a in v),490,620,3)
