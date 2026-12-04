/* PGH: native homepage card navigation fallback for ordinary left-clicks. */
(function(){
  document.addEventListener('click',function(event){
    if(event.defaultPrevented || event.button!==0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    var element=event.target;
    if(!(element instanceof Element)) element=element && element.parentElement;
    var anchor=element && element.closest('a.pgh-photo-package[href], a.pgh-showcase-card[href]');
    if(!anchor || !anchor.isConnected || anchor.target==='_blank' || anchor.hasAttribute('download'))return;
    var url;
    try { url=new URL(anchor.getAttribute('href'), document.baseURI); } catch (_) {return;}
    if(url.protocol!=='file:' && url.origin!==location.origin)return;
    event.preventDefault();
    event.stopImmediatePropagation();
    location.assign(url.href);
  },true);
})();
