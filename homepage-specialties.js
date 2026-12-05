(()=>{'use strict';
const key='pgh_specialties_v1', host=document.getElementById('pghUnifiedSpecialtyGrid'), prev=document.getElementById('pghSpecialtyPrev'), next=document.getElementById('pghSpecialtyNext'), counter=document.getElementById('pghSpecialtyPage');
if(!host)return;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const read=()=>{try{const x=JSON.parse(localStorage.getItem(key));if(Array.isArray(x)&&x.length)return x}catch(e){}return window.PGH_SPECIALTIES_SEED||[]};
const lang=()=>{const h=document.documentElement.lang||'';return h.startsWith('en')?'en':'bn'};
const label=(d,l)=>typeof d.name==='object'?(d.name[l]||d.name.bn||d.name.en):d.name||'';
const medicalIcons=[
'<path d="M12 3v18M3 12h18"/><path d="M5 5l2 2M17 17l2 2"/>',
'<path d="M7 3v5a5 5 0 0 0 10 0V3M7 5H5M17 5h2M12 13v4a4 4 0 0 0 8 0v-1"/><circle cx="20" cy="15" r="2"/>',
'<path d="M12 21c-7-4-9-8-7-12 2-4 6-3 7 0 1-3 5-4 7 0 2 4 0 8-7 12Z"/><path d="M12 9v7m-3-3h6"/>',
'<path d="M4 4h4v4H4zM16 4h4v4h-4zM10 16h4v4h-4zM8 6h8M6 8v8h4M18 8v8h-4"/>',
'<path d="M6 4c-4 3-4 12 2 14 4 2 8-2 7-6-1-3-5-3-5 0"/><path d="M16 17l4 4M18 15l3 3"/>',
'<path d="M12 3C9 8 5 12 5 15a7 7 0 0 0 14 0c0-3-4-7-7-12z"/><path d="M10 16l2 2 3-4"/>',
'<path d="M4 6c5-2 11-2 16 0M5 10c4-2 10-2 14 0M6 14c4-2 8-2 12 0M12 5v14"/><path d="M8 19h8"/>',
'<path d="M9 4c-6 0-7 8-3 10-2 6 7 8 7 3 6 4 10-5 5-8 2-6-6-9-9-5z"/><path d="M12 7v10m-4-5h8"/>',
'<path d="M5 5h14v11H9l-4 4z"/><path d="M9 10h6M12 7v6"/>',
'<path d="M7 5l3 3-3 3-3-3zM17 13l3 3-3 3-3-3z"/><path d="M10 8l4 8M14 8l-4 8"/>',
'<circle cx="12" cy="8" r="3"/><path d="M6 21v-4a6 6 0 0 1 12 0v4M9 16h6M12 13v6"/>',
'<circle cx="12" cy="7" r="3"/><path d="M7 21v-4a5 5 0 0 1 10 0v4"/><path d="M5 12h3m8 0h3"/>',
'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 8h10M7 12h4M14 12h3M7 16h10"/>',
'<path d="M5 9c2-7 6-7 8-2s6 5 7-1M4 17c4-5 7-3 9 1s5 3 7-2"/><circle cx="12" cy="12" r="2"/>',
'<path d="M12 3C9 8 5 12 5 15a7 7 0 0 0 14 0c0-3-4-7-7-12z"/><path d="M9 16h6"/>',
'<path d="M8 3v6a4 4 0 0 0 8 0V3M8 5H5m11 0h3M12 13v3a4 4 0 0 0 8 0"/><circle cx="20" cy="14" r="2"/>',
'<path d="M12 21s-9-5-9-11a5 5 0 0 1 9-3 5 5 0 0 1 9 3c0 6-9 11-9 11z"/><path d="M6 12h3l2-3 2 6 2-3h3"/>',
'<path d="M5 6l3 4 4-6 4 6 3-4M5 18l3-4 4 6 4-6 3 4"/><path d="M12 4v16"/>',
'<path d="M4 8h16M4 16h16M8 4v16M16 4v16"/><path d="M10 10h4v4h-4z"/>',
'<path d="M4 9c4 0 4-5 8-5s4 5 8 5M4 15c4 0 4 5 8 5s4-5 8-5"/><path d="M12 7v10"/>',
'<path d="M8 3h8M8 21h8M12 3v18M5 9h14M5 15h14"/>',
'<path d="M6 4h12v16H6z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
'<path d="M12 3C9 8 5 12 5 15a7 7 0 0 0 14 0c0-3-4-7-7-12z"/><path d="M9 14h6M12 11v6"/>',
'<path d="M4 4h16v16H4zM8 8h8M8 12h8M8 16h8"/>',
'<path d="M12 21c-7-4-9-8-7-12 2-4 6-3 7 0 1-3 5-4 7 0 2 4 0 8-7 12Z"/><path d="M12 9v7m-3-3h6"/>',
'<path d="M4 5h16M4 19h16M7 5v14M17 5v14M7 10h10M7 14h10"/>',
'<path d="M3 12h5l2-5 4 10 2-5h5"/><circle cx="12" cy="12" r="10"/>'
];
let page=0;const perPage=15;
const active=()=>read().filter(d=>d.status==='published'&&d.verified_service!==false).sort((a,b)=>(a.order||0)-(b.order||0));
function draw(){const items=active(),pages=Math.max(1,Math.ceil(items.length/perPage));page=Math.min(page,pages-1);const l=lang(),visible=items.slice(page*perPage,(page+1)*perPage);host.innerHTML=visible.map((d,i)=>{const n=Math.max(0,(Number(d.order)||page*perPage+i+1)-1);return '<a class="pgh-showcase-card" href="specialties.html?id='+encodeURIComponent(d.id)+'" data-specialty-id="'+esc(d.id)+'" aria-label="'+esc(label(d,l))+'"><span class="pgh-showcase-icon"><svg viewBox="0 0 24 24" aria-hidden="true">'+medicalIcons[n%medicalIcons.length]+'</svg></span><strong>'+esc(label(d,l))+'</strong></a>'}).join('');counter.textContent=(page+1)+' / '+pages;prev.disabled=page===0;next.disabled=page===pages-1;}
// Native links are intentionally left untouched so browsers handle navigation.
prev.addEventListener('click',()=>{page=Math.max(0,page-1);draw()});next.addEventListener('click',()=>{page++;draw()});
window.addEventListener('storage',e=>{if(e.key===key){page=0;draw()}});window.addEventListener('pgh:language-changed',()=>requestAnimationFrame(draw));/* Do not replace focused links: that cancels click and Enter activation. */new MutationObserver(draw).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});draw();
})();