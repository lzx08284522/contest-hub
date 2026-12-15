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

