(()=>{
 'use strict';
 const F=window.PGHFeatured;
 window.PGHFeaturedAdmin={async render(panel){
  const t=(bn,en)=>window.PGHContentI18n?.language()==='en'?en:bn;
  panel.replaceChildren();
  const heading=document.createElement('h2');heading.textContent=t('হোমপেজের নির্বাচিত চিকিৎসক','Homepage Featured Doctors');
  const intro=document.createElement('p');intro.textContent=t('সর্বোচ্চ ৬ জন প্রকাশিত চিকিৎসক নির্বাচন করুন। ক্রম অনুযায়ী হোমপেজে দেখা যাবে; সম্পূর্ণ তালিকা অপরিবর্তিত থাকবে।','Choose up to six published doctors in display order. The full directory remains unchanged.');
  const form=document.createElement('form');form.className='form';const status=document.createElement('p');status.setAttribute('role','status');
  panel.append(heading,intro,status,form);
  let rows=pghRead('doctors'),ids=F.get(),server=false;
  if(location.protocol!=='file:'){
   try{const r=await fetch('/api/status');if(r.ok){const info=await r.json();if(['sqlite','postgresql'].includes(info.database)){server=true;if(!info.authenticated)throw Error(t('পুনরায় লগইন করুন।','Please sign in again.'));const c=await fetch('/api/content');if(!c.ok)throw Error(t('সার্ভার থেকে তথ্য পাওয়া যায়নি।','Could not load server content.'));const data=(await c.json()).content;if(data.pgh_v3_doctors)rows=pghDoctorClean(JSON.parse(data.pgh_v3_doctors));ids=F.normalize(JSON.parse(data[F.key]??'null'))??ids;}}}
   catch(e){if(server){status.textContent=e.message;return}}
  }
  if(!panel.contains(form))return;
  const doctors=rows.filter(F.eligible);
  const button=(label,fn)=>{const b=document.createElement('button');b.className='btn gray';b.type='button';b.textContent=label;b.onclick=fn;return b};
  const draw=()=>{
   form.replaceChildren();
   for(let i=0;i<6;i++){
    const group=document.createElement('div');group.className='record';group.style.flexWrap='wrap';
    const label=document.createElement('label');label.style.flex='1 1 230px';label.textContent=t('অবস্থান ','Position ')+(i+1);
    const select=document.createElement('select');select.setAttribute('aria-label',t('চিকিৎসক ','Doctor ')+(i+1));select.add(new Option(t('নির্বাচন করুন','Choose doctor'),''));
    const current=ids[i]||'';
    if(current&&!doctors.some(d=>d.id===current))select.add(new Option(t('অপ্রকাশিত / অনুপস্থিত','Unpublished / missing')+' ('+current+')',current));
    for(const d of doctors){const o=new Option((d.name_en||d.name)+' — '+(d.specialty_en||d.specialty||''),d.id);o.disabled=ids.includes(d.id)&&d.id!==current;select.add(o)}
    select.value=current;select.onchange=()=>{ids[i]=select.value;draw()};label.append(select);
    const up=button(t('উপরে','Up'),()=>{[ids[i-1],ids[i]]=[ids[i],ids[i-1]];draw()});up.disabled=i===0||!current;
    const down=button(t('নিচে','Down'),()=>{[ids[i+1],ids[i]]=[ids[i],ids[i+1]];draw()});down.disabled=i===5||!current;
    group.append(label,up,down);form.append(group);
   }
   const actions=document.createElement('div');actions.className='toolbar';
   const save=document.createElement('button');save.className='btn';save.type='submit';save.textContent=t('সংরক্ষণ করুন','Save Featured Doctors');
   actions.append(save,button(t('অনুমোদিত ছয়জন পুনঃস্থাপন','Reset to approved six'),()=>{ids=[...F.defaults];draw()}));form.append(actions);
  };
  form.onsubmit=async e=>{
   e.preventDefault();const chosen=F.normalize(ids);if(chosen.some(id=>!doctors.some(d=>d.id===id))){status.textContent=t('অনুপস্থিত বা অপ্রকাশিত চিকিৎসক সরান।','Remove missing or unpublished doctors.');return}
   const save=form.querySelector('[type=submit]');save.disabled=true;
   try{
    if(server){const r=await fetch('/api/content',{method:'POST',headers:{'Content-Type':'application/json','X-PGH-CSRF':sessionStorage.getItem('pgh_csrf')||''},body:JSON.stringify({content:{[F.key]:JSON.stringify(chosen)}})});if(!r.ok)throw Error(t('সার্ভারে সংরক্ষণ ব্যর্থ। পুনরায় লগইন করে চেষ্টা করুন।','Server save failed. Sign in again and retry.'))}
    try{localStorage.setItem(F.key,JSON.stringify(chosen))}catch(e){if(!server)throw e}
    ids=chosen;draw();status.textContent=server?t('সার্ভারে সংরক্ষিত। হোমপেজ রিফ্রেশ করুন।','Saved to server. Refresh the homepage.'):t('এই ব্রাউজারে সংরক্ষিত। হোমপেজ রিফ্রেশ করুন।','Saved in this browser. Refresh the homepage.');
   }catch(e){status.textContent=e.message;save.disabled=false}
  };
  draw();
 }};
})();
