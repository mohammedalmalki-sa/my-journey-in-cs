'use strict';
const CACHE='study-space-v2-20261213-1';
const CORE=['./index.html','./manifest.webmanifest','./icon.svg','./icon-maskable.svg'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('study-space-v2-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{const r=event.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==self.location.origin||!u.href.startsWith(self.registration.scope))return;if(r.mode==='navigate'){event.respondWith(fetch(r).then(res=>{if(res.ok){const copy=res.clone();event.waitUntil(caches.open(CACHE).then(c=>c.put('./index.html',copy)))}return res}).catch(()=>caches.match('./index.html')));return}if(CORE.some(p=>new URL(p,self.registration.scope).href===u.href))event.respondWith(caches.match(r).then(cached=>cached||fetch(r)))});
