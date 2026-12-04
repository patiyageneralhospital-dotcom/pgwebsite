/* PGH structured bilingual content: explicit CMS fields take priority. */
(function(){'use strict';
const language=()=>{try{return localStorage.getItem('pgh_language')==='en'?'en':'bn'}catch{return 'bn'}};
const fields=['name','title','degree','specialty','designation','days','hours','message','description','bio','tests','heading','priceLabel','buttonLabel'];
function value(item,key,lang=language()){
 if(!item)return '';
 const variant=item[key+'_'+lang];
 if(typeof variant==='string' && variant.trim())return variant;
 const raw=item[key]??'';
 // Translate only approved interface/default text. Never invent names, degrees or medical test translations.
 if(lang==='en' && typeof raw==='string')return window.PGHTranslationDictionary?.[raw.trim()]||raw;
 return raw;
}
function missing(type,item){return fields.filter(k=>typeof item[k]==='string' && item[k].trim() && (!item[k+'_bn']?.trim() || !item[k+'_en']?.trim()));}
const packageName=(item,lang=language())=>{
 const code=item?.code; const catalog=(window.PGH_PACKAGE_CATALOG||[]).find(p=>p.id===item?.id||p.code===code);
 if(item?.['name_'+lang])return item['name_'+lang];
 if(lang==='en')return catalog?.name_en||catalog?.name||item?.name||'';
 return catalog?.name_bn||item?.name_bn||item?.name||'';
};
window.PGHContentI18n={language,value,missing,packageName};
})();
