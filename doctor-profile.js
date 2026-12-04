(()=>{'use strict';
const escapeHTML=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let lang=localStorage.getItem('pgh_profile_lang')||'bn';
const id=new URLSearchParams(location.search).get('id');
const tr=(bn,en)=>lang==='bn'?bn:en;
const safeUrl=s=>{try{const u=new URL(s);return u.protocol==='https:'?u.href:''}catch{return ''}};
const panel=(title,body,icon)=>body?`<section class="detail-panel"><h2><span>${icon}</span>${title}</h2><div class="panel-body">${escapeHTML(body).replace(/\n/g,'<br>')}</div></section>`:'';
function render(){
document.documentElement.lang=lang;
document.getElementById('lang').textContent=tr('English','বাংলা');
const d=pghRead('doctors').find(x=>String(x.id)===id&&x.active!==false&&x.publication_status!=='draft'&&x.publication_status!=='hidden');
const root=document.getElementById('detail');
if(!d){root.innerHTML='<section class="detail-panel">'+tr('চিকিৎসকের তথ্য পাওয়া যায়নি।','Doctor not found.')+'</section>';return}
const get=k=>d[k+'_'+lang]||d[k]||'';
const img=d.photo&&/^(https?:\/\/|pgh-media:|assets\/doctors\/|data:image\/(png|jpeg|webp);base64,)/.test(d.photo)?`<img src="${escapeHTML(d.photo)}" alt="${escapeHTML(get('name'))}">`:'<span class="photo-fallback">⚕</span>';
const url=safeUrl(d.website||'');
const booking='appointment.html?doctor='+encodeURIComponent(d.id);
const schedule=[get('days'),get('hours')].filter(Boolean).join(' · ');
root.innerHTML=`<article class="doctor-hero"><div class="doctor-image">${img}</div><div class="doctor-intro"><span class="eyebrow">${tr('আপনার বিশেষজ্ঞ চিকিৎসক','MEET YOUR DOCTOR')}</span><h1>${escapeHTML(get('name'))}</h1><p class="designation">${escapeHTML(get('designation'))}</p><div class="intro-meta">${get('specialty')?`<strong>${tr('বিভাগ','DEPARTMENT')}</strong><p>${escapeHTML(get('specialty'))}</p>`:''}${get('degree')?`<strong>${tr('ডিগ্রি ও যোগ্যতা','QUALIFICATIONS & DEGREES')}</strong><p>${escapeHTML(get('degree'))}</p>`:''}${get('bmdc')?`<strong>BMDC</strong><p>${escapeHTML(get('bmdc'))}</p>`:''}</div><div class="doctor-actions"><a href="${booking}">${tr('অ্যাপয়েন্টমেন্ট নিন','Book an Appointment')}</a><a class="outline" href="#schedule">${tr('সময়সূচি দেখুন','View Schedule')}</a>${url?`<a class="outline" href="${escapeHTML(url)}" target="_blank" rel="noopener noreferrer">${tr('নিজস্ব ওয়েবসাইট','Personal Website')} ↗</a>`:''}</div></div></article>
<div class="doctor-details"><div class="detail-main">
${panel(tr('চিকিৎসক পরিচিতি','About Doctor'),get('bio'),'♙')}
${panel(tr('শিক্ষাগত যোগ্যতা','Education & Qualifications'),get('education')||get('degree'),'🎓')}
${panel(tr('পেশাগত অভিজ্ঞতা','Professional Experience'),get('professional_experience')||get('experience'),'▣')}
${panel(tr('চিকিৎসার ক্ষেত্র','Clinical Expertise'),get('expertise'),'✚')}
</div><aside class="detail-aside"><section class="detail-panel schedule-panel" id="schedule"><h2>${tr('অ্যাপয়েন্টমেন্ট ও চেম্বারের সময়সূচি','Appointment & Schedule')}</h2><h3>${tr('চেম্বারের সময়','Chamber Schedule')}</h3><p>${escapeHTML(schedule||tr('সময়সূচি ফোনে নিশ্চিত করুন।','Confirm chamber hours by phone.'))}</p><a class="book-now" href="${booking}">${tr('অ্যাপয়েন্টমেন্ট নিন','Book an Appointment')} ↗</a><small>${tr('সিরিয়াল ও সময় হাসপাতাল থেকে নিশ্চিত করুন।','Confirm availability with the hospital.')}</small></section><section class="detail-panel"><h2>${tr('চিকিৎসকের তথ্য','Doctor Information')}</h2><strong>${tr('নাম','Name')}</strong><p>${escapeHTML(get('name'))}</p>${get('designation')?`<strong>${tr('পদবি','Designation')}</strong><p>${escapeHTML(get('designation'))}</p>`:''}${get('specialty')?`<strong>${tr('বিভাগ','Department')}</strong><p>${escapeHTML(get('specialty'))}</p>`:''}${get('bmdc')?`<strong>BMDC</strong><p>${escapeHTML(get('bmdc'))}</p>`:''}</section></aside></div><a class="back" href="doctors.html">← ${tr('সকল চিকিৎসক দেখুন','Back to All Doctors')}</a>`;
if(window.PGHMediaStore?.hydrate)window.PGHMediaStore.hydrate(root);
}
document.getElementById('lang').onclick=()=>{lang=lang==='bn'?'en':'bn';localStorage.setItem('pgh_profile_lang',lang);render()};
render();
})();