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
