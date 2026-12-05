/* PGH homepage navigation reliability. Native href remains the source of truth. */
(()=>{'use strict';
  const selector='#packageGrid a.pgh-photo-package[href],#pghUnifiedSpecialtyGrid a.pgh-showcase-card[href]';
  const find=target=>target instanceof Element?target.closest(selector):null;
  function go(a){
    if(!a)return;
    const raw=a.getAttribute('href');
    if(!raw||raw.startsWith('#'))return;
    const url=new URL(raw,document.baseURI);
    if(!['file:','http:','https:'].includes(url.protocol))return;
    window.location.assign(url.href);
  }
  // Capturing click runs before later bubbling handlers that may cancel the link.
  document.addEventListener('click',e=>{
    if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
    const a=find(e.target);if(!a)return;
    go(a);
  },true);
  // Keyboard Enter must work even if another script rerenders the active element.
  document.addEventListener('keydown',e=>{
    if(e.key!=='Enter'||e.repeat||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;
    const a=find(e.target);if(a)go(a);
  },true);
  // On desktop, navigation begins before focus-related DOM redraws can detach the anchor.
  document.addEventListener('pointerdown',e=>{
    if(e.pointerType!=='mouse'||e.button!==0||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;
    const a=find(e.target);if(a)go(a);
  },true);
})();
