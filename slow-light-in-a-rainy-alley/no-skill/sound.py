"""A stereo night recording assembled from seeded synthesis, in metres and seconds."""
import json, subprocess, re, wave
import numpy as np

timing=json.load(open('work/cues.json'))
A,B,C=timing['cues']
sr=48000
seconds=timing['duration']
fps=timing['fps']
count=int(sr*seconds)
tau=np.pi*2
rng=np.random.default_rng(100287)
random=rng.uniform
timeline=np.arange(count)/sr
sfx=np.zeros((count,2))
score=np.zeros_like(sfx)
sky=np.zeros_like(sfx)
def frame(t):
    return np.ceil(t*fps-1e-7)/fps
def sec(t):
    return np.arange(round(t*sr))/sr
def smooth(t):
    q=np.clip(t,0.,1.)
    return q*q*(3.-2.*q)
def envelope(t,l,r,attack,release):
    return smooth((t-l)/attack)*smooth((r-t)/release)
def band(t,lo,hi,decay=2):
    n=len(t)
    f=np.fft.rfftfreq(n,1/sr)
    db=(1+(lo/(f+.00001))**4)**-.5*(1+(f/hi)**(decay*2))**-.5
    a=np.fft.irfft(db*np.fft.rfft(rng.normal(size=n)),n)
    return a/np.std(a)
def put(stem,a,start,pan=0,gain=1):
    i=int(round(sr*start))
    z=min(i+len(a),count)
    j=max(0,i)
    if z<=j:return
    if isinstance(pan,np.ndarray):
        pan=pan[j-i:z-i]
    u=(pan+1)*np.pi/4
    b=a[j-i:z-i]*gain
    stem[j:z,0]+=b*np.cos(u)
    stem[j:z,1]+=b*np.sin(u)
def osc(t,f):
    return np.sin(tau*t*f)
def hz(n):
    return 440*2**((n-69)/12)
# Distant traffic in stereo, soft moving air, occasional small patter on the canvas.
t=timeline
put(sky,band(t,42,188)*(.88+.066*osc(t,.29)+.14*osc(t,.092)),0,0,.024)
for p in [-.79,.79]:
    put(sky,band(t,132,560)*(.9+.19*osc(t,.061+p*.017)),0,p,.0102)
    put(sky,band(t,1300,6200)*(.96+.112*osc(t,.15+p*.078)),0,p,.0038)
    put(sky,band(t,318,1960)*(.71+.181*osc(t,.407+p*.104)),0,p,.0043)
for center,vel in [(4,.91),(16,-.87),(29,.7),(42,-.86)]:
    x=sec(13)
    amp=np.exp(-.182*(x-6.5)**2)
    far=band(x,66,464)*.64+osc(x,96+vel*2*np.sin(.29*x))*.31+band(x,340,1080)*.26
    put(sky,far*amp,center-6.5,vel*np.tanh((x-6.5)*.44),.0119)
for i in range(645):
    u=sec(.088)
    rain=band(u,1900,10600)*np.exp(-u*random(93,222))
    put(sky,rain,random(0,seconds),random(-1,1),random(.0019,.0074))
# Slow, individual downspout drips with a resonating air bubble and a quieter return splash.
for hit in timing['hits']:
    start=hit['t']
    if not -.5<start<seconds:continue
    x=sec(.283)
    i=hit['i']
    pan=[-.67,.79,-.48,.54][i]+random(-.167,.164)
    gain=[.068,.036,.024,.023][i]*random(.62,1.13)
    f=[757,1027,1593,1393][i]*random(.78,1.26)
    bubble=osc(x,f*(1+.29*(1-np.exp(-x*44))))*np.exp(-x*61)
    splash=band(x,1630,6153)*np.exp(-x*137)
    thud=osc(x,f*.459)*np.exp(-x*122)
    tube=osc(x,339+i*107)*np.exp(-x*19)
    put(sfx,(.72*bubble+.41*splash+.36*thud+.092*tube)*smooth(x/.0009),start,pan,gain)
    if rng.random()>.27:
        put(sfx,osc(x,f*1.6*(1+x*3))*np.exp(-x*108)*smooth(x/.0011),start+random(.031,.076),pan,gain*.36)
