'use strict';
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const label=s=>esc(s.replaceAll('_',' / ')),pct=x=>(100*x).toFixed(1)+'%';
let files=[],url,examples=[],historyRows=[],current=null,parentID=null,busy=false;
function message(s=''){$('error').hidden=!s;$('error').textContent=s}
async function api(path,opts){
 const r=await fetch('/api/v1/'+path,opts);
 const body=await r.json();
 if(!r.ok)throw Error(body.error||'Request failed');
 return body
}
function panel(id){
 document.querySelectorAll('.panel').forEach(p=>p.hidden=p.id!==id);
 document.querySelectorAll('.tab').forEach(t=>t.classList.toggle('active',t.dataset.panel===id));
 message();
 if(id==='history')refresh().catch(e=>message(e.message));
 window.scrollTo(0,0)
}
document.querySelectorAll('.tab').forEach(t=>t.onclick=()=>panel(t.dataset.panel));
function preview(){
 if(url)URL.revokeObjectURL(url);
 const i=+$('slider').value;
 if(!files.length){$('image').removeAttribute('src');return}
 url=URL.createObjectURL(files[i]);$('image').src=url;
 $('filename').textContent=(i+1)+' / '+files.length+' · '+files[i].name
}
function select(list){
 if(busy)return;
 message();
 files=Array.from(list).sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}));
 if(files.length>48||files.reduce((s,f)=>s+f.size,0)>32*1024*1024){
   message('Select at most 48 frames and 32 MiB total.');files=[]
 }
 $('files').value='';$('slider').max=Math.max(0,files.length-1);$('slider').value=0;
 $('slider').hidden=files.length<2;$('preview').hidden=!files.length;
 $('run').disabled=!files.length;
 $('run').textContent=files.length?'Analyze '+files.length+' frame'+(files.length===1?'':'s')+' →':'Analyze contact →';
 preview();
 if(list.length){
   $('output').innerHTML='<section><h2>Awaiting analysis</h2><p>Check the frames on the left, then analyze the contact.</p></section>';
 }
}
$('slider').oninput=preview;
$('drop').onclick=()=>$('files').click();
$('files').onchange=e=>select([...e.target.files]);
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('over')};
$('drop').ondragleave=()=>$('drop').classList.remove('over');
$('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('over');select(e.dataTransfer.files)};
function reset(){
 if(busy)return;
 current=null;parentID=null;$('fusionBox').hidden=true;$('fusion').value='separate';$('xy').value='';select([]);$('name').value='';
 $('repeatNote').textContent='Images stay on this device. The server keeps only the latest 50 results in memory.';
 $('output').innerHTML='<section><h2>Ready for a new contact</h2><p>Choose tactile frames or open a recorded example.</p></section>';
}
$('clear').onclick=reset;
function show(r,example=null){
 current=r;
 const order=Object.entries(r.scores).sort((a,b)=>b[1]-a[1]);
 const bars=order.map(([k,v],i)=>'<div class="bar '+(!i?'leader':'')+'"><span>'+label(k)+'</span><div class="track"><i style="width:'+100*v+'%"></i></div><b>'+pct(v)+'</b></div>').join('');
 const points=r.frames.map(f=>'<i class="'+(f.issue?'fail':'')+'" style="height:'+100*f.score+'%" title="Frame '+f.index+' · '+label(f.candidate)+' '+pct(f.score)+'"></i>').join('');
 const frameRows=r.frames.map(f=>'<tr><td>'+f.index+'</td><td>'+label(f.candidate)+'</td><td>'+pct(f.score)+'</td><td>'+esc(f.issue||'Pass')+'</td><td>'+f.width+' × '+f.height+'</td></tr>').join('');
 const parent=historyRows.find(x=>x.id===r.parent);
 const result=example?'Saved example · '+esc(example.key):esc(r.sample);
 const fact=example?'<div class="truth">Recorded label: <b>'+label(example.truth)+'</b> · '+(!r.prediction?'Withheld':r.prediction===example.truth?'Matched':'Incorrect prediction')+'</div>':'';
 const comparison=parent?'<div class="truth">Previous contact: '+label(parent.prediction||parent.action)+' · '+pct(parent.score)+'.</div>':'';
 const actions=example?'':'<div class="tools"><button id="again" class="primary">Add second contact</button><a class="button" href="/api/v1/contacts/'+r.id+'/report">HTML report</a><a class="button" href="/api/v1/contacts/'+r.id+'/json">JSON</a></div>';
 $('output').innerHTML='<section><div class="row"><span class="eyebrow">'+result+'</span><span class="pill '+r.action+'">'+r.action+'</span></div><div class="answer">'+label(r.prediction||'Label withheld')+'</div><p>'+esc(r.reason)+'</p>'+fact+comparison+
 (r.fusion?'<div class="truth">Pair decision · '+label(r.fusion.answer||'Withheld')+' · '+esc(r.fusion.decision===r.fusion.reason?r.fusion.reason:r.fusion.decision+' · '+r.fusion.reason)+'<br>Mean proposal · '+label(r.fusion.proposal)+'</div>':'')+
 (r.policy?'<p>Estimated correction minus harm: '+r.policy.value.toFixed(3)+' · conservative estimate: '+r.policy.lower.toFixed(3)+'</p>':'')+
 (r.nearest?'<p>Nearest candidate · '+esc(r.nearest.join(', '))+'</p>':'')+
 '<div class="metrics"><div><small>Top score</small><b>'+pct(r.score)+'</b></div><div><small>Top gap</small><b>'+pct(r.gap)+'</b></div><div><small>Quality pass</small><b>'+(r.count-r.failed)+' / '+r.count+'</b></div></div>'+
 (r.count===1?'<div class="notice">Single frame. The acceptance threshold was set on sequences.</div>':'')+
 (r.unique<r.count?'<div class="notice">Repeated image bytes detected. Repetition does not add independent evidence.</div>':'')+
 '<small>Threshold '+pct(r.threshold)+' · '+esc(r.model)+'</small>'+actions+'</section>'+
 '<section><h2>Material scores</h2><p>Contact model output. A high score can still be wrong.</p>'+bars+'</section>'+
 '<section><div class="row"><h2>Frame evidence</h2><small>'+r.count+' frames</small></div><div class="strip">'+points+'</div><p>24px CPU diagnostics for each frame. Orange marks failed quality checks.</p><details><summary>Inspect frames</summary><div class="scroll"><table><tr><th>#</th><th>Candidate</th><th>Score</th><th>Quality</th><th>Pixels</th></tr>'+frameRows+'</table></div></details></section>';
 if(!example){
  $('again').textContent=r.parent?'Add another contact':'Add second contact';
  $('again').onclick=()=>{
   if(busy)return;reset();parentID=r.id;$('engine').value=r.model;$('engine').onchange();$('fusionBox').hidden=!r.policy||!!r.parent;$('name').value=r.sample;
   $('repeatNote').textContent='Linked to '+r.sample+'. Use a new press of the same item. Select a pair decision below if available.';
   $('output').innerHTML='<section><h2>Previous contact</h2><p>'+label(r.prediction||r.action)+' · '+pct(r.score)+'</p></section>';$('drop').focus()
  }
 }
}
function encode(file){
 return new Promise((resolve,reject)=>{
  const reader=new FileReader();
  reader.onload=()=>resolve(reader.result.split(',')[1]);
  reader.onerror=()=>reject(Error('Could not read the selected file.'));
  reader.readAsDataURL(file)
 })
}
async function refresh(){
 $('ranking').textContent='';historyRows=await api('contacts');$('size').textContent=historyRows.length;
 $('runs').innerHTML=historyRows.length?'':'No contacts yet. Analyze an image in Inspect.';
 for(const r of historyRows){
  const b=document.createElement('button');b.className='row';
  b.innerHTML='<span>'+esc(r.sample)+' · '+label(r.prediction||'Withheld')+'<br><small>'+new Date(r.time).toLocaleString()+' · '+r.count+' frames</small></span><span class="pill '+r.action+'">'+r.action+'</span>';
  b.onclick=()=>{if(!busy){reset();panel('inspect');show(r)}};$('runs').append(b)
 }
}
$('erase').onclick=async()=>{
 if(busy||!historyRows.length||!confirm('Clear all session reports? Download any you need first.'))return;
 try{await api('contacts',{method:'DELETE'});reset();await refresh()}catch(e){message(e.message)}
};
$('run').onclick=async()=>{
 if(!files.length||busy)return;
 busy=true;message();$('run').disabled=true;$('run').textContent='Analyzing…';
 try{
  const sample=$('name').value.trim()||'Contact '+new Date().toISOString().slice(11,19);
  const frames=await Promise.all(files.map(encode));
  const r=await api('contacts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sample,frames,parent:parentID,model:$('engine').value,fusion:$('fusion').value,locations:$('xy').value?JSON.parse($('xy').value):undefined})});
  show(r);await refresh();if(window.innerWidth<800)$('output').scrollIntoView()
 }catch(e){message(e.message)}finally{busy=false;$('run').disabled=false;$('run').textContent='Analyze again'}
};
async function init(){
 const reg=await api('models');
 for(const m of reg.models.filter(x=>!x.state.includes('Historical')))$('engine').add(new Option(m.name+(m.id==='ensemble'?' · best validation accuracy':m.id==='hard'?' · validation pick':''),m.id));
 $('engine').value=reg.active;
 $('engine').onchange=()=>{
  const model=$('engine').value;
  $('hint').textContent=['hard','metric','balanced','sparsh','ensemble'].includes(model)?'Requires a sequence from one press. For one frame choose a CNN, texture or the CPU baseline.':'One frame or one press. Thresholds were fitted on sequences.';
  $('planning').hidden=model===reg.models[0].id;$('ranking').textContent=''
 };
 $('engine').onchange();
 $('plan').onclick=async()=>{
  try{
   const q=new URLSearchParams({model:$('engine').value,method:$('method').value,budget:$('budget').value,fee:$('fee').value});
   const rows=await api('plan?'+q);
   $('ranking').innerHTML=rows.map(r=>'<p>'+esc(historyRows.find(a=>a.id===r.anchor)?.sample||r.anchor)+' · '+(r.request?'Request':'Skip')+' · value '+r.value.toFixed(3)+' · lower '+r.lower.toFixed(3)+'</p>').join('')||'No eligible first contacts.'
  }catch(e){$('ranking').textContent=e.message}
 };
 $('status').textContent='●  Local · '+reg.version;
 $('registry').innerHTML=reg.models.map(m=>'<section><div class="row"><h2>'+esc(m.name)+'</h2><span class="pill">'+esc(m.state)+'</span></div><p>'+esc(m.summary)+'</p><p>'+esc(m.id)+'</p>'+(m.sha256?'<details><summary>Model checksum</summary>'+esc(m.sha256)+'</details>':'')+
 '<div class="scroll"><table><tr><th>Evaluation</th><th>Unit</th><th>Correct</th><th>Accuracy</th></tr>'+m.evaluations.map(e=>'<tr><td>'+esc(e.name)+'</td><td>'+esc(e.unit)+'</td><td>'+e.correct+' / '+e.total+'</td><td>'+pct(e.correct/e.total)+'</td></tr>').join('')+'</table></div><p>'+esc(m.limit)+'</p></section>').join('');
 await refresh();examples=await api('examples');
 for(const item of examples){
  const btn=document.createElement('button');btn.textContent=item.title+' →';btn.onclick=()=>{if(!busy){reset();show(item.result,item)}};$('examples').append(btn)
 }
 if(!files.length&&!current&&!$('name').value)show(examples[0].result,examples[0])
}
init().catch(e=>message(e.message));
