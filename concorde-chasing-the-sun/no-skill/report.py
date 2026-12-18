"""Generate an offline, frame-addressable screening report next to the movie."""
from review import *
def report():
 def read(k):return json.loads((A/(k+'.json')).read_text())
 source,video,sound=map(read,['source_summary','decode','audio'])
 m=sound['AAC']
 segments=read('segments')
 flags=read('flags')
 anchors=[1,80,167,168,194,222,250,266,333,334,415,444,480,499,500,535,550,556,562,580,651,666,667,675,709,775,887,888,990,997,998,1060,1109,1110,1150,1190,1274,1275,1330,1360,1390,1429,1440,1441,1442,1500,1580,1663,1718,1719,1776,1805,1811,1812,1829,1830,1850,1940,1995,1996,2030,2080,2106,2130,2272,2273,2390,2500,2501,2520]
 labels=['拉斯帕尔马斯','观测准备','四台发动机','针尖','突破音障','会合','慢动作','最后一珠','七十四分钟','本影之内','生光','远航']
 body=f'''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>协和逐日 · 放映检查</title>
<style>
*{{box-sizing:border-box}}body{{margin:auto;max-width:1240px;background:#111621;color:#e5e8ef;font:16px/1.65 system-ui;padding:4vw}}h1{{font-weight:500;letter-spacing:.11em}}h2{{font-size:19px;margin-top:38px}}small,code{{color:#ffc57d}}video,#pic{{width:100%;aspect-ratio:16/9;background:#080a0e}}a{{color:#9fc5ee}}input{{width:100%;accent-color:#ffb060}}button{{background:#202b3b;border:1px solid #374156;color:white;cursor:pointer;padding:6px 11px;margin:2px;border-radius:4px}}button:hover{{border-color:#ffc57d}}.bar{{display:flex;gap:20px;flex-wrap:wrap}}.bar div{{flex:1;min-width:145px;background:#192230;padding:14px 17px}}strong{{display:block;font-size:23px;font-weight:500}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}td,th{{text-align:left;border-bottom:1px solid #303645;padding:6px}}th{{color:#a4b8d7}}details{{margin:20px 0}}summary{{cursor:pointer}}</style>
<small>F-WTSS &nbsp; / &nbsp; 30 VI 1973 &nbsp; / &nbsp; 001</small><h1>协和逐日</h1><video id="movie" src="final.mp4" controls preload="metadata"></video>
<div class="bar"><div>原始帧去重<strong>{source['unique']} / 2520</strong></div><div>解码帧数<strong>{video['frames']}</strong></div><div>最大亮度 MAE<strong>{video['worst_MAE']:.3f}</strong></div><div>AAC 响度<strong>{m['lufs']} LUFS</strong></div><div>真峰值<strong>{m['true_dBTP']} dBTP</strong></div></div>
<h2>镜头定位</h2><p>点击镜头跳到相应的正片位置。原始帧保留最后 0.8 秒的未淡出画面。</p>'''
 for i,f in enumerate(starts):body+=f'<button onclick="jump({f})">{i+1:02d} · {labels[i]}</button>'
 body+='''<h2>未淡出原片</h2><img id="pic" alt="原始画面"><input id="pos" type="range" min="1" max="2520" oninput="show(+this.value)"><button onclick="show(+pos.value-1)">上帧</button><button onclick="show(+pos.value+1)">下帧</button> <code id="statusline"></code><details><summary>检查帧</summary>'''
 body+=''.join(f'<button onclick="show({f})">{f}</button>' for f in anchors)
 body+='</details><h2>九段检查</h2><table><tr><th>区间</th><th>平均亮度</th><th>平均帧差</th><th>中心相隔 30 帧的差值</th></tr>'
 for v in segments[:9]:body+=f"""<tr><td><button onclick="jump({v['center']})">{v['start']}–{v['end']}</button></td><td>{v['mean']:.2f}</td><td>{v['mean_delta']:.3f}</td><td>{v['MAE30']:.2f}</td></tr>"""
 body+=f'</table><details><summary>需检查的时间变化 · {len(flags)} 帧</summary>'
 for d in flags:body+=f"""<button onclick="show({d['frame']})">{d['frame']} {d['flags']}</button>"""
 body+='</details><p>'
 for k in ('frames.csv','temporal.csv','cuts.json','source_summary.json','audio.json','decode.json','encode.json','decoded_frames.csv'):
  body+=f'<a href="audit/{k}">{k}</a> &nbsp; '
 body+='''</p><script>
const pos=document.querySelector('#pos'),movie=document.querySelector('#movie');
function show(f){f=Math.max(1,Math.min(2520,f));pos.value=f;document.querySelector('#pic').src='frames/frame_'+String(f).padStart(4,'0')+'.png';document.querySelector('#statusline').textContent='f'+f+'   /   '+((f-1)/24).toFixed(4)+' s   /   '+((f-1)*2000)+' samples'}
function jump(f){movie.pause();movie.currentTime=(f-1)/24;show(f)}
show(1442)
</script></html>'''
 Path('out/review.html').write_text(body)
if __name__=='__main__':report()
