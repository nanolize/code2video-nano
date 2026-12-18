"""Rebuild supplemental QA sheets, motion evidence, and native-pixel comparisons."""
from pathlib import Path
import json,sys,subprocess as sp,math
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,'src')
from sheet import sheet
from timing import *

QA=Path('out/qa')
def comparison(focus):
    target=QA/'details'
    target.mkdir(exist_ok=True)
    for name,variants in focus.items():
        crops=Image.new('RGB',(1440,2*(324+26)),(10,14,22))
        for i,(f,x,y) in enumerate(variants):
            for j,folder in enumerate(['benchmark','frames']):
                p=Path('out')/folder/('frame_%04d.png'%f)
                if not p.exists():continue
                with Image.open(p) as source:
                    crops.paste(source.crop((x,y,x+480,y+324)),(i*480,j*350))
                ImageDraw.Draw(crops).text((i*480+9,j*350+330),'%04d   %s'%(f,folder),fill=(208,211,226))
        crops.save(target/(name+'.png'))
def filmstrip(start,end):
    with Image.new('RGB',(5*288,math.ceil((end-start+1)/5)*180),(11,18,23)) as out:
        for i,f in enumerate(range(start,end+1)):
            with Image.open(f'out/frames/frame_{f:04d}.png') as im:
                x,y=(i%5)*288,(i//5)*180
                out.paste(im.resize((288,162)),(x,y))
                ImageDraw.Draw(out).text((x+6,y+164),str(f),fill=(242,232,195))
        out.save(QA/f'strip_{start}.jpg',quality=94)
def motion_samples():
    for f,g in [(177,198),(249,278),(520,549),(564,588),(768,797),(960,989)]:
        filmstrip(f,g)
        sp.run(['ffmpeg','-v','error','-y','-framerate','24','-start_number',str(f),'-i','out/frames/frame_%04d.png','-frames:v',str(g-f+1),'-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-c:v','libx264','-preset','veryfast','-crf','14',str(QA/f'clip_{f}.mp4')],check=True)
def summarize():
    check={}
    for mode in ['source','decode']:
        d=json.loads((QA/(mode+'.json')).read_text())
        a=d['frames'];n=len(a)
        assert n==FRAME_END and not d['bad']
        pairs=d['coverage']
        report={'min_mean_before_fade':min(x['mean'] for x in a[:1066]),'max_mean':max(x['mean'] for x in a),
            'min_intra_mad':min(x['mad'] for x in pairs[:9]),
            'min_inter_mad':min(x['mad'] for x in pairs[9:]),
            'flags':list(d['flags']),'anomalies':d['bad'],'repeats':d['duplicates'],'freezes':d['freezes']}
        if mode=='decode':
            report['max_mae']=max(r['source_mae'] for r in a)
            report['mean_mae']=float(np.mean([r['source_mae'] for r in a]))
        check[mode]=report
    check['audio']=json.loads((QA/'sound.json').read_text())
    check['sha256']=json.loads((QA/'delivery.json').read_text())['sha256']
    (QA/'summary.json').write_text(json.dumps(check,indent=2))
focus={
'berth':[(1,0,430),(35,590,285),(69,915,340)],
'clamp':[(154,963,218),(188,1022,342),(222,1145,390)],
'gallery':[(154,580,0),(171,610,70),(188,640,258)],
'launch':[(256,758,746),(273,750,707),(307,824,646)],
'propulsion':[(341,742,691),(358,750,649),(392,822,418)],
'tether':[(426,861,0),(783,730,78),(902,580,129)],
'cumulus':[(494,1312,0),(528,721,328),(579,655,255)],
'weather':[(613,112,623),(664,101,382),(715,60,418)],
'orbital':[(783,1270,330),(800,1362,477),(1055,674,653)],
'station':[(902,282,134),(936,613,110),(970,581,300)]}
if __name__=='__main__':
    comparison(focus)
    if Path('out/frames/frame_1080.png').exists():
        sheet('frames',[1,60,120,121,180,240,241,300,360,361,420,480,481,540,600,601,660,720,721,780,840,841,900,960,961,1020,1066],'stages',384)
        (Path('out/frames')/'stages.jpg').replace(QA/'stages.jpg')
        motion_samples()
    if Path('out/final.mp4').exists() and (QA/'delivery.json').exists():summarize()
