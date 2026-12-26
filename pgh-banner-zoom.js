/* Read full-width banner text on a small screen without modifying supplied artwork. */
(()=>{
 'use strict';
 const host=document.getElementById('pghHeroSlides'),open=document.getElementById('pghBannerOpen'),dialog=document.getElementById('pghBannerDialog'),frame=document.getElementById('pghBannerFrame'),photo=document.getElementById('pghBannerImage'),scale=document.getElementById('pghBannerScale'),close=document.getElementById('pghBannerClose'),pause=document.getElementById('pghSlidePause');
 if(!host||!open||!dialog||!frame||!photo||!scale||!close)return;
 const en=()=>document.documentElement.lang==='en';
 const set=(expanded)=>{
  frame.classList.toggle('actual',expanded);
  scale.setAttribute('aria-pressed',String(expanded));
  scale.textContent=expanded?(en()?'Fit screen':'স্ক্রিনে ফিট করুন'):(en()?'Actual size':'মূল আকারে দেখুন');
  frame.scrollTop=frame.scrollLeft=0;
 };
 let resume=false;
 open.addEventListener('click',()=>{
  const media=host.querySelector('.current img,.current video');
  if(!media)return;
  const source=media.tagName==='VIDEO'?media.poster:media.currentSrc||media.src;
  if(!source)return;
  resume=pause?.getAttribute('aria-pressed')==='false';
  if(resume)pause.click();
  photo.src=source;
  photo.alt=media.alt||media.getAttribute('aria-label')||'PGH';
  set(false);dialog.showModal();
 });
 scale.addEventListener('click',()=>set(scale.getAttribute('aria-pressed')!=='true'));
 close.addEventListener('click',()=>dialog.close());
 dialog.addEventListener('close',()=>{photo.removeAttribute('src');set(false);if(resume&&pause?.getAttribute('aria-pressed')==='true')pause.click();resume=false;open.focus()});
})();
