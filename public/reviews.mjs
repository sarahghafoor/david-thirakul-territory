import {validateReview} from './schema.mjs';
const DATABASE='public-sector-account-intelligence';
const scope=()=>new URL('.',location.href).pathname;
function database(){return new Promise((resolve,reject)=>{const request=indexedDB.open(DATABASE,1);request.onupgradeneeded=()=>{const store=request.result.createObjectStore('reviews',{keyPath:'key'});store.createIndex('scope','scope');};request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(new Error('Browser review storage is unavailable.'));});}
function reviewValues(rows){const values={};for(const {key,scope:ignored,...review} of rows)values[review.id]=review;return values;}
export async function readReviews(){
  const db=await database();
  const rows=await new Promise((resolve,reject)=>{
    const tx=db.transaction('reviews','readonly');const request=tx.objectStore('reviews').getAll();
    tx.oncomplete=()=>{db.close();resolve(request.result);};
    tx.onerror=()=>{db.close();reject(new Error('Browser review storage could not be read.'));};
  });
  const current=rows.filter(r=>r.scope===scope());const legacy=rows.filter(r=>r.scope!==scope());
  if(!legacy.length||new Set(legacy.map(r=>r.scope)).size!==1)return reviewValues(current);
  // A renamed Pages folder shares this origin and dedicated database. Preserve its reviews atomically.
  const merged=new Map(legacy.map(r=>[r.id,r]));for(const r of current)merged.set(r.id,r);
  const migrationDb=await database();
  await new Promise((resolve,reject)=>{
    const tx=migrationDb.transaction('reviews','readwrite');const store=tx.objectStore('reviews');
    for(const r of merged.values())store.put({...r,key:scope()+':'+r.id,scope:scope()});
    for(const r of legacy)store.delete(r.key);
    tx.oncomplete=()=>{migrationDb.close();resolve();};
    tx.onerror=()=>{migrationDb.close();reject(new Error('Review migration failed; existing decisions were retained.'));};
  });
  return reviewValues([...merged.values()]);
}
export async function writeReview(input){const review=validateReview(input);const db=await database();return new Promise((resolve,reject)=>{const tx=db.transaction('reviews','readwrite');const store=tx.objectStore('reviews');const key=scope()+':'+review.id;if(review.decision==='reset')store.delete(key);else store.put({...review,key,scope:scope()});tx.oncomplete=()=>{db.close();resolve({ok:true,review});};tx.onerror=()=>{db.close();reject(new Error('Review could not be saved in this browser.'));};});}
export async function importReviews(input){if(input.schemaVersion!==1||!input.reviews||typeof input.reviews!=='object')throw new Error('Invalid review backup.');const values=(Array.isArray(input.reviews)?input.reviews:Object.values(input.reviews)).map(validateReview);const db=await database();return new Promise((resolve,reject)=>{const tx=db.transaction('reviews','readwrite');const store=tx.objectStore('reviews');for(const review of values){const key=scope()+':'+review.id;if(review.decision==='reset')store.delete(key);else store.put({...review,key,scope:scope()});}tx.oncomplete=()=>{db.close();resolve(values.length);};tx.onerror=()=>{db.close();reject(new Error('Review import failed; no partial import was saved.'));};});}
export function downloadReviews(reviews){const url=URL.createObjectURL(new Blob([JSON.stringify({schemaVersion:1,exportedAt:new Date().toISOString(),reviews},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='territory-manual-reviews.json';a.click();URL.revokeObjectURL(url);}
