export const ACCOUNTS = [
  {id:'saaq',name:'SAAQ',full:'Société de l’assurance automobile du Québec',region:'Québec'},
  {id:'sante-quebec',name:'Santé Québec',full:'Santé Québec and integrated institutions',region:'Québec'},
  {id:'mcn',name:'MCN',full:'Ministère de la Cybersécurité et du Numérique',region:'Québec'},
  {id:'gov-nl',name:'Government of NL',full:'Government of Newfoundland and Labrador',region:'Newfoundland and Labrador'},
  {id:'nl-health',name:'NL Health Services',full:'Newfoundland and Labrador Health Services',region:'Newfoundland and Labrador'},
];
export const TABS=['Territory overview','Opportunity radar','Renewal calendar','Open RFXs','Technology footprint','Contract awards','Supplier activity','Advisory signals','Spending analysis','Needs review','Sources & coverage'];
export const SOFTWARE_TYPES=['Software / licensing','Support / maintenance / hosting','Implementation / integration','Mixed software and services'];
export const PURCHASE_TYPES=[...SOFTWARE_TYPES,'Advisory / assessment','Staffing / professional services','Unclear purchase type'];
export const AREAS=['ERP and financial management','Human capital management','Procurement and supplier management','Travel, expense and invoice management','Data, analytics and business platforms','Customer and citizen experience','Supply chain and logistics','Enterprise asset management','Business process transformation','Digital adoption','External workforce management','Business AI','Sustainability and ESG','Industry-specific solutions'];
export function effectiveRecord(record,reviews={}) {
  const review=reviews[record.id]||(record.alternateRecordIds||[]).map(id=>reviews[id]).find(Boolean);
  if(!review) return record;
  return {...record,...(review.purchaseType?{purchaseType:review.purchaseType}:{}),...(review.solutionAreas?{solutionAreas:review.solutionAreas}:{}),relevance:review.decision==='include'?'Confirmed':review.decision==='exclude'?'Out of scope':record.relevance,manualReview:review};
}
export function qualifying(records,reviews={},account='all') {
  return records.map(r=>effectiveRecord(r,reviews)).filter(r=>(account==='all'||r.account===account)&&['Confirmed','Likely relevant'].includes(r.relevance));
}
export function sumAwards(records) {return records.reduce((v,r)=>v+(!r.isAmendmentDisclosure&&r.currency==='CAD'&&Number.isFinite(r.originalAwardValue)?Math.round(r.originalAwardValue*100):0),0)/100;}
export function softwareOnly(records) {return records.filter(r=>!r.isAmendmentDisclosure&&r.purchaseType==='Software / licensing');}
export function renewable(records) {return records.filter(r=>!r.isAmendmentDisclosure&&SOFTWARE_TYPES.includes(r.purchaseType)&&!['cancelled','terminated'].includes(r.contractStatus));}
export function endDate(record) {
  if(record.endDate) return {date:record.endDate,method:record.dateMethodology||'Published contract end date'};
  const term=String(record.term||'').match(/^(\d+)\s+(days?|months?|years?|jours?|mois|ans?)$/i);
  if(!term) return {date:null,method:'Unknown'};
  const start=record.startDate||record.awardDate;
  if(!start) return {date:null,method:'Unknown'};
  const d=new Date(start+'T12:00:00Z'); const count=Number(term[1]);
  if(/day|jour/i.test(term[2])) d.setUTCDate(d.getUTCDate()+count);
  else {
    const day=d.getUTCDate(); d.setUTCDate(1);
    d.setUTCMonth(d.getUTCMonth()+count*(/year|an/i.test(term[2])?12:1));
    const last=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate();
    d.setUTCDate(Math.min(day,last));
  }
  return {date:d.toISOString().slice(0,10),method:record.startDate?'Calculated from published commencement and term':'Estimated using award date as a proxy'};
}
export function renewalSignals(records,now=new Date(),months=12) {
  const today=now.toISOString().slice(0,10), horizon=new Date(now); horizon.setUTCMonth(horizon.getUTCMonth()+months);
  return renewable(records).map(r=>({...r,expiry:endDate(r)})).filter(r=>r.expiry.date&&r.expiry.date>=today&&r.expiry.date<=horizon.toISOString().slice(0,10)).sort((a,b)=>a.expiry.date.localeCompare(b.expiry.date));
}
export function openRfx(notices,now=new Date(),broad=false) {
  return notices.filter(n=>Number.isFinite(Date.parse(n.closingDate))&&Date.parse(n.closingDate)>now.getTime()&&/open|active|ouvert|actif/i.test(n.status||'')&&!/closed|cancel|ferme|annule/i.test(n.status||'')&&(broad||!n.broad)&&((n.solutionAreas||[]).length||broad));
}
export const SCORE_LIMITS={fit:30,timing:25,funding:20,need:15,source:10};
export function priorityScore(signal) {return Object.entries(SCORE_LIMITS).reduce((sum,[key,max])=>sum+Math.max(0,Math.min(max,Number(signal.scoring?.[key]?.points)||0)),0);}
export function priorityLabel(score) {return score>=80?'High priority':score>=60?'Investigate':'Monitor';}
export function groupAwards(records,key) {
  const groups=new Map();
  for(const r of records) {
    const k=r[key]||'Not disclosed'; const g=groups.get(k)||{name:k,records:[],valueCents:0,count:0};
    g.records.push(r); g.count++; if(!r.isAmendmentDisclosure&&r.currency==='CAD') g.valueCents+=Math.round(r.originalAwardValue*100); groups.set(k,g);
  }
  return [...groups.values()].map(g=>({...g,value:g.valueCents/100})).sort((a,b)=>b.value-a.value);
}
export function signalFilter(signals,account='all') {return signals.filter(s=>account==='all'||s.account===account).sort((a,b)=>priorityScore(b)-priorityScore(a));}
