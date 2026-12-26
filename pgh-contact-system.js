(function(){'use strict';
const KEY='pgh_contact_settings_v1';
const DEFAULT=window.PGH_CONTACT_CONFIG||{version:1,contacts:[]};
const normalize=s=>{let x=String(s||'').replace(/[\s()\-]/g,'');if(x.startsWith('+'))x=x.slice(1);if(x.startsWith('880'))x='0'+x.slice(3);return /^01[3-9]\d{8}$/.test(x)?x:null};
const intl=s=>'88'+s;
function get(){try{let x=JSON.parse(localStorage.getItem(KEY));if(x&&Array.isArray(x.contacts))return x}catch(e){}return JSON.parse(JSON.stringify(DEFAULT))}
function save(x){if(!x||!Array.isArray(x.contacts))throw Error('Invalid contacts');const seen=new Set();for(const c of x.contacts){if(!c.id||seen.has(c.id)||!normalize(c.number)||!['call','whatsapp'].includes(c.kind))throw Error('Invalid contact');seen.add(c.id)}localStorage.setItem(KEY,JSON.stringify(x));render()}
function find(id){return get().contacts.find(x=>x.id===id&&x.active!==false&&normalize(x.number))}
function main(id,fallback){const record=get().contacts.find(x=>x.id===id);if(record)return record.active===false?null:normalize(record.number);return normalize(fallback)}
function render(){const all=get().contacts;const defs=DEFAULT.contacts||[];document.querySelectorAll('[data-pgh-contact]').forEach(el=>{const x=all.find(a=>a.id===el.dataset.pghContact&&a.active!==false&&normalize(a.number));el.hidden=!x;if(!x)return;el.textContent=x.label+': '+x.number;el.href=x.kind==='whatsapp'?'https://wa.me/'+intl(normalize(x.number)):'tel:+'+intl(normalize(x.number))});
// Update existing legacy links by their original/default number, not by the newly edited number.
document.querySelectorAll('a[href^="tel:"],a[href*="wa.me/"]').forEach(el=>{if(el.dataset.pghContact||el.hasAttribute('data-package-contact'))return;const href=el.getAttribute('href')||'';const found=href.match(/(?:tel:\+?|wa\.me\/)(\+?\d[\d\s()-]*)/);if(!found)return;const old=normalize(found[1]);if(!old)return;const def=defs.find(d=>normalize(d.number)===old);if(!def)return;const current=all.find(c=>c.id===def.id);if(!current||current.active===false||!normalize(current.number)){el.hidden=true;return}el.hidden=false;const num=intl(normalize(current.number));el.href=href.includes('wa.me/')?'https://wa.me/'+num:'tel:+'+num;
if(el.textContent.includes(def.number))el.textContent=el.textContent.replace(def.number,current.number)
});}
window.PGHContacts={get,save,normalize,main,render,default:DEFAULT};if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',render);else render();})();