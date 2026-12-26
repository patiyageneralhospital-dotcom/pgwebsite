/* Server-backed homepage slide editor. All uploaded video is draft until explicit publish. */
window.PGHSlideAdmin=(()=>{
 const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const S=()=>window.PGHSlideData,csrf=()=>sessionStorage.getItem('pgh_csrf')||'';
 const LIMIT=20*1024*1024,acceptImage='image/jpeg,image/png,image/webp';
 let root=null,rows=null,serverReady=false,configured=false,dirty=false,unused=[],busy=false,loadError='';
 const message=(text,error=false)=>{const el=root?.querySelector('[data-slide-status]');if(el){el.textContent=text;el.dataset.error=error?'1':'0'}};
 async function json(url,opts={}){
  const r=await fetch(url,{cache:'no-store',...opts});let j={};try{j=await r.json()}catch{}
  if(!r.ok)throw Error(j.error||'সার্ভারে সংযোগ হয়নি। লগইন ও সার্ভার পরীক্ষা করুন।');return j;
 }
 async function load(){
  if(location.protocol==='file:'){serverReady=false;loadError='সরাসরি ফাইল খুলে ভিডিও আপলোড করা যায় না। অনুমোদিত অ্যাডমিন START_PGH_WINDOWS.bat চালিয়ে সার্ভারে লগইন করুন।';rows=S().local();return}
  try{
   const j=await json('/api/admin/slides');serverReady=true;configured=!!j.configured;
   rows=configured?j.slides:S().local();if(!Array.isArray(rows))throw Error('Invalid slide list');unused=j.unused||[];loadError='';
  }catch(e){serverReady=false;rows=S().local();loadError='সার্ভার স্লাইড লোড হয়নি। স্থানীয় তালিকা দেখানো হচ্ছে। '+e.message}
 }
 function draw(){
  if(!root)return;
  root.innerHTML=`<div class="slide-head"><div><h2>Homepage Slide Management</h2><p class="muted">ছবি ও ভিডিও যোগ, সাজানো এবং ওয়েবসাইটে প্রকাশ করুন।</p></div><div class="slide-actions"><button class="btn gray" data-action="add-image">＋ Add Image</button><button class="btn" data-action="add-video">＋ Upload MP4 Video</button></div></div>
  <div class="slide-summary"><div><strong>${rows.length}টি স্লাইড</strong> · ${rows.filter(x=>x?.active!==false).length}টি দৃশ্যমান <span class="slide-state">${dirty?'অপ্রকাশিত পরিবর্তন':configured?'সার্ভারে সংরক্ষিত':'প্রাথমিক / স্থানীয় তালিকা'}</span></div><div class="slide-actions"><button class="btn gray" data-action="restore-video">মূল ভিডিও যোগ করুন</button><button class="btn gray" data-action="reload">Load server slides</button>${configured&&S().hasLocal()?'<button class="btn gray" data-action="import">আগের স্থানীয় স্লাইড যোগ করুন</button>':''}<button class="btn" data-action="publish" ${serverReady?'':'disabled'}>Save &amp; Publish</button></div></div>
  <p class="slide-status" data-slide-status role="status" aria-live="polite" data-error="${loadError?'1':'0'}">${E(loadError||'MP4 (H.264), সর্বোচ্চ ২০ MB ও ৬০ সেকেন্ড। আপলোডের পরে Save & Publish করুন।')}</p>
  <div class="slide-records">${rows.map((x,i)=>`<article class="slide-record"><div class="slide-thumb"><img data-image="${E(x.image||'')}" alt=""><span>${S().video(x.video)?'▶ VIDEO':'PHOTO'}</span></div><div class="slide-copy"><strong>${E(x.title||x.title_bn||x.title_en||'Untitled slide')}</strong><small>${x.active===false?'Hidden':'Visible'} · ${S().video(x.video)?'MP4 video':'Image'}${x.id===S().bundled().id?' · Original video':''}</small></div><div class="slide-actions"><button class="btn gray" data-action="up" data-i="${i}" aria-label="Move up" ${i===0?'disabled':''}>↑</button><button class="btn gray" data-action="down" data-i="${i}" aria-label="Move down" ${i===rows.length-1?'disabled':''}>↓</button><button class="btn gray" data-action="edit" data-i="${i}">Edit / Preview</button><button class="btn gray" data-action="toggle" data-i="${i}">${x.active===false?'Show':'Hide'}</button><button class="btn red" data-action="delete" data-i="${i}">Delete</button></div></article>`).join('')||'<p>কোনো স্লাইড নেই। Add Image অথবা Upload MP4 Video বেছে নিন।</p>'}</div>
  ${unused.length?`<details class="slide-unused"><summary>অব্যবহৃত ভিডিও ফাইল (${unused.length})</summary>${unused.map(v=>`<div class="slide-unused-row"><span>${E(v.name)} · ${(v.bytes/1024/1024).toFixed(2)} MB</span><button class="btn red" data-action="purge" data-name="${E(v.name)}">Remove unused</button></div>`).join('')}</details>`:''}
  <dialog class="slide-dialog" data-slide-dialog><div data-dialog-body></div></dialog>`;
  for(const img of root.querySelectorAll('img[data-image]'))showImage(img,img.dataset.image);
  root.onclick=async e=>{const b=e.target.closest('button[data-action]');if(!b||busy)return;const action=b.dataset.action,i=Number(b.dataset.i);
   try{
    if(action==='add-video'||action==='add-image'||action==='edit')edit(action==='edit'?i:-1,action==='add-video'?'video':'image');
    if(action==='restore-video'){const v=S().bundled(),index=rows.findIndex(x=>x.id===v.id||x.video===v.video);if(index>=0){rows[index].active=true;[rows[index],rows[0]]=[rows[0],rows[index]];}else rows.unshift(v);dirty=true;draw();message('মূল ভিডিও প্রথমে বসানো হয়েছে। Save & Publish করুন।')}
    if(action==='up'||action==='down'){const j=i+(action==='up'?-1:1);if(j>=0&&j<rows.length){[rows[i],rows[j]]=[rows[j],rows[i]];dirty=true;draw()}}
    if(action==='toggle'){rows[i].active=rows[i].active===false;dirty=true;draw()}
    if(action==='delete'&&confirm('তালিকা থেকে এই স্লাইড সরাবেন? Save & Publish না করা পর্যন্ত পাবলিক সাইট বদলাবে না।')){rows.splice(i,1);dirty=true;draw()}
    if(action==='reload'&&(!dirty||confirm('অপ্রকাশিত পরিবর্তন বাদ দিয়ে সার্ভার তালিকা লোড করবেন?'))){dirty=false;await load();draw()}
    if(action==='import'){const additions=S().local().filter(x=>!rows.some(y=>y.id===x.id||x.video&&x.video===y.video));rows.push(...additions);dirty=true;draw();message(additions.length+'টি স্থানীয় স্লাইড যোগ হয়েছে। Save & Publish করুন।')}
    if(action==='publish')await publish();
    if(action==='purge'&&confirm('অব্যবহৃত ভিডিও ফাইলটি স্থায়ীভাবে মুছে ফেলবেন?')){await json('/api/slide-video/delete',{method:'POST',headers:{'Content-Type':'application/json','X-PGH-CSRF':csrf()},body:JSON.stringify({name:b.dataset.name})});unused=unused.filter(x=>x.name!==b.dataset.name);draw();message('অব্যবহৃত ভিডিও মুছে ফেলা হয়েছে।')}
   }catch(err){message(err.message,true)}
  };
 }
 function imageOK(s){return /^(?:assets\/sliders\/[a-zA-Z0-9_-]+\.(?:webp|png|jpe?g)|\/uploaded_media\/[a-f0-9]{32}\.webp|https:\/\/[^\s]+|pgh-media:[a-zA-Z0-9.-]+|data:image\/(?:png|jpeg|webp);base64,)/.test(s||'')}
 function showImage(img,src){img.onerror=()=>{img.onerror=null;img.src='assets/sliders/PGH_Slider_01.webp'};if(src?.startsWith('pgh-media:')){PGHMedia.resolve(src).then(v=>img.src=v||'assets/sliders/PGH_Slider_01.webp').catch(()=>img.src='assets/sliders/PGH_Slider_01.webp')}else img.src=imageOK(src)?src:'assets/sliders/PGH_Slider_01.webp'}
 async function asData(blob){return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(',')[1]);r.onerror=()=>reject(Error('ছবি পড়া যায়নি'));r.readAsDataURL(blob)})}
 async function saveImage(blob){if(!blob||blob.size>5*1024*1024||!acceptImage.split(',').includes(blob.type))throw Error('JPG, PNG বা WebP ছবি ৫ MB-এর মধ্যে দিন।');const j=await json('/api/media',{method:'POST',headers:{'Content-Type':'application/json','X-PGH-CSRF':csrf()},body:JSON.stringify({data:await asData(blob)})});return j.url}
 function uploadVideo(file,progress){
  if(!serverReady)throw Error('ভিডিও আপলোডের জন্য সার্ভারে অনুমোদিত অ্যাডমিন লগইন প্রয়োজন।');
  if(!/\.mp4$/i.test(file.name)||file.size>LIMIT||!file.size)throw Error('MP4 ফাইল ২০ MB-এর মধ্যে হতে হবে।');
  return new Promise((resolve,reject)=>{const x=new XMLHttpRequest();x.open('POST','/api/slide-video');x.setRequestHeader('Content-Type','video/mp4');x.setRequestHeader('X-PGH-CSRF',csrf());x.setRequestHeader('X-PGH-Public-Media','approved');x.upload.onprogress=e=>{if(e.lengthComputable)progress(Math.round(e.loaded/e.total*100));};x.timeout=120000;x.onload=()=>{let j={};try{j=JSON.parse(x.responseText)}catch{};if(x.status>=200&&x.status<300&&j.url)resolve(j);else reject(Error(j.error||'ভিডিও আপলোড ব্যর্থ।'))};x.onerror=x.ontimeout=()=>reject(Error('ভিডিও আপলোডে সংযোগ বিচ্ছিন্ন হয়েছে।'));x.send(file)})
 }
 function createPoster(video){
  if(!video.videoWidth||!video.videoHeight||video.readyState<2)return Promise.reject(Error('ভিডিও ফ্রেম লোড হয়নি। আলাদা Poster image দিন।'));
  const canvas=document.createElement('canvas'),scale=Math.min(1,1600/video.videoWidth);canvas.width=Math.round(video.videoWidth*scale);canvas.height=Math.round(video.videoHeight*scale);canvas.getContext('2d').drawImage(video,0,0,canvas.width,canvas.height);
  return new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(Error('Poster তৈরি হয়নি।')),'image/webp',.85));
 }
 function edit(i,kind){
  const existing=i>=0?rows[i]:null,videoType=existing?S().video(existing.video):kind==='video';
  const d=root.querySelector('[data-slide-dialog]'),body=d.querySelector('[data-dialog-body]');let objectURL='',localPoster=null;
  body.innerHTML=`<div class="slide-head"><h2>${existing?'Edit / Preview':'Add Homepage Slide'}</h2><button type="button" class="btn gray" data-close>✕</button></div><form class="form" data-editor>
  <label>স্লাইডের ধরন<select name="kind"><option value="image" ${!videoType?'selected':''}>Image</option><option value="video" ${videoType?'selected':''}>MP4 Video</option></select></label>
  <label>স্লাইড শিরোনাম<input name="title" required maxlength="300" value="${E(existing?.title||'')}"></label>
  <label>বাংলা শিরোনাম<input name="title_bn" maxlength="300" value="${E(existing?.title_bn||'')}"></label><label>English title<input name="title_en" maxlength="300" value="${E(existing?.title_en||'')}"></label>
  <div data-video-input><label>ভিডিও ফাইল নির্বাচন (MP4, H.264, ২০ MB, ৬০ সেকেন্ড)<input type="file" name="videoFile" accept="video/mp4,.mp4"></label><video controls muted playsinline preload="metadata" data-preview aria-label="Video preview"></video><p class="muted" data-video-info></p></div>
  <label data-image-label>ছবি / Poster নির্বাচন (ঐচ্ছিক ভিডিও thumbnail)<input type="file" name="imageFile" accept="${acceptImage}"></label>
  <img data-poster-preview alt="Slide image preview" class="slide-editor-image"><label>বিদ্যমান ছবি / Poster URL<input name="image" maxlength="300" value="${E(existing?.image&&!existing.image.startsWith('data:')?existing.image:'')}"></label>
  <label class="slide-check"><input type="checkbox" name="active" ${existing?.active!==false?'checked':''}> হোমপেজে দেখান (Publish করার পরে)</label>
  <label class="slide-check" data-approval><input type="checkbox" name="approved"> শুধু অনুমোদিত পাবলিক প্রচারমূলক ছবি/ভিডিও; রোগীর ব্যক্তিগত তথ্য নেই।</label>
  <progress max="100" value="0" hidden data-progress></progress><p data-editor-status role="status" aria-live="polite"></p>
  <button class="btn" type="submit">Save Slide</button></form>`;
  const f=body.querySelector('form'),v=body.querySelector('video'),poster=body.querySelector('[data-poster-preview]'),status=body.querySelector('[data-editor-status]'),progress=body.querySelector('progress'),submit=f.querySelector('button[type=submit]');
  const cleanup=()=>{v.pause();v.removeAttribute('src');v.load();if(objectURL)URL.revokeObjectURL(objectURL);if(localPoster)URL.revokeObjectURL(localPoster)};
  d.addEventListener('close',cleanup,{once:true});
  body.querySelector('[data-close]').onclick=()=>{if(!busy)d.close()};d.oncancel=e=>{if(busy)e.preventDefault()};
  function refresh(){const isVideo=f.elements.namedItem("kind").value==='video';body.querySelector('[data-video-input]').hidden=!isVideo;body.querySelector('[data-approval]').hidden=false;if(!isVideo)v.pause();}
  f.elements.namedItem("kind").onchange=refresh;refresh();showImage(poster,existing?.image);
  if(existing&&S().video(existing.video))v.src=existing.video==='assets/sliders/PGH_Homepage_1222.mp4'?existing.video+'?v=20261223sound':existing.video;
  f.elements.namedItem("videoFile").onchange=()=>{const file=f.elements.namedItem("videoFile").files[0];if(!file)return;if(!/\.mp4$/i.test(file.name)||file.size>LIMIT){status.textContent='সঠিক MP4, সর্বোচ্চ ২০ MB নির্বাচন করুন।';f.elements.namedItem("videoFile").value='';return}if(objectURL)URL.revokeObjectURL(objectURL);objectURL=URL.createObjectURL(file);v.src=objectURL;v.load();status.textContent='ভিডিও প্রিভিউ লোড হচ্ছে…'};
  v.onloadeddata=()=>{body.querySelector('[data-video-info]').textContent=v.videoWidth+' × '+v.videoHeight+' · '+v.duration.toFixed(1)+' sec';status.textContent='ভিডিও প্রস্তুত।';if(v.duration>60)status.textContent='ভিডিও ৬০ সেকেন্ডের মধ্যে হতে হবে।'};
  v.onerror=()=>{status.textContent='ভিডিও প্রিভিউ সম্ভব হয়নি। H.264 MP4 ব্যবহার করুন।'};
  f.elements.namedItem("imageFile").onchange=()=>{const file=f.elements.namedItem("imageFile").files[0];if(!file)return;if(localPoster)URL.revokeObjectURL(localPoster);localPoster=URL.createObjectURL(file);poster.src=localPoster};
  f.onsubmit=async e=>{e.preventDefault();if(busy)return;busy=true;submit.disabled=true;try{
   const kind=f.elements.namedItem("kind").value,file=f.elements.namedItem("videoFile").files[0],img=f.elements.namedItem("imageFile").files[0];
   if((file||img||!existing)&&!f.elements.namedItem("approved").checked)throw Error('প্রকাশের অনুমোদন নিশ্চিত করুন।');
   let image=f.elements.namedItem("image").value.trim()||existing?.image||'',video=kind==='video'?(existing?.video||''):'';
   if(kind==='video'&&file){if(!serverReady)throw Error(loadError||'সার্ভার লগইন প্রয়োজন।');if(!v.videoWidth||!Number.isFinite(v.duration)||v.duration>60||v.error)throw Error('প্রিভিউতে চালানো যায় এমন ৬০ সেকেন্ডের H.264 ভিডিও নির্বাচন করুন।');
    const posterBlob=img||await createPoster(v);status.textContent='ভিডিও আপলোড হচ্ছে…';progress.hidden=false;const j=await uploadVideo(file,n=>{progress.value=n;status.textContent='ভিডিও আপলোড '+n+'%';});video=j.url;status.textContent='Poster সংরক্ষণ হচ্ছে…';image=await saveImage(posterBlob);
   }else if(img){image=serverReady?await saveImage(img):await PGHMedia.put(img)}
   if(kind==='video'&&!S().video(video))throw Error('MP4 ভিডিও ফাইল নির্বাচন করুন।');
   if(!image||!imageOK(image))throw Error('একটি বৈধ ছবি বা ভিডিও Poster নির্বাচন করুন।');
   const item={id:existing?.id||'slide-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(16).slice(2)),title:f.elements.namedItem("title").value.trim(),title_bn:f.elements.namedItem("title_bn").value.trim(),title_en:f.elements.namedItem("title_en").value.trim(),image,video,active:f.elements.namedItem("active").checked};if(i>=0)rows[i]=item;else rows.unshift(item);
   dirty=true;d.close();draw();message('স্লাইড প্রস্তুত। হোমপেজে প্রকাশ করতে Save & Publish করুন।');
  }catch(err){status.textContent=err.message;progress.hidden=true}finally{busy=false;submit.disabled=false}};
  d.showModal();
 }
 async function publish(){
  if(!serverReady)throw Error(loadError||'সার্ভার সংযোগ প্রয়োজন।');if(!confirm('অনুমোদিত স্লাইডের বর্তমান তালিকা হোমপেজে প্রকাশ করবেন?'))return;
  busy=true;root.querySelectorAll('button').forEach(b=>b.disabled=true);
  try{
   // Convert browser-only legacy photos to authenticated server media. No records are silently removed.
   const next=[];let n=0;
   for(const x of rows){let image=x.image||'';n++;message('স্লাইড যাচাই হচ্ছে '+n+' / '+rows.length);
    if(image.startsWith('pgh-media:')){const blob=await PGHMedia.get(image);if(!blob)throw Error('পুরোনো ছবি পাওয়া যায়নি: '+(x.title||x.id)+'. আবার ছবি আপলোড করুন।');image=await saveImage(blob)}
    else if(image.startsWith('data:image/')){const blob=await (await fetch(image)).blob();image=await saveImage(blob)}
    if(!image)throw Error('ছবি অনুপস্থিত: '+(x.title||x.id)+'. Edit করে ছবি যোগ করুন।');
    next.push({id:x.id,title:x.title||x.title_bn||x.title_en||'Hospital slide',title_bn:x.title_bn||'',title_en:x.title_en||'',image,video:x.video||'',active:x.active!==false});
   }
   await json('/api/content',{method:'POST',headers:{'Content-Type':'application/json','X-PGH-CSRF':csrf()},body:JSON.stringify({content:{pgh_v3_slides:JSON.stringify(next)}})});
   rows=next;S().save(next);dirty=false;configured=true;await load();
  }finally{busy=false;draw()}
  message('সফলভাবে প্রকাশিত। হোমপেজ নতুন করে খুললে স্লাইড দেখা যাবে।');
 }
 async function open(el){root=el;if(rows===null){root.innerHTML='<p>স্লাইড লোড হচ্ছে…</p>';await load()}if(document.querySelector('[data-tab=slides]')?.classList.contains('active'))draw()}
 return {open};
})();
