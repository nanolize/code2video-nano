from metal import *
# station, half breadth, crown, keel
L=[(0,.011,-.415,-.44),(2,.243,-.138,-.69),(5,.578,.192,-.983),(8,.948,.54,-1.24),(10,1.14,.81,-1.38),(12,1.31,1.315,-1.476),(15,1.422,1.479,-1.51),(18,1.44,1.49,-1.51),(39,1.44,1.49,-1.51),(43,1.415,1.458,-1.454),(47,1.27,1.337,-1.15),(50,1.01,1.18,-.7),(54,.464,.883,-.092),(56.24,.113,.61,.396)]
def skin(u,a,e=0):
 w,h,l=[interp(u,L,i) for i in (1,2,3)]
 return ((w+e)*sin(a),30-u,(h+l)/2+((h-l)/2+e)*cos(a))
def sid(u,z,d,e=.01):
 w,h,l=[interp(u,L,i) for i in (1,2,3)]
 return (d*(w*sqrt(max(0,1-((2*z-h-l)/(h-l))**2))+e),30-u,z)
def skinbody():
 nose=obj('Droop hinge',None,(0,20,-.39),root)
 anim(nose,'rotation_euler',lambda f:(-droop(f),0,0),230,665)
 def offset(p):return Vector(p)-nose.location
 A=.253
 for j in [0,1]:
  st=[i/5 for i in range(52)] if j==0 else [9.98]+[10+i*.2 for i in range(232)]+[56.24]
  def point(u,a,e=0):return offset(skin(u,a,e)) if not j else skin(u,a,e)
  par=root if j else nose
  for lo,hi,mt in [(A,2.08,white),(2.08,tau-2.08,silver),(tau-2.08,tau-A,white)]:
   grid('Loft',[[point(u,lo+(hi-lo)*i/38) for i in range(39)] for u in st],mt,par,flip=True)
  breaks=[(st[0],st[-1])] if not j else list(zip([9.98]+[30-y+.36 for y in ports],[30-y-.36 for y in ports]+[56.24]))
  for a,c in breaks:
   grid('Dorsal',[[point(u,A*(i/10-1)) for i in range(21)] for u in [a]+[v for v in st if a<v<c]+[c]],white,par,flip=True)
  for k in ([2.4,6.6,9.9] if not j else [10.22,11.8,13.3,14.6,16.7,19,21,23.9,26.8,29.7,32.6,35.5,38.4,41.3,44.2,47.1,49.6,51,53.9,55]):
   path('Frame seam',[point(k,tau*i/96,.001) for i in range(97)],.0075,joint,par)
  for d in [-1,1]:
   for z1,z2,mt in [(.014,.293,blue),(-.089,-.011,red)]:
    rows=[]
    for u in st:
     if u<3.2 or u>53:continue
     size=.98*step(3,10,u)*(1-step(47,53,u))
     row=[sid(u,.076-.14*(1-step(4,11,u))+.42*step(46,54,u)+z*size,d,.006) for z in [z1,(z1+z2)*.5,z2]]
     rows.append(row if j else [offset(q) for q in row])
    grid('Tricolore',rows,mt,par)
  if not j:
   grid('Anti glare',[[offset(skin(u,(i/12-1)*.975*step(3,8,u),.009)) for i in range(25)] for u in st[16:]],ink,nose)
   rod('Pitot',offset((0,30,-.42)),offset((0,30.82,-.47)),.017,edge,nose)
 quartz,tq,oq=material('AR coated fused silica')
 ar=node(tq,'ShaderNodeMixShader')
 # A plane-parallel thin window. Preserve the optical axis in transmission.
 pane=node(tq,'ShaderNodeBsdfPrincipled')
 link(tq,pane,'Roughness',.038);link(tq,pane,'Metallic',1);link(tq,pane,'Base Color',(.81,.93,1,1))
 fr=node(tq,'ShaderNodeFresnel');link(tq,fr,'IOR',1.46)
 link(tq,ar,0,fr.outputs[0]);link(tq,ar,1,node(tq,'ShaderNodeBsdfTransparent').outputs[0]);link(tq,ar,2,pane.outputs[0]);link(tq,oq,0,ar.outputs[0])
 for i,y in enumerate(ports):
  center=obj('Quartz %d'%(i+1),None,(0,y,1.49),root)
  def ringpt(t,R,dep=0):
   x=cos(t)*R;return (x,R*sin(t),1.5*sqrt(1-(x/1.44)**2)-1.5+dep)
  def loop(r,z=0,sq=False):
   return [ringpt(a,r/max(abs(cos(a)),abs(sin(a))) if sq else r,z) for a in [i*pi/48 for i in range(96)]]
  grid('Crown patch',[loop(.361,0,True),loop(.319),loop(.307,-.062)],white,center,True)
  grid('Machined flange',[loop(r,z) for r,z in [(.328,0),(.323,.014),(.315,.021),(.261,.021),(.254,.017),(.25,-.08),(.27,-.142),(.303,-.15),(.305,-.058)]],edge,center,True)
  grid('Seal',[loop(.262,.017),loop(.247,.021),loop(.237,.008),loop(.239,-.065)],ink,center,True)
  grid('Silica',[loop(.241,-.011),loop(.193,-.007),loop(.12,-.003),loop(.001,-.002)],quartz,center,True)
  for h in range(16):disk('Ti',ringpt(tau*h/16,.29,.022),.013,.009,darksteel,center,N=6)
 for d in [-1,1]:
  def text(t,u,z,h,col=blue,sx=1):
   return label(t,sid(u,z,d,.024),h,col,root,(pi/2-asin(z/1.5),0,d*pi/2),sx)
  # panel markings on side
  text('CONCORDE',19.7,.754,.785,blue,1.28)
  text('AEROSPATIALE     •     B A C',19.7,.445,.129)
  text('Eclipse  73',25.23,.629,.367,ink)
  disk('Eclipse badge',sid(23.48,.66,d,.035),.318,.025,blue,root,'X')
  disk('Sun',sid(23.48,.66,d,.06),.245,.03,amber,root,'X')
  disk('Moon',sid(23.48,.675,d,.09),.22,.023,ink,root,'X')
  for i in range(48):
   u=17.35+i*.54
   if abs(u-39.7)<.78:continue
   o=disk('Pressure glass',sid(u,.212,d,.017),.106,.022,ink,root,'X',16);o.scale.x=1.21
  for u in (15.73,39.7):
   path('Plug door',[sid(u+dx,z,d,.013) for dx,z in [(-.52,-.68),(-.52,0),(-.52,.5),(-.52,.78),(-.44,.92),(0,.93),(.44,.92),(.52,.78),(.52,.5),(.52,0),(.52,-.68),(-.52,-.68)]],.019,joint,root)
   box('Handle',sid(u,.03,d,.02),(.04,.28,.068),edge,root,.012)
  windshield=mat('Triplex','263545',.52,.108,.082,.36)
  for a,c in [(9.65,11.42),(11.5,12.58),(12.67,13.48)]:
   rows=[]
   for j in range(13):
    u=a+(c-a)*j/12
    rows.append([sid(u,.37+(.263+.53*step(9.5,11.95,u))*i/8,d,.024) for i in range(9)])
   grid('Triplex',rows,windshield,root)
   path('Mullion',rows[0]+[v[-1] for v in rows]+rows[-1][::-1]+[v[0] for v in rows[::-1]],.028,ink,root)
   rod('Cabin',rows[7][1],rows[11][1],.013,amber,root)
 shield=obj('Sliding visor',None,(0,20,0),root)
 anim(shield,'location',lambda f:(0,19.3+.7*visor(f),-.57*(1-visor(f))),584,651)
 for a,c,m in [(-1.06,-.84,ink),(-.84,-.23,darksteel),(-.23,.23,ink),(.23,.84,darksteel),(.84,1.06,ink)]:
  grid('Visor slots',[[Vector(skin(u,a+(c-a)*i/10,.05))-Vector((0,20,0)) for i in range(11)] for u in [8+i*.093 for i in range(42)]],m,shield)
 disk('Tail position',(0,-26.238,.5),.119,.07,nav[1],root,'Y')
