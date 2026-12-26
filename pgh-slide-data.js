/* Shared one-time legacy slide migration for admin and homepage. */
window.PGHSlideData=(()=>{
 const KEY='pgh_v3_slides',MARK='pgh_slide_video_migrated_20261223';
 const copy=rows=>rows.map(x=>({...x}));
 const defaults=()=>copy(PGH_DEFAULTS.slides);
 const bundled=()=>({...PGH_DEFAULTS.slides[0]});
 function update1224(rows){if(!rows.length)return rows;const ds=defaults();const replacements={'assets/sliders/PGH_Slider_02.webp':ds[2],'assets/sliders/PGH_Slider_04.webp':ds[4]};const wanted=[ds[2],ds[4],ds[5]];const next=rows.map(x=>{const replacement=replacements[x?.image];if(replacement)return {...x,...replacement,id:x.id,active:true};const match=wanted.find(v=>v.id===x?.id||v.image===x?.image||v.video&&v.video===x?.video);return match?{...x,...match,id:x.id,active:true}:x;});for(const v of wanted){if(!next.some(x=>x?.id===v.id||x?.image===v.image||v.video&&x?.video===v.video))next.push(v);}return next;}

 function local(){
  try{
   const raw=localStorage.getItem(KEY);
   if(raw===null)return defaults();
   const rows=JSON.parse(raw);if(!Array.isArray(rows))return defaults();
   if(localStorage.getItem(MARK)!=='1'){
    const v=bundled(),next=rows.length&&!rows.some(x=>x?.id===v.id||x?.video===v.video)?[v,...rows]:rows;
    try{localStorage.setItem(KEY,JSON.stringify(next));localStorage.setItem(MARK,'1')}catch{}
    return migrate1224(next);
   }
   return migrate1224(rows);
  }catch{return defaults()}
 }
 function migrate1224(rows){if(localStorage.getItem('pgh_slide_update_20261226')==='1'){const aliases={"assets/sliders/PGH_Slider_02.webp": "assets/sliders/PGH_Diagnostic_1224.webp", "assets/sliders/PGH_Slider_04.webp": "assets/sliders/PGH_Emergency_1224.webp"};return rows.map(x=>x&&aliases[x.image]?{...x,image:aliases[x.image]}:x);}const next=update1224(rows);try{localStorage.setItem(KEY,JSON.stringify(next));localStorage.setItem('pgh_slide_update_20261226','1')}catch{}return next;}
 function hasLocal(){try{return localStorage.getItem(KEY)!==null}catch{return false}}
 function save(rows){try{localStorage.setItem(KEY,JSON.stringify(rows));localStorage.setItem(MARK,'1');return true}catch{return false}}
 function video(url){return /^(?:assets\/sliders\/[a-zA-Z0-9_-]+|\/uploaded_media\/[a-f0-9]{32})\.mp4$/.test(url||'')}
 return {defaults,bundled,local,hasLocal,save,video};
})();
