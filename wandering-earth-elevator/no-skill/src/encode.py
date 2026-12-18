"""Controlled fade, colour conversion and delivery tests. Fails closed before publication."""
from pathlib import Path
from fractions import Fraction
import subprocess as sp
import os,sys,json,re,hashlib
import numpy as np
from PIL import Image
from timing import *
import audit
from sheet import sheet
QA=Path('out/qa')
PENDING='out/final.pending.mp4'
AUDIO='out/audio/master.wav'
FF=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-xerror']
def save_json(name,obj):
    (QA/(name+'.json')).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def probe(args,path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-of','json',*args,path]))
def loudness(path):
    info=sp.run(['ffmpeg','-hide_banner','-nostdin','-i',path,'-filter_complex','[0:a]ebur128=peak=true[m]','-map','[m]','-f','null','-'],stderr=sp.PIPE,check=True).stderr.decode()
    (QA/(Path(path).stem+'.ebu')).write_text(info)
    s=info.split('Summary:')[-1]
    return [float(re.search(key+r':\s+([-0-9.]+)',s)[1]) for key in ('I','Peak')]
def check_audio(path):
    buf=sp.check_output(FF+['-err_detect','explode','-i',path,'-map','0:a:0','-f','f32le','-'])
    a=np.frombuffer(buf,'<f4').reshape(-1,2)
    length=48000*45
    pad=len(a)-length
    assert 0<=pad<1024
    a=a[:length].astype(np.float64)
    assert np.isfinite(a).all() and np.max(abs(a[-128:]))<.001
    def db(x):return 10*np.log10(np.mean(x*x,axis=0)+1.e-24)
    windows=np.asarray([db(x) for x in np.split(a,9)])
    correlation=np.corrcoef(a.T)[0,1]
    clips=np.mean(abs(a)>=1)
    assert min(db(a))>-48 and windows.min()>-54 and abs(correlation)<.99999 and clips<.01
    lu,tp=loudness(path)
    assert abs(lu+16)<.7 and tp<=-1
    info=dict(rms=db(a).tolist(),windows=windows.tolist(),correlation=correlation,clipped=clips,lufs=lu,true_peak=tp,sample_frames=length,padding=pad)
    if path==PENDING:
        master=np.frombuffer(sp.check_output(FF+['-i',AUDIO,'-f','f32le','-']),'<f4').reshape(-1,2)
        info['pcm_correlation']=np.corrcoef(a.ravel(),master.ravel())[0,1]
        assert info['pcm_correlation']>.97
    return info
def encode():
    d=Path('out/encode');d.mkdir(exist_ok=True)
    for path in d.glob('frame_*.png'):path.unlink()
    for f in range(1,FRAME_END+1):
        p=Path(f'out/frames/frame_{f:04d}.png');new=d/p.name
        if f<=1066:os.link(p,new)
        else:
            fade=1-smooth(CUES['fade'],seconds(FRAME_END),seconds(f))
            table=np.rint(np.arange(256)*fade).astype(np.uint8).tolist()
            with Image.open(p) as im:im.point(table*3).save(new,compress_level=1)
    vf='scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    sp.run(FF+['-framerate','24','-start_number','1','-start_number_range','1','-i','out/encode/frame_%04d.png','-i',AUDIO,'-map','0:v:0','-map','1:a:0','-fps_mode:v','passthrough','-vf',vf,'-c:v','libx264','-crf','14','-preset','medium','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-video_track_timescale','60000','-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-t','45','-movflags','+faststart',PENDING],check=True)
def verify():
    x=probe(['-count_frames','-show_streams','-show_format'],PENDING)
    save_json('probe',x)
    v,a=x['streams']
    assert all(float(s['start_time'])==0 and float(s['duration'])==45 for s in [v,a,x['format']])
    expected=dict(codec_name='h264',width=1920,height=1080,pix_fmt='yuv420p',sample_aspect_ratio='1:1',field_order='progressive',r_frame_rate='24/1',avg_frame_rate='24/1',nb_read_frames='1080',color_range='tv',color_space='bt709',color_primaries='bt709',color_transfer='bt709')
    for k,value in expected.items():assert v[k]==value,(k,v[k])
    assert a['channels']==2 and a['sample_rate']=='48000' and a['codec_name']=='aac'
    fmt=['width','height','pix_fmt','color_range','color_space','color_primaries','color_transfer']
    times=probe(['-select_streams','v:0','-show_entries','frame=pts,duration,pkt_duration,interlaced_frame,'+','.join(fmt)],PENDING)['frames']
    assert len(times)==1080
    for i,f in enumerate(times):
        assert not f['interlaced_frame'] and all(f[k]==expected[k] for k in fmt)
        base=Fraction(v['time_base'])
        assert f['pts']*base==Fraction(i,FPS) and f.get('duration',f.get('pkt_duration'))*base==Fraction(1,FPS)
    save_json('presentation',times)
    sp.run(FF+['-err_detect','explode','-i',PENDING,'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
    audio={k:check_audio(k) for k in [AUDIO,PENDING]}
    save_json('sound',audio)
    for name,filt in [('wave','showwavespic=s=1500x300:split_channels=1:colors=0xfeaa69|0x7accf0'),('spectrum','showspectrumpic=s=1400x540:scale=log:fscale=log')]:
        sp.run(FF+['-i',PENDING,'-filter_complex','[0:a]'+filt+'[v]','-map','[v]','-frames:v','1','out/qa/'+name+'.png'],check=True)
    assert audit.run(PENDING)==0
    print('Audio',audio,flush=True)
def review():
    d=QA/'delivery';d.mkdir(exist_ok=True)
    frames=list(range(60,1081,120))+[1,1066,1080]+[f+j for f in range(120,1080,120) for j in (0,1)]
    for f in frames:
        sp.run(FF+['-ss',str((f-1)/24),'-i',PENDING,'-frames:v','1',str(d/('frame_%04d.png'%f))],check=True)
    sheet('qa/delivery',frames[:9],'nine',576)
    sheet('qa/delivery',frames[12:],'boundaries',384,4)
    sheet('qa/delivery',frames[9:12],'limits',480)
    save_json('delivery',{'sha256':hashlib.sha256(Path(PENDING).read_bytes()).hexdigest(),'source':json.loads((QA/'freeze.json').read_text())['revision']})
if __name__=='__main__':
    encode()
    verify()
    review()
    os.replace(PENDING,'out/final.mp4')