W=[(0,13.48,47.1),(1.44,19.58,47.1),(2.6,24.78,47.1),(4.4,30.98,47.1),(6.4,35.23,47.1),(8.8,39.08,47.1),(10.8,41.98,47),(12.2,43.68,46.5),(12.8,44.53,45.6)]
def chord(x):return interp(x,W,2)-interp(x,W,1)
adj=(358.25-2*sum(chord((i+.5)*.001)*.001 for i in range(12800)))/12.8
def wing(d,x,t,sg=1):
 c=chord(x)+adj*sin(x*pi/12.8)**2
 z=-.49-.7*(x/12.8)**4+.09*sin(t*pi)-.115*step(6,12.8,x)*(1-t)
 h=(.39*(1-x/14)**.59)*sqrt(max(t,.000001))*(1-t)*2.55+.021*t
 return (d*x,30-interp(x,W,2)+c*(1-t),z+sg*h)
def wings():
 for d in [-1,1]:
  def end(x):return 1-min(.28,1.53/chord(x))*step(1.35,1.61,x)*(1-step(11.94,12.2,x))
  for side in (1,-1):
   grid('Ogive',[[wing(d,x,end(x)*(.5-.5*cos(pi*i/76)),side) for i in range(77)] for x in [j/20 for j in range(23,257)]],white if side>0 else silver,root,flip=d*side<0)
   for a in [.065,.27,.48,.67]:
    path('Flush joint',[wing(d,x,a,side*1.002) for x in [j/10 for j in range(10,125)]],.007,joint,root)
  for a,c in [(1.49,4.56),(4.59,7.96),(7.99,12.08)]:
   p=Vector(wing(d,a,end(a),0));hinge=obj('Elevon',None,p,root)
   anim(hinge,'rotation_euler',lambda f:(-.103*step(410,444,f)*(1-step(471,541,f))+.18*d*bank(f+20),0,0),1,2520,8)
   for sign in [-1,1]:
    grid('Honeycomb',[[Vector(wing(d,x,end(x)+(.006+t*.994/14)*(1-end(x)),sign))-p for t in range(15)] for x in [a+(c-a)*i/23 for i in range(24)]],white if sign>0 else silver,hinge)
   box('Servo',(d*a,p.y+.4,p.z-.133),(.203,1.9,.247),white,root,.099)
  disk('Nav',wing(d,12.8,.5),.087,.15,nav[1+d],root,'Y')
  label('F-WTSS',(9.56*d,-13.59,-.992),.762,ink,root,(pi-.08*d,0,pi/2),.99)
  for i in (1.66,2.61,3.53,4.5,5.47,6.25,7.98,8.72,9.55,10.4,11.24,11.97):
   for side in (-1,1):
    path('Rib line',[wing(d,i,.069+j*.017,side*1.003) for j in range(40)],.007,joint,root)
  for i in [2.45,3.18]:
   for j in [9.6,12.74,14.52]:
    x=d*i
    z=wing(d,i,(30+j-interp(i,W,1))/chord(i),-1)[2]
    ring('Access',(x,-j,z),.231,.014,joint,root)
    disk('Plug',(x,-j,z-.006),.078,.02,steel,root)
 # Swept fin. y is longitudinal
 F=[(.51,36.8,51.63,.53),(1.6,39.55,51.5,.41),(2.5,42.6,51.46,.274),(7.91,48.03,51.33,.076),(8.03,48.2,51.29,.059)]
 def fin(z,t,d,e=0):
  return (d*(interp(z,F,3)*(.085+.915*sin(pi*t)**.52)+e),30-interp(z,F,1)*(1-t)-interp(z,F,2)*t,z)
 for d in [-1,1]:
  grid('Dérive',[[fin(.51+7.52*i/78,j/40,d) for j in range(41)] for i in range(79)],white,root)
  for a,c,mt in [(6.95,7.69,blue),(7.69,7.81,red),(7.84,8.03,ink)]:
   grid('Fin flash',[[fin(z,j/36,d,.008) for j in range(37)] for z in [a,(a+c)/2,c]],mt,root)
  for a,c,m in [(.18,.39,blue),(.39,.6,white),(.6,.81,red)]:
   grid('Drapeau',[[fin(z,a+(c-a)*j/8,d,.019) for j in range(9)] for z in [6.1,6.71]],m,root)
  label('F-WTSS',(d*.239,-18.65,5.24),.952,ink,root,(pi/2-.041,0,d*pi/2),1.03)
  label('001',(d*.286,-17.34,3.96),.6,blue,root,(pi/2,0,d*pi/2))
  path('Rudder',[fin(z,.83,d,.009) for z in range(1,9)],.019,joint,root)
  for z in (2.5,4.45,5.96):
   path('Division',[fin(z,j/30,d,.001) for j in range(31)],.009,joint,root)
 box('Fin cap',(0,-19.735,8.012),(.12,3.13,.057),ink,root,.024)