# Moth wingbeats, fluttering in and out of earshot.
for i in range(24):
    v=sec(random(.37,1.412))
    trem=(.5+.5*osc(v,random(34,54)+osc(v,5)))**5
    rustle=band(v,740,3270)*.92+osc(v,143+osc(v,1.9)*4)*.45
    put(sfx,rustle*trem*np.sin(np.pi*v/v[-1])**2,random(0,45),random(-.65,.65)+.24*osc(v,1.08),random(.0032,.009))
# Physical switches. Flight times were solved by timing.mjs at the moving receiver.
def click(start,pan,gain,ratio):
    for delay,scale,shift in [(0,1.,1.),(.0068,.63,1.28),(.024,.27,.714)]:
        x=sec(.139)
        body=sum(osc(x,f*ratio*shift)*np.exp(-x*d)*a for f,d,a in
                 [(243,91,.56),(948,148,.45),(1663,166,.47),(3234,193,.24),(4237,335,.11)])
        snap=band(x,1260,7100)*np.exp(-x*490)
        put(sfx,(body+snap*.8)*smooth(x/.00021),start+delay,pan,gain*scale)
for cue,pan,level in [(A,-.36,.233),(B,-.437,.061),(C,.59,.049)]:
    click(cue['click'],pan,level,1.01)
    click(cue['stop'],pan,level*.951,.848)
# Continuous ballast buzz reaches the listener at sound speed, with a little arc at strike.
x=timeline-C['click']
hum=sum(osc(x,50*k)*(1./k**.86) for k in [2,3,4,6,11,14,19,26,34,37])
hum+=.084*band(x,900,4518)*(.5+.5*osc(x,100))
put(sfx,hum*envelope(x,0,C['stop']-C['click']+.052,.025,.078)*(.82+.127*osc(x,.617)),0,.739,.018)
for delay in [0,.089,.126,.292]:
    x=sec(.25)
    put(sfx,(band(x,2700,6150)+.41*osc(x,3100))*np.exp(-x*51),C['click']+delay,.741,.012)
# A miniature score for felt hammers, rubbed glass and low strings.
# Its score marks align with the first frame that receives each optical path.
def felt(start,n,gain,pan=0,life=6.,glass=.0):
    x=sec(life)
    f=hz(n)
    a=np.zeros_like(x)
    for j,weight in enumerate([1,.478,.226,.087,.069,.027,.011],1):
        fr=f*j*np.sqrt(1.+.00032*j*j)
        if fr>11000:continue
        ph=random(-.45,.45)
        a+=weight*np.exp(-x*(.815+.312*j)*4.7/life)*(.59*np.sin(tau*fr*x+ph)+.41*np.sin(tau*(fr*1.0012+.07)*x+ph))
    a+=glass*(.55*osc(x,f*2.709)+.31*osc(x,f*4.171))*np.exp(-x*3.04)
    a+=.105*band(x,264,1606)*np.exp(-x*33)
    a*=smooth(x/(.0047+glass*.018))*smooth((life-x)/.79)
    put(score,a,start,pan,gain)
def bow(start,end,notes,amp,attack=2.2,release=2.5):
    x=sec(end-start)
    for j,n in enumerate(notes):
        a=np.zeros_like(x)
        for ratio in [.9987,1.00146]:
            f=hz(n)*ratio
            wobble=osc(x,random(.086,.34))*.405+osc(x,random(3.9,4.8))*.045
            theta=tau*x*f+wobble+random(0,tau)
            a+=np.sin(theta)+.31*np.sin(2*theta)+.175*np.sin(3*theta)+.048*np.sin(4*theta)
        env=envelope(x,0,x[-1],attack+j*.21,release)*(.9+.1*osc(x,.191+j*.023))
        put(score,a*env,start,.35*(-1)**j,amp*(.91**j)*.508)
def glasswave(cue,pan,gain,pitch):
    left=frame(cue['on'])
    right=frame(cue['off'])
    path=np.array(cue['front'])
    # Use the spatial spread of path delays as an envelope, with a direct component.
    env=envelope(timeline,left,right+.67,1.32,.67)*.35
    for a,b in path[:6]:
        env+=envelope(timeline,frame(a)-.39,frame(b)+.39,.97,1.079)*.108
    phase=tau*hz(pitch)*timeline+.206*osc(timeline,.231)
    shimmer=.62*np.sin(phase)+.22*np.sin(2.004*phase)+.134*np.sin(3.002*phase)+.061*np.sin(4.001*phase)
    put(score,shimmer*env,0,pan,gain)
    felt(left,pitch+24,gain*.83,pan,5.,.37)
    felt(left+.035,pitch+31,gain*.459,pan*.74,4.,.365)
    x=sec(5.2)
    breath=band(x,155,850)+.4*band(x,1400,3800)
    put(score,breath*envelope(x,0,5.2,.66,4.19),left,pan,.147*gain)
