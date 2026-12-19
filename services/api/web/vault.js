'use strict';
(()=>{
 const vaultKey='trace-offline-v1';
 const random=n=>crypto.getRandomValues(new Uint8Array(n));
 const bytes=new TextEncoder();
 async function derive(password,salt){
  const material=await crypto.subtle.importKey('raw',bytes.encode(password),'PBKDF2',false,['deriveKey']);
  return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},material,
   {name:'AES-GCM',length:256},false,['encrypt','decrypt']);
 }
 async function seal(data,key,salt){
  const iv=random(12);
  const cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,bytes.encode(JSON.stringify(data)));
  return JSON.stringify([[...salt],[...iv],[...new Uint8Array(cipher)]]);
 }
 async function open(password){
  const [salt,iv,cipher]=JSON.parse(localStorage.getItem(vaultKey)).map(a=>new Uint8Array(a));
  const key=await derive(password,salt);
  const raw=await crypto.subtle.decrypt({name:'AES-GCM',iv},key,cipher);
  return {data:JSON.parse(new TextDecoder().decode(raw)),salt,key};
 }
 async function prepare(){
  const reg=await navigator.serviceWorker.register('./alerts.js');
  if(!reg.active)await navigator.serviceWorker.ready;
  if(!(await caches.match('/studio/offline.html')))throw Error('離線資源準備中，請稍後再試');
 }
 window.offlineVault={open,prepare,exists:()=>!!localStorage.getItem(vaultKey),
  async store(password,data){
   if(password.length<12)throw Error('請設定至少 12 字的獨立離線密語');
   const salt=random(16);
   const value=await seal(data,await derive(password,salt),salt);
   if(localStorage.getItem(vaultKey))throw Error('此裝置已有離線副本，請先解鎖並同步或移除');
   localStorage.setItem(vaultKey,value)
  },remove:()=>localStorage.removeItem(vaultKey)};
 if(!document.querySelector('#unlock'))return;
 const get=id=>document.getElementById(id);
 get('unlock').onclick=async()=>{
  try{
   const {data,key,salt}=await open(get('phrase').value);
   get('phrase').value='';get('unlock').disabled=true;
   let prior=localStorage.getItem(vaultKey),queue=Promise.resolve();
   for(const chapter of data.book.chapters){
    const label=document.createElement('label'),area=document.createElement('textarea');
    label.textContent=chapter.heading;area.value=chapter.body;area.maxLength=12000;
    area.oninput=()=>{
     chapter.body=area.value;get('message').textContent='加密中';
     queue=queue.then(async()=>{
      const next=await seal(data,key,salt);
      if(localStorage.getItem(vaultKey)!==prior)throw Error();
      localStorage.setItem(vaultKey,next);prior=next;get('message').textContent='已加密儲存'
     }).catch(()=>get('message').textContent='儲存失敗，請保留本頁並複製變更')
    };
    label.append(area);get('editor').append(label)
   }
   get('message').textContent='離線編輯中，連線後請回製作中心解鎖同步';
  }catch{get('message').textContent='密語錯誤或沒有可讀取的離線副本'}
 };
})();
