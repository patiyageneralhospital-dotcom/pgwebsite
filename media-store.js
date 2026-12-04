// Browser-local media library. Photos are Blobs in IndexedDB, not base64 in localStorage.
const PGHMedia=(()=>{
const prefix='pgh-media:';
function db(){return new Promise((resolve,reject)=>{const r=indexedDB.open('PGH_Media_v1',1);r.onupgradeneeded=()=>r.result.createObjectStore('images');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)})}
async function operation(mode,action){const d=await db();return new Promise((resolve,reject)=>{let result,settled=false;const fail=e=>{if(!settled){settled=true;d.close();reject(e)}};try{const tx=d.transaction('images',mode),store=tx.objectStore('images');const r=action(store);r.onsuccess=()=>{result=r.result};r.onerror=()=>fail(r.error||new Error('IndexedDB request failed'));tx.oncomplete=()=>{if(!settled){settled=true;d.close();resolve(result)}};tx.onerror=()=>fail(tx.error||new Error('IndexedDB transaction failed'));tx.onabort=()=>fail(tx.error||new Error('IndexedDB transaction aborted'))}catch(e){fail(e)}})}
async function put(file){if(!['image/jpeg','image/png','image/webp'].includes(file.type))throw Error('শুধু JPG, PNG বা WebP ছবি নির্বাচন করুন');if(file.size>8*1024*1024)throw Error('ছবি ৮ MB-এর মধ্যে রাখুন');const id=crypto.randomUUID?crypto.randomUUID():String(Date.now())+Math.random();await operation('readwrite',s=>s.put(file,id));return prefix+id}
async function get(ref){if(!ref?.startsWith(prefix))return null;return operation('readonly',s=>s.get(ref.slice(prefix.length)))}
async function remove(ref){if(ref?.startsWith(prefix))await operation('readwrite',s=>s.delete(ref.slice(prefix.length)))}
const cache=new Map();
async function resolve(ref){if(!ref?.startsWith(prefix))return ref;let value=cache.get(ref);if(value)return value;const blob=await get(ref);if(!blob)return '';value=URL.createObjectURL(blob);cache.set(ref,value);return value}
async function hydrate(root=document){const images=[...root.querySelectorAll('img[src^="pgh-media:"]')];await Promise.all(images.map(async el=>{const ref=el.getAttribute('src');const u=await resolve(ref);if(u&&el.getAttribute('src')===ref)el.src=u}));const styled=[...root.querySelectorAll('[style*="pgh-media:"]')];await Promise.all(styled.map(async el=>{const m=el.getAttribute('style')?.match(/pgh-media:([a-zA-Z0-9.-]+)/);if(m){const u=await resolve(prefix+m[1]);if(u)el.style.backgroundImage=`url("${u}")`}}))}
let queued=false;
function schedule(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;hydrate().catch(console.warn)})}
document.addEventListener('DOMContentLoaded',()=>{schedule();const obs=new MutationObserver(schedule);obs.observe(document.body,{childList:true,subtree:true})});
return {put,get,remove,resolve,hydrate,prefix};
})();
