'use strict';
const version='trace-public-BUILD_HASH';
const paths=PUBLIC_PATHS;
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const cache=await caches.open(version);
 await cache.addAll(paths.map(p=>new Request(p,{cache:'reload',credentials:'omit'})));
 await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 for(const key of await caches.keys())if(key.startsWith('trace-public-')&&key!==version)await caches.delete(key);
 await clients.claim();
})()));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(event.request.method!=='GET'||url.origin!==location.origin||!paths.includes(url.pathname))return;
 event.respondWith(fetch(event.request).catch(async()=>{
  const cache=await caches.open(version);
  return await cache.match(url.pathname)||Response.error();
 }));
});