def exhaust():
 aluminium=mat('Duralumin','A4A9AE',.69,.34)
 for d in [-1,1]:
  X=5.84*d
  for z in (-.63,-2.39):
   box('Olympus pair',(X,-10.81,z),(4.02,11.6,.166),silver,root,.075)
  for x in [X-1.92,X,X+1.92]:
   box('Splitter',(x,-10.66,-1.49),(.16,11.39,1.81),white,root,.07)
   box('Forward lip',(x,-4.995,-1.49),(.179,.176,1.78),edge,root,.078)
   for y in [-6.58,-8,-11,-14,-15]:
    box('Joint',(x,y,-1.5),(.173,.024,1.76),joint,root)
  for k in [-1,1]:
   x=X+k*.96;z=-1.52
   box('Throat',(x,-7.9,z),(1.88,1,1.73),black,root,.05)
   box('Block',(x,-12,z),(1.85,8.71,1.8),darksteel,root,.08)
   rampobj=obj('Inlet ramp',None,(x,-5.09,-.745),root)
   box('Ramp',(0,-1.32,0),(1.76,2.64,.12),joint,rampobj,.04)
   anim(rampobj,'rotation_euler',lambda f:(.286*step(1,2.05,mach(f)),0,0),655,2430,6)
   for j in range(8):
    box('Heat panel',(x,-8.06-j*1.075,-2.478),(1.842,1.049,.025),[silver,aluminium,silver,aluminium][j%4],root,.01)
    if j in (2,5):
     ring('Inspection',(x,-8.06-j*1.075,-2.496),.19,.012,steel,root)
     disk('Bushing',(x,-8.06-j*1.075,-2.498),.064,.021,edge,root)
    for side in [-1,1]:box('Service rail',(x+.829*side,-8.06-j*1.075,-2.503),(.031,1.031,.034),edge,root,.01)
   for j in range(5):box('Bleed',(x,-6-j*.17,-2.48),(1.34,.064,.023),darksteel,root)
   lathe('Exit nozzle',(x,-16.4,z),[(.927,-.34),(.922,.1),(.813,1.14),(.761,1.15),(.686,.85),(.65,0),(0,0)],steel,root,'Y')
   for j in range(24):
    a=tau*j/24
    rod('Petal',(x+.92*cos(a),-16.52,z+.92*sin(a)),(x+.811*cos(a),-17.53,z+.811*sin(a)),.023,darksteel,root)
   for y in (-16.67,-17,-17.4):
    ring('Band',(x,y,z),.922-.109*(-y-16.48),.026,edge,root,'Y')
   for sg in [-1,1]:
    hinge=obj('Eyelid',None,(x,-16.45,z+sg*.932),root)
    box('Shell',(0,-.66,0),(1.75,1.48,.108),steel,hinge,.051)
    anim(hinge,'rotation_euler',lambda f:(sg*(.164-.121*reheat(f)),0,0),320,715)
   m=mat('Burner','FF853F',.34,.31)
   anim(bs(m).inputs['Emission Strength'],'default_value',lambda f:4.5*reheat(f),320,715,1)
   for a in (.23,.37,.5,.623):ring('Reheat manifold',(x,-16.66,z),a,.045,m,root,'Y')
   disk('Turbine',(x,-16.5,z),.689,.22,ink,root,'Y')
   for j in range(12):rod('Vane',(x,-16.74,z),(x+.65*cos(j*pi/6),-16.74,z+.65*sin(j*pi/6)),.024,steel,root)
   for i in range(2):
    n,t,out=material('Mach cells')
    v=tex(t);q=node(t,'ShaderNodeSeparateXYZ');link(t,q,0,v)
    u=q.outputs[1]
    phase=node(t,'ShaderNodeValue').outputs[0];anim(phase,'default_value',lambda f:-f*.98+x*35,330,711,1)
    wave=mathn(t,'SINE',mathn(t,'ADD',phase,mathn(t,'MULTIPLY',u,4.2+x*.04)))
    power=node(t,'ShaderNodeValue').outputs[0];anim(power,'default_value',reheat,331,709,1)
    amp=mathn(t,'MULTIPLY',power,mathn(t,'MULTIPLY',mathn(t,'ADD',1,mathn(t,'MULTIPLY',u,.127)),mathn(t,'ADD',.59,mathn(t,'MULTIPLY',.18,wave))))
    axial=mathn(t,'ADD',1,mathn(t,'MULTIPLY',u,.118))
    amp=mathn(t,'MULTIPLY',mathn(t,'MULTIPLY',noise(t,v,2.2,4),1.86),mathn(t,'MULTIPLY',axial,amp))
    e=node(t,'ShaderNodeEmission');link(t,e,0,rgb('FF6412' if i else '327BFF'));link(t,e,1,mathn(t,'MULTIPLY',amp,1.92 if i else 5.01))
    add=node(t,'ShaderNodeAddShader');link(t,add,0,e.outputs[0]);link(t,add,1,node(t,'ShaderNodeBsdfTransparent').outputs[0]);link(t,out,0,add.outputs[0])
    rows=[]
    for j in range(65):
     a=j/64;r0=(.435 if not i else .671)*(.96-.89*a+.051*sin(a*31+x))
     rows.append([(r0*cos(h*pi/12),-a*(8 if i else 5.53),r0*sin(h*pi/12)) for h in range(24)])
    o=grid('Plume',rows,n,root,True);o.location=(x,-17.07,z)
    anim(o,'scale',lambda f:(1,.0001+reheat(f)*(.88+.089*sin(f*1.35+x)),1),331,710,1)
    o.visible_shadow=False
