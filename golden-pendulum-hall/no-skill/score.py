import pathlib, sys
from PIL import Image, ImageFont, ImageDraw
root = pathlib.Path(sys.argv[1])
# Letter-spaced title printed as a single high-resolution optical matte.
s=3
typ=Image.new('RGBA',(1280*s,720*s))
draw=ImageDraw.Draw(typ)
def type_line(x,y,filename,size,tracking,string,col):
    font=ImageFont.truetype('/usr/share/fonts/opentype/urw-base35/'+filename+'.otf',size*s)
    x*=s
    for ch in string:
        draw.text((round(x),y*s),ch,font=font,fill=col,anchor='ls')
        x+=font.getlength(ch)+tracking*s
type_line(76,601,'NimbusRoman-Regular',39,4,'GOLDEN PENDULUM HALL','#fff1d3')
type_line(78,642,'NimbusSans-Regular',18,2,'—  Procedural Three.js','#eed098')
typ=typ.resize((1280,720),Image.Resampling.LANCZOS)
(root/'type.rgba').write_bytes(typ.tobytes())
(root/'ready').touch()

# D major ninth. The pulse grid divides the two-second centre pendulum cycle.
import numpy as np
import wave, os
if os.getenv("STILLS"):
    sys.exit()
rate=44100
length=12*rate
t=np.arange(length)/rate
rng=np.random.default_rng(4377)
tau=2*np.pi
dry=np.zeros((2,length))
def freq(note):
    return 440*2**((note-69)/12)
def place(t0, tone, pan, level):
    k=round(t0*rate)
    n=min(len(tone),length-k)
    for ch,g in enumerate([np.sqrt(.5-.5*pan),np.sqrt(.5+.5*pan)]):
        dry[ch,k:k+n]+=level*g*tone[:n]

# Resonant bars with a stretched fourth partial, bronze highs and a felt transient.
def bell(at, note, pan, gain, sustain=1):
    f=freq(note)
    tt=t[:min(int(rate*2.85*sustain),length-round(at*rate))]
    x=tau*tt*f
    tone=np.zeros_like(tt)
    for ratio,vol,tail in [(1,1,.52),(2.003,.26,.39),(3.998,.25,.18),(4.083,.12,.31),(6.81,.105,.12),(9.27,.04,.064)]:
        tone+=vol*np.exp(-tt/(tail*sustain))*np.sin(x*ratio+.19*np.exp(-tt*147))
    tone+=.06*rng.standard_normal(len(tt))*np.exp(-tt*340)
    place(at,tone*(1-np.exp(-tt*530)),pan,gain)

for j,note in enumerate([62,69,76,73,57,69,74,76,59,66,73,78,57,64,71,69]):
    at=j*.5
    bell(at,note,.55*np.sin(j*1.48),[.44,.25,.32,.19][j%4])
    if j%4==0:
        bell(at,note-12,-.05,.29,1.46)
    if j in (3,6,9,10,11,13,14,15):
        bell(at+.25,[81,78,76,73][j%4],-.63*np.sin(j*1.48),.114,1.14)
for at,note,pan,vol in [(8,38,0,.40),(8,50,0,.41),(8.025,57,-.32,.28),(8.09,64,.28,.21),(8.19,66,-.5,.18),(8.5,69,.38,.23),(9,73,-.28,.18),(9.5,76,.48,.18),(10,74,0,.32),(10.02,62,-.25,.24),(10.07,81,.34,.16),(10.14,86,-.48,.10)]:
    bell(at,note,pan,vol,2.75)

# Slowly beating strings. Motion broadens in the upper voices at the crane cut.
for note,level,start,end in [(38,.171,0,4.9),(45,.102,0,8.7),(50,.078,0,5.5),(57,.06,0,8.9),(64,.046,0,4.4),(66,.037,1.1,5.65),(35,.14,3.74,6.3),(42,.08,3.79,6.32),(33,.17,5.84,8.49),(52,.055,5.77,8.48),(38,.22,7.65,12.9),(45,.15,7.86,12.9),(50,.11,7.93,12.7),(57,.091,7.92,12.7),(62,.057,8.13,12.65),(66,.055,8.38,12.5),(73,.032,8.55,12.4),(76,.022,8.8,12.3)]:
    u=t[:min(round((end-start)*rate),length-round(start*rate))]
    env=(1-np.exp(-u*2.79))*np.clip((end-start-u)/1.03,0,1)*(.89+.11*np.cos(np.pi*u*2))
    for j in [-1,1]:
        ph=tau*freq(note)*(1+j*.00135)*u+rng.uniform(-1.3,1.3)+.13*np.sin(2.21*u+j)
        place(start,env*(np.sin(ph)+.194*np.sin(2*ph)+.072*np.sin(3*ph)),.62*j,level*.59)

# Distinct stereo early reflections and diffuse, darker tails.
wet=np.zeros_like(dry)
fft_len=1<<20
times=t[:rate*4]
for ch in range(2):
    ir=rng.standard_normal(len(times))*np.exp(-2.08*times)*np.minimum(1,times*22)
    ir[:int(.029*rate)]=0
    ir=np.convolve(ir,np.hanning(14),mode='same')
    ir*=.64/np.linalg.norm(ir)
    for k,delay in enumerate([.037,.061,.105,.144,.237,.374]):
        ir[int((delay+ch*.008)*rate)]+=.183*.80**k
    signal=dry[ch]*.72+dry[1-ch]*.28
    wet[ch]=np.fft.irfft(np.fft.rfft(signal,fft_len)*np.fft.rfft(ir,fft_len),fft_len)[:length]
mix=dry+wet*.37
mix*=np.clip(t/.018,0,1)*(.5-.5*np.cos(np.pi*np.clip((12-t)/.86,0,1)))
mix=np.tanh(mix*.88)
mix*=.585/np.max(np.abs(mix))
with wave.open(str(root/'score.wav'),'wb') as fp:
    fp.setparams((2,2,rate,length,'NONE','uncompressed'))
    fp.writeframes(np.round(mix.T*32767).astype('<i2').tobytes())
(root/'score.wav').rename(root/'music.wav')
