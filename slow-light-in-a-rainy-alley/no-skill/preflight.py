"""Decode the finished file and fail on delivery, continuity or level errors."""
import sys, subprocess as sp, json, re, hashlib
from pathlib import Path
import numpy as np
from PIL import Image

def require(test,message):
    if not test:
        raise RuntimeError(message)

def audio(filename):
    cmd=['ffmpeg','-hide_banner','-nostats','-i',filename,'-vn']
    result=sp.run([*cmd,'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],capture_output=True,check=True,text=True)
    report=result.stderr.split('Summary:')[-1]
    integrated=float(re.search(r'I:\s*([-.\d]+)',report)[1])
    peak=float(re.search(r'Peak:\s*([-.\d]+)',report)[1])
    pcm=np.frombuffer(sp.check_output([*cmd,'-loglevel','error','-f','f32le','-']),dtype='<f4').reshape(-1,2)
    require(len(pcm)>=48000*45,'audio too short')
    pcm=pcm[:48000*45]
    clip=float(np.mean(np.abs(pcm)>=1))
    # Prefix sums check every sliding 5 s window, including windows between seconds.
    total=np.concatenate(([0.],np.cumsum(np.mean(pcm*pcm,axis=1),dtype=np.float64)))
    n=5*48000
    level=10*np.log10(np.maximum((total[n:]-total[:-n])/n,1e-12))
    quiet=float(np.min(level))
    require(quiet>-54,'silent 5s window')
    require(peak<=-1 and clip<.01,'audio peak/clipping')
    require(abs(integrated+16.)<=1.,'off-target audio loudness')
    return dict(LUFS=integrated,dBTP=peak,clipped_fraction=clip,minimum_5s_RMS_dBFS=round(quiet,3),
        RMS_dBFS_per_segment=level[::n].round(2).tolist())

def test(filename):
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',filename]))
    v,a=probe['streams']
    for stream,checks in [(v,dict(codec_name='h264',width=1920,height=1080,profile='High',pix_fmt='yuv420p',
                                r_frame_rate='24/1',avg_frame_rate='24/1',nb_frames='1080',color_space='bt709',color_transfer='bt709',color_primaries='bt709')),
                          (a,dict(codec_name='aac',channel_layout='stereo',sample_rate='48000',channels=2))]:
        for k,value in checks.items():
            require(stream[k]==value,k+' is '+str(stream[k]))
        require(float(stream['duration'])==45.,'stream duration')
        require(float(stream['start_time'])==0.,'start time')
    require(175000<int(a['bit_rate'])<210000,'AAC rate')
    require(float(probe['format']['duration'])==45.,'container duration')
    with open(filename,'rb') as src:
        head=src.read(1024*1024)
        require(0<head.find(b'moov')<head.find(b'mdat'),'moov placement')
    Path('work/probe.json').write_text(json.dumps(probe,indent=2))
    info=dict(resolution='1920x1080',video='H.264 High, BT.709, 4:2:0',fps=24,duration=45.,audio=audio(filename))
    cmd=['ffmpeg','-v','error','-i',filename,'-an','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','yuv420p','-']
    proc=sp.Popen(cmd,stdout=sp.PIPE)
    means=[];sigma=[];delta=[];hashes=set()
    picks=[0,48,60,81,142,200,259,359,432,455,470,522,617,681,746,806,842,887,936,993,1063,1070,1076,1079]
    frames=[]
    prior=None
    while True:
        chunk=proc.stdout.read(1920*1080*3//2)
        if not chunk:break
        frameid=len(means)
        h=hashlib.blake2s(chunk,digest_size=16).digest()
        require(h not in hashes,'exact duplicate at frame %d'%frameid)
        hashes.add(h)
        y=np.frombuffer(chunk,np.uint8,count=1920*1080).reshape(1080,1920)
        # Convert limited-range black to zero before measuring.
        avg=(float(y.mean())-16.)*255/219
        means.append(avg)
        # Average adjacent samples to distinguish large-scale flashes from thin railings in motion.
        small=y[::4,::4].astype(np.float32)+y[2::4,::4]+y[::4,2::4]+y[2::4,2::4]
        small*=.25
        sigma.append(float(small.std()))
        require(avg>=2.5 and sigma[-1]>.63,'dark or blank at %d'%frameid)
        if prior is not None:
            delta.append(float(np.mean(np.abs(small-prior))))
            if frameid>1:
                # A pop differs substantially from both its neighbours, while those
                # neighbours agree. Continuous motion and monotone fades cancel out.
                two=float(np.mean(np.abs(small-before)))
                pop=(delta[-2]+delta[-1]-two)/2.
                require(pop<8.5,'single-frame pop at %d'% (frameid-1))
            before=prior
        prior=small
        if frameid in picks:
            raw=sp.check_output(['ffmpeg','-v','error','-f','rawvideo','-s','1920x1080','-pix_fmt','yuv420p','-i','-','-vf','scale=640:360:in_color_matrix=bt709:flags=lanczos','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],input=chunk)
            frames.append(Image.frombytes('RGB',(640,360),raw))
    require(proc.wait()==0 and len(means)==1080,'decode count or decoder error')
    diff=np.abs(np.diff(means))
    require(max(diff)<16,'luma jump at %d'%np.argmax(diff))
    require(max(delta)<21,'abrupt cut at %d'%np.argmax(delta))
    info.update(frames=len(means),unique_frames=len(hashes),min_luma=round(min(means),3),
                max_luma=round(max(means),3),max_luma_jump=round(float(max(diff)),3),max_frame_MAD=round(max(delta),3),
                contact_frames=picks)
    for i in range(3):
        sheet=Image.new('RGB',(1280,1440))
        for k,img in enumerate(frames[i*8:i*8+8]):
            sheet.paste(img,(640*(k%2),360*(k//2)))
        sheet.save('work/qa%d.png'%i)
    np.savetxt('work/luma.csv',np.column_stack((means,sigma,[0,*delta])),fmt='%.5f',delimiter=',',header='mean,sd,mad')
    print(json.dumps(info,indent=2))
    Path('work/verified.json').write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    test(sys.argv[1])
