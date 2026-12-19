'use strict';
self.addEventListener('periodicsync', e=>{
 if(e.tag==='trace-deadlines') e.waitUntil(check());
});
self.addEventListener('notificationclick', e=>{
 e.notification.close();e.waitUntil(clients.openWindow('/'));
});
async function check(){
 const r=await fetch('/api/v1/auth/restore',{method:'POST',headers:{'X-Trace-Web':'1'},cache:'no-store'});
 if(!r.ok)return;
 const auth=await r.json();
 if(!auth.access_token)return;
 const prefs=await fetch('/api/v1/privacy',{headers:{Authorization:'Bearer '+auth.access_token},cache:'no-store'});
 if(!prefs.ok||!(await prefs.json()).reminders)return;
 const due=await fetch('/api/v1/notifications',{headers:{Authorization:'Bearer '+auth.access_token},cache:'no-store'});
 if(due.ok&&(await due.json()).length)await self.registration.showNotification('Trace. 有即將截止的事項',{body:'請登入檢視七日內的提醒。',tag:'trace-due'});
}


self.addEventListener('install',e=>e.waitUntil((async()=>{
 const cache=await caches.open('trace-vault-v1');
 await cache.addAll(['./offline.html','./vault.js']);
 await self.skipWaiting()
})()));
self.addEventListener('activate',e=>e.waitUntil(clients.claim()));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);
 if(e.request.method!=='GET'||u.origin!==location.origin||!['/studio/','/studio/offline.html','/studio/vault.js'].includes(u.pathname))return;
 e.respondWith(fetch(e.request).catch(()=>caches.match(u.pathname.endsWith('.js')?u.pathname:'/studio/offline.html')))
});