def gear():
 rubber=mat('Tyre','222022',0,.57)
 for d in (-1,0,1):
  r=.537 if d else .399
  p=(d*3.13,-9 if d else 16.06,-.71 if d else -1.42)
  l=4.12+p[2]-r
  pivot=obj('Main trunnion' if d else 'Nose swivel',None,p,root)
  anim(pivot,'rotation_euler',lambda f:(0,d*fold(f)*1.78,0) if d else (1.99*fold(f+5),0,0),455,550)
  hub=obj('Oleo',None,(0,0,-l),pivot)
  anim(hub,'location',lambda f:(0,0,-l-.21*step(438 if d else 410,457 if d else 426,f)+(.515 if d else .19)*fold(f)),401,550)
  disk('Cylinder',(0,0,-.84),.14,1.79,silver,pivot)
  disk('Piston',(0,0,.78),.097,1.55,edge,hub)
  for side in (-1,1):
   rod('Brace',(side*.087,.083,-1.39),(side*.47,.88,0),.048,silver,pivot)
   path('Torque',[(0,.12,.18),(0,.359,.63),(0,.13,1.1)],.046,steel,hub)
   rod('Hydraulic',(side*.136,0,-.12),(side*.136,0,-1.61),.018,ink,pivot)
  for y in ([-.619,.619] if d else [0]):
   rod('Truck',(0,0,.154),(0,y,0),.128,steel,hub)
   rod('Axle',(-.43,y,0),(.43,y,0),.11,silver,hub)
   for k in [-1,1]:
    wheel=obj('Wheel',None,(k*(.283 if d else .214),y,0),hub)
    anim(wheel,'rotation_euler',lambda f:(-(travel(min(f,449))+98*(1-exp(-max(0,f-449)/24)))/r,0,0),334,542,1)
    a=.197 if d else .144
    lathe('Pneu',(0,0,0),[(r*.55,-a),(r*.83,-a),(r*.964,-a*.77),(r,-a*.53),(r,a*.53),(r*.964,a*.77),(r*.83,a),(r*.55,a)],rubber,wheel,'X')
    disk('Rim',(0,0,0),.57*r,a*2,steel,wheel,'X')
    ring('Bead',(a*k,y*0,0),r*.509,.024,edge,wheel,'X')
    disk('Bearing',(a*k,0,0),r*.235,.08,silver,wheel,'X')
    for j in range(8):disk('Brake',(a*k,cos(j*pi/4)*r*.368,sin(j*pi/4)*r*.368),.046,.024,ink,wheel,'X',10)
  door=obj('Bay doors',None,(d*3.62 if d else .54,p[1],p[2]-.014),root)
  box('Skin',(-d*1.319 if d else -.54,0,0),(2.66 if d else 1.09,2.58 if d else 3.45,.095),silver,door,.039)
  anim(door,'rotation_euler',lambda f:(0,(-d if d else -1)*1.38*(1-ease(523,550,f)),0),520,550)
 tail=obj('Bumper',None,(0,-20,-.68),root)
 rod('Tail skid',(0,0,0),(0,0,-.98),.068,steel,tail)
 disk('Roller',(0,0,-.96),.184,.29,ink,tail,'X')
 anim(tail,'rotation_euler',lambda f:(-2*fold(f),0,0),465,550)
def plane():
 skinbody();wings();exhaust();gear()
 anim(root,'rotation_euler',lambda f:(pitch(f),bank(f),0),1,2520,2)
