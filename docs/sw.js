const C='panos-v2',A=['./','datos.json','manifest.webmanifest','icon-180.png','icon-512.png'];
addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(A)).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('panos-')&&x!==C).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{
  const r=e.request;
  if(r.method!=='GET'||!r.url.startsWith(registration.scope))return;
  const key=r.mode==='navigate'?'./':r;
  // Responde desde la copia local y la actualiza detrás: con señal débil no se queda esperando.
  const net=fetch(r,{cache:'no-cache'}).then(async x=>{if(x.ok)await(await caches.open(C)).put(key,x.clone());return x});
  e.waitUntil(net.catch(()=>{}));
  e.respondWith(caches.match(key).then(m=>m||net));
});
