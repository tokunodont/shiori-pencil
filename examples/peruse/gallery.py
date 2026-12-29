from pathlib import Path
import json, base64, io
from PIL import Image
from shiori_pencil import ARTISTS
import sys

p = Path(sys.argv[1] if len(sys.argv) > 1 else "renders")


def img(file, width):
    im = Image.open(file)
    out = io.BytesIO()
    im.thumbnail((width, 1900))
    im.save(out, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


data = json.loads(Path(__file__).with_name("sources.json").read_text())
for row in data:
    k = row[0]
    d = p / k
    steps = json.loads((d / "steps.json").read_text())
    assert steps == ARTISTS[k] + ["lettering", "review"]
    assert len(row[-1].split()) == len(steps) - 2
    assert Image.open(d / "Peruse.png").size == (2560, 2560)
    row.extend(
        [
            img(d / "preview.png", 800),
            img(d / "Window.png", 450),
            [img(d / (n + ".png"), 480) for n in steps[:-1]],
        ]
    )
html = """<!doctype html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>PERUSE / 制作過程の比較</title>
<style>
body{background:#f6f4ef;color:#1e303b;margin:3.2vw;font:14px/1.65 system-ui}h1{letter-spacing:.12em;font-size:36px;margin:0}header,nav,section{display:flex;align-items:center;gap:14px;flex-wrap:wrap}header{justify-content:space-between;border-bottom:1px solid;padding-bottom:10px}small{letter-spacing:.12em}nav{margin:18px 0}button{background:none;color:inherit;border:1px solid #b3b4b0;border-radius:5px;padding:7px 12px;font:inherit;cursor:pointer}button.on{background:#213642;color:white}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,max(210px,17vw)),1fr));gap:1.5vw}article{min-width:0}img{display:block;width:100%;max-height:67vh;object-fit:contain;cursor:zoom-in}h2{font-size:15px}b,a{color:#99502e}summary,label{cursor:pointer}input{accent-color:#99502e}details{padding:8px 0;border-top:1px solid #b3b4b0}dialog{background:#faf9f5;border:none;max-width:90vw}dialog img{max-height:87vh;cursor:zoom-out}dialog::backdrop{background:#13242cee}footer{margin-top:30px}
</style><header><h1>PERUSE</h1><small>SHIORI PENCIL　 /　 10 STUDIES</small></header><nav id="checks"></nav><section><button class=on>完成画</button><button>窓の拡大</button><button>工程を比較</button><input type=range min=0 max=100 value=0 hidden><button id=play hidden>自動再生</button></section><p id=note></p><main></main><dialog onclick="this.close()"><img alt="拡大表示"></dialog><footer>各作例の技法をPERUSEに翻案。配色と筆触も変えています。画像をクリックすると拡大できます。</footer>
<script>const data=DATA;
const $=s=>document.querySelector(s),nav=$('nav'),main=$('main'),slider=$('[type=range]'),play=$('#play'),buttons=[...document.querySelectorAll('section button')].slice(0,3);
nav.innerHTML=data.map((r,i)=>'<label><input type=checkbox checked>'+r[1]+'</label>').join('')+'<button>全選択</button><button>解除</button>';
let mode=0,timer;const checks=[...nav.querySelectorAll('input')];
function stop(){clearInterval(timer);timer=null;play.textContent='自動再生'}
function render(){
 slider.hidden=play.hidden=mode!=2;
 $('#note').textContent=mode==2?'各工程を等間隔で表示しています。実際の制作時間とは異なります。':'';
 main.innerHTML='';
 data.forEach(([key,n,url,label,ev,ad,steps,full,crop,frames],i)=>{
 if(!checks[i].checked)return;
 let a=document.createElement('article'),j=Math.round(slider.value*(frames.length-1)/100);
 a.innerHTML='<h2><b>'+String(i+1).padStart(2,'0')+'</b>　'+n+'</h2><img alt="'+n+'"><p>'+(mode==2?(j+1)+' / '+frames.length+'　'+(steps.split(' ')[j]||'曲名'):'')+'</p><details><summary>描き順と出典</summary><p>'+steps.split(' ').join(' → ')+'</p><b>資料の記録</b><p>'+ev+'</p><b>今回の翻案</b><p>'+ad+'</p><a target="_blank" rel="noopener" href="'+url+'">'+label+'</a></details>';
 let img=a.querySelector('img');img.src=mode==0?full:mode==1?crop:frames[j];img.onclick=()=>{stop();$('dialog img').src=img.src;$('dialog').showModal()};main.append(a)
 });if(!main.children.length)main.textContent='画家を選んでください。'
}
buttons.forEach((b,i)=>b.onclick=()=>{stop();mode=i;buttons.forEach(x=>x.classList.toggle('on',x===b));render()});
nav.onchange=render;nav.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{checks.forEach(c=>c.checked=!i);render()});
slider.oninput=()=>{stop();render()};play.onclick=()=>{if(timer)return stop();slider.value=0;render();play.textContent='停止';timer=setInterval(()=>{slider.value=+slider.value+10;render();if(+slider.value==100)stop()},920)};render()
</script></html>"""
(p / "index.html").write_text(
    html.replace("DATA", json.dumps(data, ensure_ascii=False))
)
