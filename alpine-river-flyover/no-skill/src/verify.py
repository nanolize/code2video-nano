"""Decode the whole cut, find black or identical frames, check the container and times."""
import numpy as np
from fractions import Fraction
import subprocess, json, os, sys
def scan(path):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-print_format','json','-show_format','-show_streams',path]))
    video=next(v for v in data['streams'] if v['codec_type']=='video')
    fps=video['r_frame_rate']
    num,den=map(int,fps.split('/'))
    rate=num/den
    w,h=video['width'],video['height']
    audio=[v for v in data['streams'] if v['codec_type']=='audio']
    n=int(video['nb_frames'])
    size=os.stat(path).st_size
    print(path,'dimensions',w,h,'rate',fps,'frames',n,'size',size,'bytes',video['codec_name'],video['pix_fmt'])
    print('video duration',video['duration'],'seconds')
    if audio:print('audio',[(a['codec_name'],a['sample_rate'],a['channels'],a['duration']) for a in audio])
    assert n==60*rate and video['codec_name']=='h264' and video['pix_fmt']=='yuv420p'
    # B-frames are stored in decode order, so test the sorted presentation times.
    packets=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','packet=pts,duration','-of','json',path]))['packets']
    tick=1/(Fraction(fps)*Fraction(video['time_base']))
    assert tick.denominator==1 and len(packets)==n
    assert sorted(int(p['pts']) for p in packets)==list(range(0,n*int(tick),int(tick)))
    assert all(int(p['duration'])==tick for p in packets)
    print('All presentation times continuous, frame duration',int(tick),'ticks at',video['time_base'])
    if os.path.basename(path).startswith('final'):
        assert audio and audio[0]['codec_name']=='aac' and abs(float(audio[0]['duration'])-60)<.05
        assert audio[0]['sample_rate']=='48000' and audio[0]['channels']==2
        assert all(video[v]=='bt709' for v in ('color_space','color_transfer','color_primaries'))
        if 'web' in path:assert size<=14000000 and (w,h,rate)==(1920,1080,30)
        else:assert (w,h,rate)==(2560,1440,60)
    with open(path,'rb') as f:head=f.read(1024*1024)
    assert 0<head.find(b'moov')<head.find(b'mdat')
    raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','5','-i',path,'-an','-filter_threads','2','-vf','scale=160:90:flags=area,format=gray','-threads','1','-f','rawvideo','-'])
    frames=np.frombuffer(raw,'uint8').reshape(-1,90*160)
    assert len(frames)==n
    y=np.mean(frames,axis=1)
    motion=np.empty(n)
    motion[0]=0
    for j in range(1,n):
        motion[j]=np.abs(frames[j].astype(np.int16)-frames[j-1]).mean()
    allowed=slice(int(rate*1.3),int(rate*58.12))
    print('Interior brightness range (8-bit)',np.round([y[allowed].min(),y[allowed].max()],2))
    print('Frame MAD, 0/1/50/95/99/100 percentiles',np.round(np.percentile(motion[allowed],[0,1,50,95,99,100]),3))
    print('Top motion times (s)',np.round(np.argsort(-motion)[:10]/rate,3))
    print('Exact repeats at 160x90:',(motion[allowed]==0.).sum())
    print('Mean by second',np.round(y.reshape(60,int(rate)).mean(axis=1),1))
    np.savetxt('work/scan_'+os.path.basename(path)+'.csv',np.stack((np.arange(n)/rate,y,motion),axis=1),delimiter=',',fmt='%.5f',header='t,gray,diff')
    assert y[allowed].min()>7 and y[0]<4 and y[-1]<4
    if rate>=30:
        assert motion[allowed].min()>0 and motion[allowed].max()<12*60/rate
if __name__=='__main__':
    for name in sys.argv[1:]:scan(name)
