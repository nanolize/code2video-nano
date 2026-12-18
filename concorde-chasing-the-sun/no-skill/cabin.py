from metal import *
slate=mat('Enamel','475053',.29,.41)
lampblack=mat('Bakelite','191814',.18,.28)
letters=mat('Phosphor','FFDF99',.19,.37,.91)
dial=mat('Dial','0D1316',.04,.39)
crt=mat('P31','164637',.24,.17,.77)
trace=mat('Electron','57FFBD',light=2.7)
def fixture(n,p,m,parent,r=.009):
 disk(n,p,r,.007,m,parent,'Y',12)
def panel():
 deck=obj('Flight test / panel',None,(0,17.8,.192),root)
 box('Main',(0,.073,-.131),(2.16,.14,.91),slate,deck,.025)
 box('Brow',(0,-.068,.31),(2.11,.262,.06),ink,deck,.023)
 for x in (-.83,.86):
  for z in (.14,-.13,-.38):
   box('Unit',(x,-.013,z),(.352,.04,.238),ink,deck,.011)
   for j in range(3):
    for k in range(4):
     fixture('CB',(x-.114+.077*k,-.06,z-.071+.068*j),steel,deck,.02)
 def instrument(x,z,R,name,span):
  parent=obj(name,None,(x,0,z),deck)
  box('Gauge',(0,-.011,0),(2.18*R,.035,2.18*R),ink,parent,.017)
  for i in (-1,1):
   for j in (-1,1):
    fixture('Lock',(i*.929*R,-.033,j*.929*R),steel,parent,R*.058)
    rod('Slot',(i*.929*R-.005,-.037,j*.929*R+.003),(i*.929*R+.005,-.037,j*.929*R-.003),.001,ink,parent)
  for r0,y,m in [(1,-.039,steel),(.964,-.043,lampblack),(.87,-.047,dial)]:
   disk('Scale',(0,y,0),R*r0,.009,m,parent,'Y',72)
  ring('Knurl',(0,-.052,0),R*.946,R*.053,lampblack,parent,'Y',80)
  ring('Index',(0,-.056,0),R*.854,R*.012,edge,parent,'Y',80)
  def angle(v):return radians(-139+v*278/span)
  for i in range(51):
   a=angle(i*span/50)
   def pt(r):return (R*r*sin(a),-.054,R*r*cos(a))
   rod('Graduation',pt(.832),pt(.708 if i%5==0 else .779),R*(.012 if i%5==0 else .006),letters,parent)
   if i%5==0:
    v=i*span/50
    label('%g'%v if span!=2.5 else ('%.2f'%v).rstrip('0').rstrip('.'),pt(.598),R*.134,letters,parent)
  label(name,(0,-.0541,-.31*R),.145*R,letters,parent)
  label('S.F.I.M.',(0,-.0543,.28*R),.084*R,white,parent)
  needle=obj(name+' needle',None,(0,-.06,0),parent)
  mesh('Pointer',[(-.041*R,0,-.23*R),(.041*R,0,-.23*R),(.011*R,0,.798*R),(-.011*R,0,.798*R)],[(0,1,2,3)],letters,needle)
  for ra,y,m in [(.114,-.06,lampblack),(.057,-.065,edge)]:disk('Hub',(0,y,0),ra*R,.008,m,parent,'Y')
  fn=lambda f:angle(mach(f) if name=='MACH' else 23+104*(mach(f)/2.05)**2 if name=='TEMP C' else span*(.194+.21*mach(f)))
  anim(needle,'rotation_euler',lambda f:(0,fn(f),0),314,2520,5)
  if name in ['MACH','TEMP C']:
   v='2.05' if name=='MACH' else '127'
   o=label(v,(0,-.055,-.524*R),R*.202,amber,parent)
   anim(o,'scale',lambda f:(step(889,928,f),)*3,1,950,3)
   o=label('0.0' if name=='MACH' else '23',(0,-.055,-.524*R),R*.202,amber,parent)
   anim(o,'scale',lambda f:(1-step(297,335,f),)*3,1,345,3)
  lathe('Crystal',(0,-.071,0),[(.873*R,-.004),(.48*R,.001),(0,.002)],glass,parent,'Y')
 for x,z,r0,n,v in [(-.185,.068,.202,'MACH',2.5),(.16,.089,.133,'TEMP C',150),(.48,.08,.146,'ALT',20),(-.536,.075,.105,'IAS',500),(-.216,-.321,.136,'VSI',10),(-.53,-.241,.13,'RPM',100),(.493,-.279,.135,'FUEL',10)]:
  instrument(x,z,r0,n,v)
 for j in range(6):
  box('Lamp',(.04+.046*j,-.019,-.112),(.04,.048,.031),[amber,ink,red,trace,amber,ink][j],deck,.004)
  fixture('Sleeve',(.04+.046*j,-.03,-.185),silver,deck,.018)
  pin=obj('Toggle',None,(.04+.046*j,-.032,-.185),deck)
  rod('Throw',(0,0,0),(0,-.065,0),.008,edge,pin)
  anim(pin,'rotation_euler',lambda f:(.65-1.3*step(191+28*j,195+28*j,f),0,0),185,333,1)
 label('R E H E A T',(.15,-.016,-.24),.032,letters,deck)
 box('Pedestal',(.138,-.266,-.641),(.477,.625,.49),ink,deck,.036)
 for i in range(4):
  x=.003+i*.09
  box('Track',(x,-.285,-.391),(.068,.495,.019),steel,deck,.006)
  box('Slot',(x,-.285,-.38),(.031,.445,.01),black,deck,.003)
  pivot=obj('Throttle',None,(x,-.325,-.535),deck)
  box('Stem',(0,0,.191),(.033,.053,.36),silver,pivot,.014)
  disk('Grip',(0,0,.377),.052,.084,lampblack,pivot,'X')
  label(str(i+1),(0,-.054,.377),.04,letters,pivot)
  anim(pivot,'rotation_euler',lambda f:(.56-1.08*ease(201+i,258+i,f),0,0),188,265,1)
 for x in [-.52,.58]:
  box('Seat',(x,-1.42,-.26),(.53,.214,1.05),ink,deck,.086)
  box('Cushion',(x,-1.14,-.734),(.54,.566,.15),slate,deck,.06)
 key=lamp('Filament','POINT',6,(-.389,-.34,.14),'FF9D4D',.089,deck)
 a=lamp('Canopy','AREA',12,(.45,-.45,.527),'A2CFFF',.56,deck);look(a,(0,0,0))
 anim(a,'location',lambda f:(.42+.315*sin(f*.024),-.439,.37),1,1002,4)
