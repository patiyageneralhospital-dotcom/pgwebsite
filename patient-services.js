(()=>{'use strict';
const lang=()=>{try{return localStorage.getItem('pgh_language')==='en'?'en':'bn'}catch{return 'bn'}};
const tr=(b,e)=>lang()==='en'?e:b;
const texts=[...document.querySelectorAll('[data-en]')].map(el=>[el,el.textContent,el.dataset.en]);
const button=document.getElementById('pghPageLanguage');
let status={report_portal_configured:false,booking_portal_configured:false};
function apply(){
 document.documentElement.lang=lang();for(const [el,b,e] of texts)el.textContent=tr(b,e);
 if(button)button.textContent=tr('English','বাংলা');
 document.title=tr(document.body.dataset.titleBn,document.body.dataset.titleEn)+' | PGH';
 const report=document.getElementById('reportPortal'),booking=document.getElementById('bookingPortal');
 if(report){report.hidden=!status.report_portal_configured;document.getElementById('reportOffline').hidden=status.report_portal_configured}
 if(booking)booking.hidden=!status.booking_portal_configured;
 const call=document.getElementById('patientCall');
 if(call){const key=call.dataset.contactKey;const num=window.PGHContacts?.main(key,call.dataset.fallback);call.hidden=!num;if(num){call.href='tel:+88'+num;call.textContent=tr('কল করুন: ','Call: ')+num}}
}
button?.addEventListener('click',()=>{try{localStorage.setItem('pgh_language',lang()==='en'?'bn':'en')}catch{};apply();window.dispatchEvent(new Event('pgh:language-changed'))});
apply();if(location.protocol!=='file:')fetch('/api/public/integration-status',{cache:'no-store'}).then(r=>r.ok?r.json():null).then(s=>{if(s){status=s;apply()}}).catch(()=>{});
})();
