from review import *
from score import meter
import re,wave
pending='out/.final.pending.mp4'
master='out/audio/master.wav'
def encode():
 run(['ffmpeg','-nostdin','-y','-hide_banner','-loglevel','error','-xerror','-framerate','24','-start_number','1','-start_number_range','1','-i','out/assembly/frame_%04d.png','-i',master,'-map','0:v:0','-map','1:a:0','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-preset','medium','-crf','14','-pix_fmt','yuv420p','-fps_mode','passthrough','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-video_track_timescale','24000','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-t','105.000','-movflags','+faststart',pending])
def probe():
 out=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',pending]))
 write('encode',out)
 v,a=out['streams']
 for key,val in dict(width=1920,height=1080,codec_name='h264',pix_fmt='yuv420p',color_range='tv',color_space='bt709',color_transfer='bt709',color_primaries='bt709',sample_aspect_ratio='1:1',field_order='progressive',nb_read_frames='2520').items():assert v[key]==val,(key,v[key])
 assert Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==24
 for d in [out['format'],a,v]:assert float(d['start_time'])==0 and Fraction(d['duration'])==105,d
 assert a['codec_name']=='aac' and a['channels']==2 and int(a['sample_rate'])==48000
 return Fraction(v['time_base'])
def decode(tb):
 log=A/'showinfo.log'
 with log.open('wb') as h:
  raw=subprocess.check_output(['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-nostats','-xerror','-err_detect','explode','-i',pending,'-map','0:v:0','-an','-vf','showinfo,extractplanes=y,scale=96:54:flags=area:in_range=full:out_range=full,format=gray','-fps_mode','passthrough','-f','rawvideo','-'],stderr=h)
 y=np.frombuffer(raw,dtype='u1').reshape(2520,54,96).astype('f')
 ref=np.load(A/'ref.npy')
 y=np.clip((y-16)*(255/219),0,255);errs=np.abs(ref-y).mean((1,2))
 rows=[];seen=set()
 for line in log.read_text().splitlines():
  q=re.search(r'showinfo.*? n:\s*(\d+) pts:\s*(\d+)',line)
  if not q:continue
  n,pts=map(int,q.groups())
  assert n==len(rows) and tb*pts==Fraction(n,24) and 'fmt:yuv420p' in line and 's:1920x1080' in line,line
  m=re.search(r' duration:\s*(\d+)',line)
  if m:assert int(m[1])*tb==Fraction(1,24)
  key=re.search(r'plane_checksum:\[([^\]]+)\]',line)[1]
  assert key not in seen,(n,key)
  seen.add(key)
  mean=float(y[n].mean())
  if n<2500:assert 2.5<mean<253,(n,mean)
  rows.append(dict(frame=n+1,pts=pts,checksum=key,mean=mean,MAE=float(errs[n]),gain=fadegain(n+1)))
 assert len(rows)==2520,len(rows)
 table('decoded_frames',rows)
 data=dict(frames=len(rows),unique=len(seen),worst_MAE=float(max(errs)),worst_index=int(errs.argmax())+1,mean_MAE=float(errs.mean()),last=rows[-1])
 print(data,flush=True);write('decode',data)
 assert max(errs)<=3 and y[-1].mean()<.2
def metrics(path,v):
 assert v.shape==(TOTAL_SAMPLES,2) and np.isfinite(v).all()
 def db(x):return 10*np.log10(np.mean(np.square(x),dtype='d')+1e-18)
 def windows(n):return [db(w) for w in np.split(v,n)]
 loud,peak=meter(path)
 m=dict(lufs=loud,true_dBTP=peak,scale='float, 1.0 full scale',frames=len(v),rms=db(v),mono=db(v.mean(1)),channel=[db(x) for x in v.T],clip_ratio=float(np.mean(abs(v)>=1)),coherence=np.corrcoef(v.T)[0,1],five_seconds=windows(21),ninths=windows(9),breakdown=db(v[2218000:2658000]),first_sec=db(v[:48000]),last_second=db(v[-48000:]),last_ms=db(v[-48:]))
 assert -17<=loud<=-15 and peak<=-1 and min(m['five_seconds']+m['ninths'])>-54 and m['clip_ratio']<.01 and m['rms']>-48,m
 return m
def audio(movie):
 with wave.open(master,'rb') as w:
  assert w.getframerate()==48000 and w.getnframes()==5040000 and w.getnchannels()==2
  x=np.frombuffer(w.readframes(5040000),'<i2').reshape(-1,2).astype('f')/32768
 raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',movie,'-map','0:a:0','-vn','-ac','2','-ar','48000','-f','f32le','-'])
 padded=np.frombuffer(raw,'<f4').reshape(-1,2);y=padded[:len(x)];assert 0<=len(padded)-len(x)<1024
 result=dict(master=metrics(master,x),AAC=metrics(movie,y),aac_padding=len(padded)-len(x),fade=5001600,locks={})
 for i in [334,667,1110,1441,1996]:
  q=frame_sample(i)
  v=x[q-12000:q+12000].mean(1);z=y[q-12000:q+12000].mean(1)
  a=np.fft.irfft(np.fft.rfft(v)*np.fft.rfft(z).conj())
  j=int(a.argmax());j=j if j<len(a)/2 else j-len(a)
  result['locks'][str(i)]=dict(sample=q,lag=j,corr=np.corrcoef(v,z)[0,1])
  assert abs(j)<=2
 print(result,flush=True);write('audio',result)
if __name__=='__main__':
 if 'validate' not in sys.argv:encode()
 print('Full video decode',flush=True);decode(probe());audio(pending)
 os.replace(pending,'out/final.mp4')
