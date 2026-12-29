'use strict';
const $=id=>document.getElementById(id);
let token, info, book, records, providers, localKey, slot, previewURL;
let timer, queue=Promise.resolve(), dirty=0;
const statusText=s=>$('status').textContent=s;
const fail=e=>{statusText(e.message); if(e.message.length>28) alert(e.message);};
async function api(path,body,method=body?'POST':'GET',binary=false){
 const headers={'X-Trace-Web':'1'};
 if(token)headers.Authorization='Bearer '+token;
 if(body)headers['Content-Type']='application/json';
 const r=await fetch('/api/v1/'+path,{method,headers,body:body?JSON.stringify(body):undefined,cache:'no-store'});
 if(!r.ok){
   const reason=await r.json().catch(()=>({}));
   throw Error(reason.error?.message||'操作失敗，請確認連線');
 }
 return r.status===204?null:binary?r.blob():r.json();
}
function on(id,action){$(id).onclick=async()=>{try{await action();}catch(e){fail(e);}}}
function node(type,text){const e=document.createElement(type);e.textContent=text;return e;}
function button(text,handler){const b=node('button',text);b.onclick=async()=>{try{await handler();}catch(e){fail(e)}};return b}
function show(title){$('modalTitle').textContent=title;$('content').replaceChildren();$('modal').showModal();return $('content')}
function download(data,name){
 const a=node('a','');a.href=URL.createObjectURL(data);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function check(label,checked,handler){
 const l=node('label',''),box=node('input','');box.type='checkbox';box.checked=checked;
 box.onchange=()=>{handler(box.checked);changed()};l.append(box,document.createTextNode(' '+label));return l;
}
function changed(){$('consent').checked=false;dirty++;statusText('有未儲存變更');clearTimeout(timer);timer=setTimeout(save,750)}
async function stash(data){
 const iv=crypto.getRandomValues(new Uint8Array(12));
 const bytes=new TextEncoder().encode(JSON.stringify(data));
 const cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv},localKey,bytes);
 localStorage.setItem(slot,JSON.stringify([[...iv],[...new Uint8Array(cipher)]]));
}
function save(){
 clearTimeout(timer);
 queue=queue.then(async()=>{
  const stamp=dirty;
  if(!stamp)return;
  const snapshot=structuredClone(book);
  try{await stash(snapshot)}catch(e){if(!navigator.onLine)throw Error('裝置無法保存，請備份草稿')}
  if(!navigator.onLine){statusText('已離線加密暫存');return;}
  const r=await api('studio',snapshot,'PUT');
  book.revision=r.revision;
  if(stamp===dirty){dirty=0;localStorage.removeItem(slot);statusText('已儲存 · 第 '+r.revision+' 版')}
 }).catch(fail);
 return queue;
}
window.addEventListener('online',save);
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
const day=r=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Taipei'}).format(new Date(r.occurred_at));
const visible=()=>records.filter(r=>(!$('project').value||r.project_id===$('project').value)&&
 (!$('start').value||day(r)>=$('start').value)&&(!$('end').value||day(r)<=$('end').value));
