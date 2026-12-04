/* PGH homepage card navigation: delegated click handling survives CMS re-rendering. */
(()=>{'use strict';
 const mappings=[['packageGrid','a.pgh-photo-package'],['pghUnifiedSpecialtyGrid','a.pgh-showcase-card']];
 for(const [id,selector] of mappings){
  const root=document.getElementById(id);if(!root)continue;
  root.addEventListener('click',event=>{
   const link=event.target.closest(selector);
   if(!link||!root.contains(link)||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
   const target=link.getAttribute('href');if(!target)return;
   event.preventDefault();event.stopPropagation();
   window.location.assign(new URL(target,document.baseURI).href);
  },true);
 }
})();
