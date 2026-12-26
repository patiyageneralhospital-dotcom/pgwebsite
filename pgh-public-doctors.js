(async()=>{
try{
 const [a,b,m]=await Promise.all([fetch('/api/public/doctors',{cache:'no-store'}),fetch('/api/public/schedules',{cache:'no-store'}).catch(()=>null),fetch('/api/public/management',{cache:'no-store'}).catch(()=>null)]);
 if(!a.ok)return;const j=await a.json(); const schedules=b?.ok?(await b.json()).schedules||{}:{};
 let docs=Array.isArray(j.doctors)&&(j.configured===true||j.configured===undefined&&j.doctors.length)?j.doctors:pghRead('doctors');
 docs=pghDoctorClean(docs).map(d=>{const o=schedules[d.id];if(!o)return d;return {...d,days:o.days_en,days_bn:o.days_bn,days_en:o.days_en,hours:o.status==='unavailable'?'Currently unavailable — confirm by phone':o.hours_en,hours_bn:o.status==='unavailable'?'বর্তমানে চেম্বার বন্ধ — ফোনে নিশ্চিত করুন':o.hours_bn,hours_en:o.status==='unavailable'?'Currently unavailable — confirm by phone':o.hours_en,schedule_status:o.status}});
 if(m?.ok){const mg=await m.json();if(mg.configured&&Array.isArray(mg.management))window.PGH_SERVER_MANAGEMENT=mg.management}window.PGH_SERVER_DOCTORS=docs;if(Array.isArray(j.featured))window.PGH_SERVER_FEATURED=j.featured;
 window.dispatchEvent(new Event('pgh-doctors-updated'));
}catch{}
})();
