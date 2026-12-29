const $=id=>document.getElementById(id),[tracks,orders,rows,plans,token]=await (await fetch('/config')).json()
const meta=Object.fromEntries(rows.map(r=>[r[0],r])), title=k=>tracks[orders.indexOf(k)],jp=k=>meta[k][1]
let t='Lucidity',keys=['monet'],files={},frame=100,zoom=false,timer,busy=false,compare=false
const url=(k,file,track=t)=>'/image/'+track+'/'+k+'/'+file
const steps=k=>[...plans[k],'lettering','preview'],labels=k=>[...meta[k][6].split(' '),'曲名','完成']
const index=k=>Math.round(frame*(steps(k).length-1)/100)
const ready=k=>files[t]?.[k]
const show=html=>{$('body').innerHTML=html;$('dialog').showModal()}
const stop=()=>{clearInterval(timer);timer=null;$('play').textContent='▶'}
const reset=()=>{stop();if(!busy)$('status').textContent='';zoom=false;compare=false;frame=100;draw()}
$('track').innerHTML=tracks.map((x,i)=>'<option value="'+x+'">'+String(i+1).padStart(2,'0')+'　'+x+'</option>').join('')
$('track').value=t
$('track').onchange=e=>{t=e.target.value;keys=[orders[tracks.indexOf(t)]];reset()}
function draw(){
 $('list').innerHTML=''
 for(const [k,n] of rows){
 let el=document.createElement('label');el.className='artist'+(keys.includes(k)?' chosen':'')
 let sample=files[title(k)]?.[k]?title(k):tracks.find(x=>files[x]?.[k])
 el.innerHTML=(sample?'<img alt="" src="'+url(k,'Window.png',sample)+'">':'')+'<b>'+n+'<small>'+k+'</small></b><span class="grow"></span><input type=checkbox '+(keys.includes(k)?'checked':'')+'>'
 el.querySelector('input').onchange=e=>{keys=e.target.checked?[...keys,k]:keys.filter(v=>v!==k);reset()}
 $('list').append(el)
 }
 $('all').textContent=keys.length?'選択解除':'全選択'
 $('run').disabled=busy||!keys.length
 $('run').textContent=busy?'描画中…':'描画する　'+keys.length
 $('compare').disabled=keys.length<2||busy
 $('compare').textContent=compare?'単独表示':'◫　比較'
 $('track').disabled=busy;$('all').disabled=busy
 document.querySelectorAll('.artist input').forEach(e=>e.disabled=busy)
 render()
}
function render(){
 const k=keys.at(-1),valid=k&&ready(k)
 $('exportBtn').disabled=!keys.some(ready);$('info').disabled=!k
 $('zoom').disabled=!valid;$('play').disabled=!valid
 $('name').textContent=!k?'ハーネスを選択':compare?keys.length+' 作品を比較':jp(k)+'　/　'+t
 $('canvas').replaceChildren();$('timeline').replaceChildren()
 $('zoom').textContent=zoom?'全体表示':'窓を拡大'
 $('step').textContent=$('counter').textContent=''
 if(!k)return
 $('canvas').style.gridTemplateColumns='repeat('+(compare?Math.min(keys.length,3):1)+',minmax(0,1fr))'
 for(let id of compare?keys:[k]){
 const fig=document.createElement('figure')
 if(ready(id)){
 const pic=new Image();pic.src=url(id,zoom?'Window.png':steps(id)[index(id)]+'.png')
 pic.alt=jp(id);pic.onclick=()=>show('<img class="big" src="'+(frame===100&&!zoom?url(id,t+'.jpg'):pic.src)+'">')
 fig.append(pic)
 }else{
 const sample=tracks.find(x=>files[x]?.[id])
 if(sample){let img=new Image();img.src=url(id,'preview.png',sample);fig.append(img)}
 let note=document.createElement('figcaption');note.textContent=(sample?'見本 '+sample+'　·　':'')+t+' は未描画';fig.append(note)
 }
 if(compare){let c=document.createElement('figcaption');c.textContent=jp(id)+'　'+labels(id)[index(id)];fig.append(c)}
 $('canvas').append(fig)
 }
 if(!valid)return
 const a=steps(k),j=index(k)
 $('step').textContent=zoom?'完成画の部分拡大':labels(k)[j]
 $('counter').textContent=(j+1)+' / '+a.length
 a.forEach((s,i)=>{let b=document.createElement('button');b.title=labels(k)[i];b.className=i===j?'active':'';b.innerHTML='<img alt="'+labels(k)[i]+'" src="'+url(k,s+'.png')+'">';b.onclick=()=>{stop();zoom=false;frame=100*i/(a.length-1);render()};$('timeline').append(b)})
}
$('zoom').onclick=()=>{stop();frame=100;zoom=!zoom;render()}
$('all').onclick=()=>{keys=keys.length?[]:rows.map(r=>r[0]);reset()}
$('play').onclick=()=>{if(timer)return stop();zoom=false;frame=0;render();$('play').textContent='Ⅱ';let n=Math.max(...(compare?keys:[keys.at(-1)]).map(k=>steps(k).length))-1,i=0;timer=setInterval(()=>{frame=100*++i/n;render();if(i>=n)stop()},850)}
$('info').onclick=()=>{const [,n,u,src,h,a,s]=meta[keys.at(-1)];show('<h2>'+n+'</h2><p>'+s.split(' ').join(' → ')+'</p><p>'+h+'</p><p>'+a+'</p><a target="_blank" rel="noopener" href="'+u+'">'+src+' ↗</a>')}
$('exportBtn').onclick=()=>show('<h2>'+t+'　書き出し</h2>'+keys.filter(ready).map(k=>'<div>'+jp(k)+[t+'.png',t+'.jpg',...(ready(k)===2?['Peruse.mp4']:[])].map(f=>'<a href="/download/'+t+'/'+k+'/'+f+'">'+f.split('.')[1].toUpperCase()+' ↓</a>').join('')+(ready(k)===2?'<video controls src="'+url(k,'Peruse.mp4')+'"></video>':'')+'</div>').join(''))
async function poll(){
 const s=await(await fetch('/status')).json()
 files=s.files;busy=s.busy;$('status').textContent=busy?s.progress:s.error
 if(busy)setTimeout(poll,1000)
 else{compare=keys.length>1&&keys.every(ready);draw()}
}
async function run(){
 if(busy)return
 stop();zoom=false;frame=100;busy=true;draw()
 try{
 let res=await fetch('/render',{method:'POST',headers:{'X-Studio':token},body:JSON.stringify([t,keys,$('film').checked])})
 if(!res.ok)throw Error()
 await poll()
 }catch{busy=false;draw();$('status').textContent='接続を確認して再読み込みしてください'}
}
$('compare').onclick=()=>{if(!compare&&!keys.every(ready)){compare=true;draw();$('status').textContent='描画すると同じ曲名で比較できます';return}compare=!compare;draw()}
$('run').onclick=run
await poll();draw()