def lab():
 box('Floor',(0,4.2,-.981),(2.12,14,.11),joint,root)
 for d in [-1,1]:
  for j in range(13):
   y=10.7-j*1.152
   path('Rib',[(d*1.39*sin(t/24*2.17),y,1.435*cos(t/24*2.17)) for t in range(25)],.026,silver,root)
  box('Rail',(.72*d,4,-.906),(.073,14,.042),edge,root,.015)
  for j in range(5):
   y=9.2-2.42*j;x=d*.94
   box('Rack',(x,y,-.153),(.408,1.35,1.478),slate,root,.037)
   for k in (-1,1):box('Strut',(x-.218*d,y+.644*k,-.136),(.038,.04,1.541),edge,root,.01)
   for k in range(6):
    z=-.75+k*.224
    box('Test unit',(x-.223*d,y+.328,z),(.065,.56,.197),ink,root,.012)
    for m in range(4):disk('Cal',(x-.274*d,y+.15+m*.113,z),.035,.046,steel if m else amber,root,'X',16)
   box('CRT',(x-.244*d,y-.278,.273),(.13,.55,.41),black,root,.053)
   box('Phosphor',(x-.3*d,y-.278,.273),(.092,.44,.326),crt,root,.045)
   path('Signal',[(x-.349*d,y-.462+i*.004,.276+.021*sin(i*.383)+.088*exp(-((i-36)/3)**2)) for i in range(93)],.004,trace,root)
   box('Task light',(d*.883,y,.785),(.094,1.09,.073),amber,root,.021)
   lamp('Amber','POINT',8,(d*.76,y,.682),'FF9239',.183,root)
   for u in range(3):
    path('Coax',[(d*(.586+.066*cos(t*pi/42)),y-.2+.054*u+.015*t,.14-.836*sin(t*pi/42)) for t in range(43)],.012,[ink,red,black][u],root)
 for i,y in enumerate(ports):
  ring('Pressure ring',(0,y,1.375),.286,.028,silver,root)
  for j in range(12):disk('Bolt',(.286*cos(j*pi/6),y+.286*sin(j*pi/6),1.349),.018,.026,steel,root,N=6)
  for x in (-.27,.27):rod('Gimbal',(x,y,-.901),(x,y,1.25),.028,edge,root)
  if i!=2:
   box('Stage',(0,y,-.555),(.68,.53,.68),slate,root,.037)
   for a,c,r0,m in [(-.24,.37,.196,silver),(.37,.51,.21,ink),(.51,.85,.155,steel),(.85,1.01,.166,ink),(1.01,1.09,.123,glass)]:
    disk('Coronagraph',(0,y,(a+c)/2),r0,c-a,m,root)
   for j in range(9):ring('Focus',(0,y,.551+.046*j),.156,.009,edge,root)
  else:
   for j in range(3):ring('Optical bench',(0,y,.72+j*.086),.228,.029,[ink,silver,darksteel][j],root)
  disk('Dewar',(.49,y,-.434),.157,.95,edge,root)
  for j in range(3):ring('Strap',(.49,y,-.743+j*.345),.163,.024,steel,root)
  a=lamp('Quartz bounce','AREA',3,(0,y,1.308),'AACCFF',.38,root)
