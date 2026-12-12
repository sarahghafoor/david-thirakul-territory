import {ACCOUNTS,AREAS,PURCHASE_TYPES,SCORE_LIMITS} from './model.mjs';
export function canonical(value) {
  if(Array.isArray(value)) return '['+value.map(canonical).join(',')+']';
  if(value&&typeof value==='object') return '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}';
  return JSON.stringify(value);
}
export async function checksum(value) {
  const {checksum:ignored,...payload}=value;
  return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(payload))))].map(b=>b.toString(16).padStart(2,'0')).join('');
}
const requireValue=(condition,message)=>{if(!condition)throw new Error(message);};
const url=value=>typeof value==='string'&&/^https:\/\//.test(value);
const account=id=>ACCOUNTS.some(a=>a.id===id);
export function validateSnapshot(value) {
  requireValue(value.schemaVersion===1&&Array.isArray(value.records)&&Array.isArray(value.sources),'Invalid snapshot schema');
  requireValue(Number.isFinite(Date.parse(value.generatedAt)),'Invalid generation timestamp');
  const ids=new Set();
  for(const r of value.records) {
    requireValue(typeof r.id==='string'&&r.id.length<=240&&!ids.has(r.id),'Invalid or duplicate record ID'); ids.add(r.id);
    requireValue(account(r.account)&&url(r.sourceUrl),'Invalid account or source URL');
    requireValue(Number.isFinite(r.originalAwardValue)&&r.originalAwardValue>10000,'Invalid original award value');
    requireValue(/^\d{4}-\d{2}-\d{2}$/.test(r.awardDate)&&r.awardDate>='2021-01-01','Invalid award date');
    requireValue(typeof r.supplier==='string'&&typeof r.buyer==='string'&&typeof r.title==='string','Missing award fields');
    requireValue(PURCHASE_TYPES.includes(r.purchaseType)&&Array.isArray(r.solutionAreas)&&r.solutionAreas.every(a=>AREAS.includes(a)),'Invalid classification');
    requireValue(['Confirmed','Likely relevant','Needs review','Out of scope'].includes(r.relevance),'Invalid relevance');
  }
  return value;
}
export function validateIntelligence(value) {
  requireValue(value.schemaVersion===1&&Array.isArray(value.signals)&&Array.isArray(value.rfx)&&Array.isArray(value.sources),'Invalid intelligence schema');
  const ids=new Set();
  for(const s of value.signals) {
    requireValue(typeof s.id==='string'&&!ids.has(s.id)&&account(s.account)&&url(s.sourceUrl),'Invalid or duplicate strategic signal'); ids.add(s.id);
    requireValue(Array.isArray(s.facts)&&s.facts.length>0&&typeof s.hypothesis==='string'&&typeof s.title==='string','Facts and hypothesis must be separate');
    requireValue(Array.isArray(s.solutionAreas)&&s.solutionAreas.every(a=>AREAS.includes(a)),'Invalid signal capability');
    for(const [key,max] of Object.entries(SCORE_LIMITS)) requireValue(Number.isInteger(s.scoring?.[key]?.points)&&s.scoring[key].points>=0&&s.scoring[key].points<=max&&typeof s.scoring[key].reason==='string','Invalid scoring component');
  }
  ids.clear();
  for(const n of value.rfx) {
    requireValue(typeof n.id==='string'&&!ids.has(n.id)&&account(n.account)&&url(n.sourceUrl)&&Number.isFinite(Date.parse(n.closingDate))&&typeof n.status==='string','Invalid RFx'); ids.add(n.id);
  }
  return value;
}
export function validateReview(value) {
  requireValue(typeof value.id==='string'&&value.id.length<=240,'Invalid review ID');
  requireValue(['include','exclude','reset'].includes(value.decision),'Invalid review decision');
  if(value.purchaseType) requireValue(PURCHASE_TYPES.includes(value.purchaseType),'Invalid purchase type');
  if(value.solutionAreas) requireValue(Array.isArray(value.solutionAreas)&&value.solutionAreas.every(a=>AREAS.includes(a)),'Invalid solution area');
  requireValue(!value.note||typeof value.note==='string'&&value.note.length<=3000,'Invalid review note');
  return {id:value.id,decision:value.decision,purchaseType:value.purchaseType||null,solutionAreas:value.solutionAreas||null,note:value.note||'',updatedAt:new Date().toISOString()};
}
