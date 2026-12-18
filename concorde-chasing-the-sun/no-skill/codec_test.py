from review import *
import re
# Short production-resolution encode to validate matrix and decoded luma extraction.
folder=Path('out/review/native')
output='out/review/colour.mp4'
run(['ffmpeg','-nostdin','-y','-hide_banner','-loglevel','error','-xerror','-framerate','24','-pattern_type','glob','-i',str(folder/'frame_*.png'),'-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-preset','medium','-crf','14','-video_track_timescale','24000',output])
r=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-nostats','-xerror','-err_detect','explode','-i',output,'-map','0:v:0','-an','-vf','showinfo,extractplanes=y,scale=96:54:flags=area:in_range=full:out_range=full,format=gray','-fps_mode','passthrough','-f','rawvideo','-'],capture_output=True,check=True)
y=np.frombuffer(r.stdout,'u1').reshape(-1,54,96).astype('f')
for i,p in enumerate(sorted(folder.glob('frame_*.png'))):
 print(p.name,abs((y[i]-16)*(255/219)-thumbnail(luminosity(get(p)))).mean())
print([l for l in r.stderr.decode().splitlines() if 'plane_checksum' in l][-1])
