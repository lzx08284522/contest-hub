{{flutter_js}}
{{flutter_build_config}}
_flutter.loader.load();
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/shell.js').catch(()=>console.warn('離線網頁暫不可用'));
}
window.addEventListener('online',()=>{if(document.getElementById('offline'))location.reload()});
if(!navigator.onLine){
 const notice=document.createElement('aside');
 notice.id='offline';notice.role='status';
 notice.style.cssText='position:fixed;bottom:0;z-index:9999;background:#163641;color:white;padding:10px';
 notice.textContent='目前離線。登入與私人資料需連線，恢復後自動載入。';
 document.body.append(notice);
}

// Flutter may retain a tab's reference after its panel is disposed.
let pendingOwnershipCheck=false;
new MutationObserver(()=>{
 if(pendingOwnershipCheck)return;
 pendingOwnershipCheck=true;
 requestAnimationFrame(()=>{
  pendingOwnershipCheck=false;
  for(const tab of document.querySelectorAll('flt-semantics[role=tab][aria-owns]')){
   const ids=tab.getAttribute('aria-owns').split(/\s+/);
   const present=ids.filter(id=>document.getElementById(id));
   if(!present.length)tab.removeAttribute('aria-owns');
   else if(present.length!==ids.length)tab.setAttribute('aria-owns',present.join(' '));
  }
 });
}).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['aria-owns']});