glasswave(A,-.32,.075,45)
glasswave(B,-.55,.047,52)
glasswave(C,.55,.04,59)
bow(frame(A['on']),12.805,[38,45,53,64],.042,3.61,3.55)
bow(8.14,19.98,[34,41,50,57],.038,4.,3.91)
bow(15.38,24.136,[36,43,52,62],.034,3.94,2.64)
bow(21.413,31.46,[41,48,55,57,64],.037,3.99,3.63)
bow(26.95,36.42,[36,43,52,62],.039,3.41,4.11)
bow(31.865,44.36,[38,45,53,64],.035,3.64,7.48)
for k,(when,n,amp,pan) in enumerate([
    (frame(A['front'][0][0]),50,.084,-.21),(frame(A['front'][2][0]),65,.058,.32),
    (frame(A['front'][3][0]),64,.047,.22),(8.42,69,.035,-.34),
    (frame(A['front'][4][0]),58,.068,-.2),(12.33,62,.039,.22),
    (14.06,65,.039,-.32),(15.51,69,.035,.286),(16.07,72,.026,.21),
    (frame(B['on']),48,.076,-.16),(frame(C['on']),67,.054,.36),
    (frame(C['front'][2][0]),71,.029,.44),(frame(B['front'][3][0]),62,.041,.11),
    (22.78,57,.046,-.32),(23.67,65,.043,.327),(24.93,69,.032,.23),
    (26.46,72,.041,.19),(26.92,76,.022,.36),(28.51,67,.053,-.104),
    (30.15,64,.043,-.45),(30.87,62,.029,-.38),
    (frame(A['off']),50,.081,-.154),(frame(C['off']),65,.048,.42),
    (frame(B['off']),64,.042,-.37),(frame(A['front'][2][1]),57,.04,.23),
    (frame(A['front'][3][1]),62,.033,-.29),(frame(A['front'][4][1]),69,.016,.284)
]):
    felt(when,n,amp,pan,random(5.4,7.2),random(0,.15))
# Stereo early reflections from walls and a diffuse, frequency-dependent alley tail.
def alley(signal,length,decay):
    x=sec(length)
    output=np.zeros_like(signal)
    for ch in range(2):
        tail=(band(x,191,2820)*np.exp(-x/decay)+band(x,449,8611)*.56*np.exp(-x/(.391*decay)))
        tail*=smooth((x-.026)/.076)
        tail/=np.sqrt(np.sum(tail*tail))
        for delay,amp in [(.017,.239),(.028,.19),(.047,.118),(.069,.08),(.106,.077)]:
            tail[int((delay+random(-.003,.003))*sr)]+=amp
        nn=1<<(len(signal)+len(tail)-1).bit_length()
        sx=signal[:,ch]+.47*signal[:,1-ch]
        output[:,ch]=np.fft.irfft(np.fft.rfft(tail,n=nn)*np.fft.rfft(sx,n=nn),n=nn)[:count]
    return output
mix=sky+sfx+alley(sfx,1.65,.247)*.291+score+alley(score,4.9,.845)*.369
fade=np.minimum(1.,(seconds-timeline)/.6)
mix*=fade[:,None]
mix=.314*np.tanh(mix/.314)
def measure(data):
    p=subprocess.run(['ffmpeg','-nostats','-hide_banner','-f','f32le','-ac','2','-ar',str(sr),'-i','-','-af','ebur128=peak=true:framelog=verbose','-f','null','-'],input=data.astype('<f4').tobytes(),capture_output=True,check=True)
    txt=p.stderr.decode().split('Summary:')[-1]
    return float(re.search(r'I:\s*([-.\d]+)',txt)[1]),float(re.search(r'Peak:\s*([-.\d]+)',txt)[1])
lufs,peak=measure(mix)
gain=min(-16.-lufs,-1.8-peak)
master=mix*10**(gain/20)
print('Audio gain %.2f dB, mastered loudness %.1f LUFS, true peak %.1f dBTP'%(gain,*measure(master)))
with wave.open('work/score.wav','w') as out:
    out.setparams((2,2,sr,count,'NONE','none'))
    out.writeframes(np.rint(master*32767).astype('<i2').tobytes())
