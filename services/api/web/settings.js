'use strict';
window.settingsPanel=async function(){
 const target=$('settings');
 target.innerHTML=`<details open><summary>AI 隱私設定</summary>
 <p>預設停用。即使開啟，產生初稿前仍要逐次同意。建議先去除姓名、臉部及其他識別資訊。關閉後不再向該服務發出新請求。</p>
 <label><input id="allow_local" type="checkbox"> 允許本機推論</label>
 <label><input id="allow_cloud" type="checkbox"> 允許傳送到免費雲端模型</label>
 <button id="privacy">儲存隱私設定</button></details>
 <details><summary>本機密碼與其他裝置</summary>
 <p>請事先保存復原碼。重新產生後舊碼失效。修改密碼會登出所有裝置，也會清除復原碼。</p>
 <label>目前密碼<input id="current" type="password" autocomplete="current-password"></label>
 <button id="code">產生一次性復原碼</button>
 <label>新密碼<input id="new" type="password" minlength="10" maxlength="128" autocomplete="new-password"></label>
 <button id="change">修改密碼</button> <button id="revoke">登出其他裝置</button></details>
 <details><summary>個人資料備份及復原</summary>
 <p>ZIP 包含私人資料，請妥善保存。只能匯回原帳號在本機新版匯出的完整 ZIP。只補回缺少的項目，不覆蓋現有內容；不含登入資訊與外部授權。</p>
 <button id="backup">下載個人備份</button><label>選擇 ZIP<input type="file" id="zip" accept=".zip"></label>
 <button id="restore">復原缺少的項目</button></details>
 <details><summary>截止提醒與背景通知</summary>
 <p>瀏覽器允許時定期檢查。未支援定期背景同步時，只在此頁開啟期間檢查，不顯示私人標題。</p>
 <button id="notify">開啟截止通知</button> <button id="mute">停止通知</button></details>
 <details><summary>私人附件管理</summary><div id="filelist"></div></details>
 <p role="status" id="securityResult"></p><p role="status" id="scheduleWarning"></p>`;
 const report=t=>{$('scheduleWarning').textContent='';$('securityResult').textContent=t;statusText(t)};
 const prefs=await api('privacy');
 for(const k in prefs)if($(k))$(k).checked=prefs[k];
 on('privacy',async()=>{
  Object.assign(prefs,await api('privacy',{...prefs,allow_local:$('allow_local').checked,allow_cloud:$('allow_cloud').checked},'PUT'));
  report('隱私設定已儲存');
 });
 on('code',async()=>{
  const r=await api('account/code',{current:$('current').value});$('current').value='';
  const pane=show('復原碼僅顯示一次');pane.append(node('pre',r.code));
  $('modal').addEventListener('close',()=>pane.replaceChildren(),{once:true})
 });
 on('change',async()=>{
  if(dirty)throw Error('請先儲存草稿');
  if(!confirm('確定修改並登出所有裝置？'))return;
  await api('account/password',{current:$('current').value,password:$('new').value});location.replace('/');
 });
 on('revoke',async()=>report('已登出 '+(await api('account/revoke',{})).revoked+' 個其他工作階段'));
 on('backup',async()=>{await save();if(dirty)throw Error('請確認草稿已儲存');download(await api('backup',null,'GET',true),'Trace.zip')});
 on('restore',async()=>{
  if(!$('zip').files.length||!confirm('確認補回這份備份中的缺少項目？'))return;
  const data=new FormData();data.append('file',$('zip').files[0]);
  const r=await fetch('/api/v1/account/restore',{method:'POST',body:data,headers:{Authorization:'Bearer '+token}});
  const v=await r.json();if(!r.ok)throw Error(v.error.message);
  report('已復原 '+v.restored+' 筆，重新整理後可查看。');
 });
 for(const f of info.files){
  const line=node('p',(records.find(r=>r.id===f.record_id)?.title||'')+' · '+f.mime+'　');
  line.append(button('下載',async()=>download(await api('evidence/'+f.id,null,'GET',true),'Trace.'+({'image/jpeg':'jpg','text/plain':'txt','audio/wav':'wav','application/pdf':'pdf'}[f.mime]||'docx'))),
  button('刪除',async()=>{
   if(!confirm('永久刪除這個附件？'))return;
   await api('evidence/'+f.id,null,'DELETE');
   info.files=info.files.filter(x=>x.id!==f.id);line.remove();files();changed();
  }));$('filelist').append(line)
 }
 let interval;
 async function foreground(){
  if(!localStorage.getItem(slot+'-notify')||Notification.permission!=='granted')return;
  if((await api('privacy')).reminders&&(await api('notifications')).length){
   const reg=await navigator.serviceWorker.ready;
   await reg.showNotification('Trace. 有即將截止的事項',{body:'請登入檢視七日內提醒。',tag:'trace-due'});
  }
 }
 async function notifications(){
  if(!('Notification' in window)||!('serviceWorker' in navigator))throw Error('此瀏覽器不支援通知');
  if(await Notification.requestPermission()!=='granted')throw Error('未取得通知權限');
  const reg=await navigator.serviceWorker.register('./alerts.js');
  if(!reg.active){
   const worker=reg.installing||reg.waiting;
   if(worker)await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error('提醒服務啟動逾時')),15000);
    const check=()=>{if(worker.state==='activated'){clearTimeout(timer);resolve()}};
    worker.addEventListener('statechange',check);check()
   })
  }
  if(!reg.active)throw Error('提醒服務未啟動');
  prefs.reminders=true;await api('privacy',prefs,'PUT');
  localStorage.setItem(slot+'-notify','1');
  clearInterval(interval);interval=setInterval(()=>foreground().catch(fail),3600000);
  await foreground();
  try{await reg.periodicSync.register('trace-deadlines',{minInterval:86400000});report('已登記背景檢查，時間由瀏覽器決定。')}
  catch{report('此瀏覽器未開放定期背景同步，已開啟頁面提醒。')}
 }
 on('notify',notifications);
 if(localStorage.getItem(slot+'-notify')&&window.Notification?.permission==='granted')interval=setInterval(()=>foreground().catch(fail),3600000);
 on('mute',async()=>{
  prefs.reminders=false;await api('privacy',prefs,'PUT');
  clearInterval(interval);localStorage.removeItem(slot+'-notify');
  report('已停止通知');
  try{
  const reg=await navigator.serviceWorker?.getRegistration('/studio/');
  if(reg?.scope===location.origin+'/studio/'&&reg.periodicSync){
   await reg.periodicSync.unregister('trace-deadlines')
  }
  }catch{$('scheduleWarning').textContent='無法確認瀏覽器已移除排程，背景檢查將略過此帳號。'}
 });
 if(location.hash==='#security')$('security').scrollIntoView();
};

