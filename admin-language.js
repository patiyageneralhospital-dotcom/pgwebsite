/* PGH Admin interface localization. Does not translate user-authored medical content. */
(()=>{'use strict';
const translations={
'ডেমো ও নিরাপত্তা বিজ্ঞপ্তি:':'Demo and security notice:',
'এই পেজে লগইন বা সার্ভার নেই। ছবি IndexedDB-তে এবং লেখার তথ্য Local Storage-এ এই ব্রাউজারেই থাকে। প্রকৃত রোগীর তথ্য, পাসওয়ার্ড বা গোপন নথি এখানে সংরক্ষণ করবেন না। লাইভ ওয়েবসাইটে প্রকাশের আগে সার্ভার, নিরাপদ অ্যাডমিন লগইন ও অনুমতি ব্যবস্থা প্রয়োজন।':'This page has no login or server. Images are saved in this browser’s IndexedDB and text in Local Storage. Do not store real patient data, passwords or confidential records here. Production use requires a server, secure admin login and access controls.',
'অনুপস্থিত বাংলা/English তথ্য পরীক্ষা / Translation Audit':'Check missing Bengali/English fields / Translation Audit',
'এখানে প্রদর্শিত তথ্য এই ব্রাউজারের স্থানীয় ডেমো ডেটা। Doctor/Management/Package/News পরিবর্তন করলে একই ব্রাউজারের Public Website-এ দেখা যাবে।':'These are local demo records in this browser. Changes to Doctors, Management, Packages and News appear on the public website in the same browser.',
'কোনো তথ্য নেই। Add করে শুরু করুন।':'No records found. Use Add to begin.',
'সংরক্ষিত হয়েছে। Homepage রিফ্রেশ করুন।':'Saved. Refresh the homepage.',
'ব্রাউজারের তথ্য সংরক্ষণ ব্যর্থ হয়েছে। আগে JSON Backup রাখুন।':'Unable to save browser data. Export a JSON backup first.',
'এই তথ্য মুছে ফেলবেন?':'Delete this record?',
'ছবি এখন IndexedDB-তে রাখা যাবে; একই ব্রাউজার ও একই ওয়েবসাইট ঠিকানায় দেখা যাবে।':'Images can be stored in IndexedDB and viewed on the same browser and website origin.',
'অথবা নতুন লোগো আপলোড':'Or upload a new logo',
'প্যাকেজের পুরোনো পোস্টার রেফারেন্স সরান (Backup আগে)':'Replace old package poster references (back up first)',
'চারটি Slider ছবি পুনরায় বসান':'Restore four slider images',
'বাংলা':'Bengali','শিরোনাম':'Title','পরিচিতি':'Introduction','বিবরণ':'Description','নাম':'Name','পদবি':'Designation','ডিগ্রি':'Degrees','বিশেষত্ব':'Specialty','বার্তা':'Message','পরীক্ষার তালিকা':'Test list','ছবি':'Image','সংরক্ষণ':'Save','বাতিল':'Cancel','কেন পটিয়া জেনারেল হাসপাতালকে বেছে নিবেন?':'Why Choose Patiya General Hospital?',
'মূল তথ্য আগের মতো থাকবে। বাংলা ও ইংরেজি আলাদা করে লিখুন; খালি থাকলে পুরোনো তথ্য দেখাবে।':'Existing content is preserved. Enter separate Bengali and English text; missing translations fall back to the original.',
'এই ব্রাউজারে সংরক্ষিত প্যাকেজ পাওয়া যায়নি।':'No saved packages found in this browser.',
'প্যাকেজ তথ্যের ফরম্যাট সঠিক নয়।':'Invalid package data format.'
};
const original=new WeakMap();let busy=false,queued=false,obs;
function lang(){return window.PGHLanguage?.get?.()||(localStorage.getItem('pgh_language')==='en'?'en':'bn')}
function apply(){if(busy)return;busy=true;obs?.disconnect();try{const en=lang()==='en';document.documentElement.lang=en?'en':'bn';const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=walker.nextNode()){const p=n.parentElement;if(!p||p.closest('script,style,textarea,option,input,[contenteditable],#language,[data-bn][data-en]'))continue;if(!original.has(n))original.set(n,n.nodeValue);const base=original.get(n);const trim=base.trim();const translated=translations[trim]||window.PGHTranslationDictionary?.[trim];const replacement=en&&translated?base.replace(trim,translated):base;if(n.nodeValue!==replacement)n.nodeValue=replacement;}
}finally{busy=false;obs?.observe(document.body,{childList:true,subtree:true})}}
function queue(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;apply()})}
function init(){obs=new MutationObserver(records=>{if(records.some(r=>r.addedNodes.length))queue()});apply();window.addEventListener('pgh:language-changed',queue);window.addEventListener('storage',e=>{if(e.key==='pgh_language')queue()});}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