function files(){
 $('count').textContent='已選 '+book.records.length+' 筆紀錄';
 book.assets=book.assets.filter(a=>info.files.some(f=>f.id===a.id&&book.records.includes(f.record_id)));
 $('assets').replaceChildren();
 for(const f of info.files.filter(f=>book.records.includes(f.record_id))){
  const r=records.find(r=>r.id===f.record_id);
  const saved=book.assets.find(a=>a.id===f.id);
  const l=check(r.title+' · '+f.mime.split('/')[1].slice(0,10)+' · '+Math.ceil(f.size/1024)+' KB',!!saved,v=>{
    if(v)book.assets.push({id:f.id,caption:r.title});else book.assets=book.assets.filter(a=>a.id!==f.id);
    files();
  });
  $('assets').append(l);
  if(saved){
   const input=node('input','');input.value=saved.caption;input.maxLength=250;input.setAttribute('aria-label','圖片或文件說明');
   input.oninput=()=>{saved.caption=input.value;changed()};$('assets').append(input);
   if(f.mime!=='audio/wav')$('assets').append(button('本機讀取文字',async()=>{
     const result=await api('evidence/'+f.id+'/text');
     const panel=show(result.method+' · 請核對辨識結果');
     const text=node('textarea','');text.rows=9;text.value=result.text;text.setAttribute('aria-label','附件文字');
     const picker=node('select','');picker.setAttribute('aria-label','加入章節');
     book.chapters.forEach((c,i)=>picker.add(new Option(c.heading,i)));
     if(f.mime==='image/jpeg')panel.append(button('校對後帶入 OCR 欄位',()=>{
       if(text.value.length>3000)throw Error('請先將文字縮短至 3000 字');
       $('ocrText').value=text.value;$('consent').checked=false;$('modal').close();$('ocrText').focus()
     }));
     panel.append(text,picker,button('確認加入章節',()=>{
       const dest=book.chapters[picker.value];
       if(!dest||dest.body.length+text.value.length>=12000)throw Error('請先建立章節或縮短文字');
       dest.body+='\n'+text.value;$('modal').close();sections();changed();
     }));
   }));
  }
 }
}
function sources(){
 $('records').replaceChildren(...visible().map(r=>check(day(r)+'　'+r.title+(r.draft?'（草稿）':''),book.records.includes(r.id),v=>{
   book.records=v?[...book.records,r.id]:book.records.filter(id=>id!==r.id);files()
 })));
 files();
}
function sections(){
 $('chapters').replaceChildren();
 book.chapters.forEach((c,i)=>{
  const el=node('article',''),title=node('input',''),body=node('textarea','');
  title.setAttribute('aria-label','章節名稱 '+(i+1));title.maxLength=160;title.value=c.heading;
  body.setAttribute('aria-label','章節內容 '+(i+1));body.maxLength=12000;body.value=c.body;
  title.oninput=()=>{c.heading=title.value;changed()};body.oninput=()=>{c.body=body.value;changed()};
  const move=delta=>{
   const j=i+delta;if(j<0||j>=book.chapters.length)return;
   book.chapters.splice(i,1);book.chapters.splice(j,0,c);sections();changed();
   $('chapters').children[j].querySelector('input').focus();
  };
  el.append(title,body,button('上移',()=>move(-1)),button('下移',()=>move(1)),button('刪除章節',()=>{
    if(!c.body||confirm('刪除此章節？')){book.chapters.splice(i,1);sections();changed()}
  }));
  $('chapters').append(el);
 });
}
function outline(){
 const groups=[['motivation'],['objective'],['raw_text','contribution','learning'],['problem','decision','solution'],['improvement','verification'],['outcome'],['reflection']];
 const chosen=records.filter(r=>book.records.includes(r.id)).reverse();
 return info.templates[book.template].map((heading,i)=>({heading,body:chosen.map(r=>{
   const values=groups[i].map(k=>r[k]).filter(Boolean);
   return values.length?(chosen.length>1?day(r)+' · '+r.title+'\n':'')+values.join('\n'):'';
 }).filter(Boolean).join('\n\n')}));
}
function render(){
 for(const k of ['title','template','cover','font','size','margin','width','columns','toc','pages']){
  const e=$(k),prop=e.type==='checkbox'?'checked':'value';e[prop]=book[k];
  e.oninput=()=>{book[k]=typeof book[k]==='number'?Number(e[prop]):e[prop];changed()};
 }
 sources();sections();
}
async function output(fmt,preview){
 if(!book.chapters.length||!book.title.trim())throw Error('請填寫標題與章節');
 if(![...document.querySelectorAll('input[type=number]')].every(e=>e.reportValidity()))return;
 statusText('正在排版…');const blob=await api('studio/'+fmt,book,'POST',true);statusText('已完成排版');
 if(!preview){download(blob,'Trace.'+fmt);return}
 if(previewURL)URL.revokeObjectURL(previewURL);
 previewURL=URL.createObjectURL(blob);
 const frame=node('iframe','');frame.src=previewURL;frame.title='實際 PDF 預覽';
 const el=show('列印預覽');el.append(button('另開 PDF',()=>window.open(previewURL,'_blank','noopener')),frame);
}
function quota(){
 const item=providers[$('provider').value];
 $('quota').textContent=item.configured?
  (item.remaining>0?'本機今日尚可呼叫 '+item.remaining+' 次，供應商可能另有限流。':'本機今日呼叫上限已達。請保留草稿，台灣時間次日再試。')+
  (item.models?.length?' 設定首選（非即時狀態） · 文字 '+item.models[0]+' · 圖片 '+item.models[1]:''):'未設定。可繼續使用原文整理及手動編輯。';
}
async function suggest(){
 if(!$('consent').checked||!book.records.length||!book.chapters.length)throw Error('請先選取紀錄、建立章節並確認本次傳送');
 const captions=Object.fromEntries(book.assets.filter(a=>a.caption&&info.files.some(f=>f.id===a.id&&f.mime==='image/jpeg')).map(a=>[a.id,a.caption]));
 const data={captions,send_images:$('sendImages').checked,reviewed_ocr:$('ocrText').value,question:$('question').value,attempts:Number($('tries').value),goal:$('aiGoal').value||null,supplement:$('supplement').value,records:book.records,evidence:book.assets.map(a=>a.id),headings:book.chapters.map(c=>c.heading),consent:true,provider:$('provider').value};
 $('consent').checked=false;$('generate').disabled=true;
 try{
  const task=await api('compose',data);
  statusText('已加入任務，完成後請點選核對');
  await refreshJobs(task.id);
 }catch(e){
  if(/429|上限|限流|免費服務不可用/.test(e.message||'')){
   statusText('AI 暫時不可用，原始資料已保留。請使用固定問題與手動編輯。');
   return;
  }
  throw e;
 }finally{$('generate').disabled=false}
}
let jobTimer;
async function refreshJobs(watch){
 clearTimeout(jobTimer);
 const tasks=await api('compose');
 const list=$('jobs');list.replaceChildren();
 let running=false;
 for(const task of tasks){
  const row=node('article','');
  const active=['queued','running','waiting'].includes(task.state);
  running ||= active;
  row.append(node('p',task.model+' · '+task.completed+'/'+task.total+' 段 · 已呼叫 '+task.attempts+' 次 · '+(task.message||'排隊中')));
  if(active)row.append(button('取消任務',async()=>{await api('compose/'+task.id+'/cancel',{});await refreshJobs()}));
  else if(task.state==='pending'){
   row.append(button('核對完整初稿',()=>reviewTask(task)));
  }else{
   if(task.retry_at*1000>Date.now())row.append(node('p','最早續跑 '+new Date(task.retry_at*1000).toLocaleTimeString()));
   row.append(button('確認後續跑',async()=>{
     if(!confirm('將原任務的素材與補充回答再次送往 '+task.provider+'，從未完成段繼續？'))return;
     await api('compose/'+task.id+'/resume',{consent:true});await refreshJobs()
   }))
  }
  if(task.completed&&task.state!=='pending')row.append(button('查看已完成段落',()=>reviewTask(task)));
  list.append(row)
 }
 if(tasks.length&&!running){
  const latest=tasks[0];
  if(latest.state==='failed'||latest.state==='cancelled')statusText(latest.message||'生成任務未完成，原始資料仍保留');
  else if(latest.state==='pending')statusText('初稿已完成，請逐段核對來源後再套用');
 }else if(tasks.length&&tasks[0].state==='waiting'){
  statusText(tasks[0].message||'模型暫時等待中，原始資料仍保留');
 }
 if(running)jobTimer=setTimeout(()=>refreshJobs().catch(fail),3500);
 providers=await api('providers');quota();
 const health=await api('model-health');
 $('modelHealth').textContent=health.map(m=>(m.vision?'圖片 ':'文字 ')+m.model+' '+(m.status==='unknown'?'未測試':m.status)).join(' · ');
}
function reviewTask(r){
 const data={headings:r.headings};
 const snapshot=()=>JSON.stringify(book.chapters);
 const before=snapshot();
  const panel=show('待核對建議 · '+r.model);
  for(const p of r.output.paragraphs)panel.append(node('h3',data.headings[p.section-1]),node('p','來源 '+p.source+'　'+p.quote),node('pre',p.text),node('p','AI 建議能力詞 · '+(p.skills||[]).join('、')));
  if(r.output.observations.length){
   panel.append(node('h3','視覺模型回報的可見內容 · 待核對'));
   for(const t of r.output.observations)panel.append(node('p',t));
   panel.append(node('p','AI 推論不匯入正文。僅依照片無法確認作者、分工或成果。'))
  }
  for(const a of r.output.advice||[])panel.append(node('h3','AI 選材與補強建議（非官方規定）'),node('p','來源 '+a.source+' · '+a.quote),node('p',a.suggestion));
  for(const a of r.activities||[]){
    const link=node('a',a.title+' · '+a.deadline);link.href=a.url;link.target='_blank';link.rel='noopener noreferrer';
    panel.append(node('h3','系統活動配對 · AI 建議來源 '+a.source+' / '+a.topic),link,node('p',a.summary))
  }
  panel.append(node('p','欄位尚待核對（依紀錄欄位檢查） · '+r.missing.join('、')));
  for(const q of r.output.questions)panel.append(button('回答 · '+q,()=>{
   $('modal').close();$('question').value=q;$('supplement').focus();$('consent').checked=false
  }));
  if(r.state!=='pending')return;
  if(r.output.questions.length)panel.append(button('補充資料後再產生',()=>{
    $('modal').close();$('supplement').placeholder=r.output.questions.join('　');$('supplement').focus()
  }));
  statusText('已完成來源比對，請逐段核對 AI 建議');
  panel.append(button('核對後加入草稿',async()=>{
    if(before!==snapshot()||JSON.stringify(r.headings)!==JSON.stringify(book.chapters.map(c=>c.heading)))throw Error('章節或素材已變動，請重新產生');
    const same=(a,b)=>JSON.stringify([...a].sort())===JSON.stringify([...b].sort());
    if(!same(r.records,book.records)||!same(r.evidence,book.assets.map(a=>a.id)))throw Error('請先選回原任務的紀錄及附件');
    const lengths=book.chapters.map(c=>c.body.length);
    for(const p of r.output.paragraphs){
     lengths[p.section-1]+=1+p.text.length;
     if(lengths[p.section-1]>12000)throw Error('章節超過 12000 字，請先精簡原稿')
    }
    const result=await api('compose/'+r.id+'/accept',{});
    for(const p of result.paragraphs)book.chapters[p.section-1].body+='\n'+p.text;
    $('modal').close();sections();changed();await refreshJobs()
  }));
}
async function start(){
 const auth=await api('auth/restore',{});token=auth.access_token;
 if(!token)throw Error('請回首頁登入，再開啟製作中心');
 const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('Trace draft '+token));
 localKey=await crypto.subtle.importKey('raw',hash,'AES-GCM',false,['encrypt','decrypt']);
 slot='trace-book-'+[...new Uint8Array(hash).slice(0,8)].join('-');
 const projects=await api('projects');records=await api('records');info=await api('studio');providers=await api('providers');
 for(const r of await api('admission-fields')){
  const link=node('a',r.title);link.href=r.source;link.target='_blank';link.rel='noopener noreferrer';
  $('extraRules').append(link,node('p','名額 '+r.seats+' · '+r.rule+' '+(r.review||'審查未核實')+' '+(r.important||'日期未知')))
 }
 for(const g of await api('goals'))$('aiGoal').add(new Option([g.university,g.department,g.admission_year,g.channel].join(' '),g.id));
 for(const id of ['aiGoal','supplement','question','tries','ocrText','sendImages'])$(id).oninput=()=>{$('consent').checked=false};
 for(const p of projects)$('project').add(new Option(p.title,p.id));
 for(const t of Object.keys(info.templates))$('template').add(new Option(t,t));
 book=info.draft||{title:'我的學習歷程',cover:'',template:Object.keys(info.templates)[0],size:12,font:'Microsoft JhengHei',margin:18,width:85,columns:1,toc:true,pages:true,records:[],assets:[],chapters:[],revision:0};
 delete book.id;
 if(!info.draft)book.chapters=outline();
 const pending=localStorage.getItem(slot);
 if(pending){
  const [iv,cipher]=JSON.parse(pending);
  const bytes=await crypto.subtle.decrypt({name:'AES-GCM',iv:new Uint8Array(iv)},localKey,new Uint8Array(cipher));
  if(confirm('有尚未同步的離線草稿，載入本機版本？')){book=JSON.parse(new TextDecoder().decode(bytes));changed()}
 }
 for(const key of ['project','start','end'])$(key).onchange=sources;
 $('provider').onchange=()=>{$('consent').checked=false;quota()};
 on('choose',()=>{book.records=visible().map(r=>r.id);sources();changed()});
 on('clear',()=>{book.records=[];sources();changed()});
 on('add',()=>{if(book.chapters.length>=20)throw Error('最多 20 章');book.chapters.push({heading:'新章節',body:''});sections();changed()});
 on('outline',()=>{if(book.chapters.some(c=>c.body)&&!confirm('依目前素材重建章節？現有章節將被取代。'))return;
  const next=outline();if(next.some(c=>c.body.length>12000))throw Error('單章超過 12000 字，請減少素材');
  book.chapters=next;sections();changed()});
 function phrase(){const p=$('vaultPass').value;$('vaultPass').value='';return p}
 on('vaultSave',async()=>{
  const pass=phrase();await offlineVault.prepare();await save();
  const stored=(await api('studio')).draft;
  if(dirty||!stored||!stored.id||stored.revision!==book.revision)throw Error('請先儲存草稿再試');
  const owner=stored.id;delete stored.id;
  await offlineVault.store(pass,{owner,book:stored});statusText('已建立加密離線副本')
 });
 async function unlock(){
  const {data}=await offlineVault.open(phrase()).catch(()=>{throw Error('無法解鎖離線副本')});
  const draft=(await api('studio')).draft;
  if(!draft||data.owner!==draft.id)throw Error('帳號不符');
  return data.book
 }
 on('vaultRemove',async()=>{await unlock();if(confirm('移除此裝置上的離線副本？')){offlineVault.remove();statusText('已移除副本')}});
 on('vaultSync',async()=>{
  const next=await unlock();
  if(dirty||book.revision!==next.revision)throw Error('草稿已變動，請保留離線副本並手動比對');
  if(!confirm('套用離線修改，並移除已同步的本機副本？'))return;
  const r=await api('studio',next,'PUT');next.revision=r.revision;book=next;render();offlineVault.remove();statusText('離線副本已同步')
 });
 on('save',()=>{changed();return save()});on('generate',suggest);
 on('preview',()=>output('pdf',true));on('pdf',()=>output('pdf'));on('docx',()=>output('docx'));
 on('close',()=>$('modal').close());
 on('json',()=>download(new Blob([JSON.stringify(book)],{type:'application/json'}),'Trace-draft.json'));
 $('import').onchange=async()=>{try{
  $('consent').checked=false;const next=JSON.parse(await $('import').files[0].text());next.revision=book.revision;
  if(!confirm('用備份草稿取代工作稿？'))return;
  const r=await api('studio',next,'PUT');next.revision=r.revision;book=next;render();statusText('已匯入');
 }catch(e){fail(e)}};
 render();quota();statusText('已載入工作稿');
 if(window.settingsPanel)await window.settingsPanel();
 on('checkFacts',async()=>{
  const facts=await api('evidence-map',book.records);
  const panel=show('原文與補充問題 · 本機欄位檢查');
  for(const row of facts){
   panel.append(node('h3',row.title),node('p','學生標籤 · '+(row.tags.join('、')||'尚未填寫')));
   for(const item of row.fields){
    panel.append(node('h4',item.label));
    if(item.excerpt)panel.append(node('p',item.excerpt));
    else panel.append(button('待核對 · '+item.question,()=>{
      $('question').value=item.question;$('consent').checked=false;$('modal').close();$('supplement').focus()
    }))
   }
  }
 });
 on('availability',async()=>{
  const rows=await api('model-health/refresh',{});
  $('catalogModels').textContent='目錄宣告支援，實際可用性依配額與授權而定。文字 '+rows.text.join('、')+'。圖片 '+rows.vision.join('、')
 });
 on('refreshJobs',()=>refreshJobs());await refreshJobs();
}
start().catch(fail);

