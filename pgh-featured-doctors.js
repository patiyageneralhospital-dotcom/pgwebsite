/* Featured presentation order is independent of the full department directory. */
(()=>{
 'use strict';
 const key='pgh_v3_featured_doctors';
 const defaults=['doc_1795313737898','doc_1795314852459','doc_1795319788794','doc_1795316247920','doc_1795316620341','pgh-doctor-2026-031'];
 const eligible=d=>d&&d.active!==false&&!['draft','hidden'].includes(d.publication_status);
 const normalize=ids=>Array.isArray(ids)?[...new Set(ids.filter(id=>typeof id==='string'&&id.trim()))].slice(0,6):null;
 function get(){if(Array.isArray(window.PGH_SERVER_FEATURED))return normalize(window.PGH_SERVER_FEATURED);try{return normalize(JSON.parse(localStorage.getItem(key)))??[...defaults]}catch{return [...defaults]}}
 function select(rows,ids=get()){const byId=new Map(rows.filter(eligible).map(d=>[d.id,d]));return (normalize(ids)||defaults).map(id=>byId.get(id)).filter(Boolean)}
 window.PGHFeatured={key,defaults:[...defaults],eligible,normalize,get,select};
})();
