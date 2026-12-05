(()=>{'use strict';
const host=document.getElementById('packageGrid');if(!host)return;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const catalog=()=>Array.isArray(window.PGH_PACKAGE_CATALOG)?window.PGH_PACKAGE_CATALOG:[];
function stored(){try{const raw=localStorage.getItem('pgh_v3_packages');const value=raw===null?null:JSON.parse(raw);return Array.isArray(value)?value:null}catch{return null}}
function items(){
 const saved=stored(),base=catalog();
 // Preserve the official package IDs and their known-working photos. Apply Admin edits
 // only to matching IDs/codes, never positional guesses that can link to a wrong package.
 if(!base.length)return(saved||[]).filter(x=>x.active!==false).slice(0,8);
 const merged=base.map(p=>{const edit=saved?.find(x=>String(x.id||'')===String(p.id)||x.code&&x.code===p.code);return edit?{...p,...edit,id:p.id,code:p.code,image:p.image||edit.image}:p});
 return merged.filter(x=>x.active!==false).slice(0,8);
}
async function setImage(img,record){
 const candidates=[record.image,record.photo].filter(Boolean);
 const next=async()=>{
  while(candidates.length){const value=candidates.shift();try{
   if(value.startsWith('pgh-media:')){if(!window.PGHMedia?.resolve)continue;const resolved=await window.PGHMedia.resolve(value);if(resolved){img.src=resolved;return}}
   else if(/^(assets\/|https:\/\/|data:image\/|blob:)/.test(value)){img.src=value;return}
  }catch(e){console.warn('Package image unavailable',e)}}
  img.remove();
 };
 img.addEventListener('error',()=>{img.removeAttribute('src');next()});await next();
}
let renderSequence=0;
async function render(){
 const sequence=++renderSequence;
 const lang=document.documentElement.lang==='en'?'en':'bn';const rows=items();
 host.innerHTML=rows.map(p=>{
  const name=window.PGHContentI18n?.packageName?.(p)||(lang==='bn'?(p.name_bn||p.name):p.name_en||p.name);
  const href='directory.html?type=packages&id='+encodeURIComponent(p.id||p.code||'');
  return `<a class="pgh-photo-package" href="${esc(href)}" data-package-id="${esc(p.id||p.code||'')}" aria-label="${esc(name)}"><span class="pgh-package-overlay"></span><span class="pgh-package-text"><strong>${esc(name)}</strong><small>${lang==='bn'?'প্যাকেজ দেখুন':'View Package'} →</small></span></a>`;
 }).join('');
 for(let i=0;i<rows.length;i++){
  if(sequence!==renderSequence)return;
  const card=host.children[i];if(!card)continue;
  const img=document.createElement('img');img.alt='';img.loading='lazy';img.decoding='async';card.insertBefore(img,card.firstChild);
  // Use the same canonical image source as the working full package directory.
  const canonical=catalog().find(x=>x.id===rows[i].id||x.code&&x.code===rows[i].code);
  await setImage(img,{...rows[i],image:canonical?.image||rows[i].image,photo:rows[i].image});
 }
}
// Native anchors are the primary navigation. Do not cancel default click behavior.
// A single canonical detail URL is used by the homepage and the directory.
window.addEventListener('storage',e=>{if(e.key==='pgh_v3_packages')render()});
window.addEventListener('pgh:language-changed',render);
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});render();
})();
