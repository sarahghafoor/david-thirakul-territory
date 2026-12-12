import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {ACCOUNTS,qualifying,sumAwards,softwareOnly,groupAwards,effectiveRecord,renewable,endDate,openRfx,priorityScore} from '../public/model.mjs';
import {checksum,validateSnapshot,validateIntelligence} from '../public/schema.mjs';
const snapshot=JSON.parse(await readFile(new URL('../data/snapshot.json',import.meta.url),'utf8'));
const intelligence=JSON.parse(await readFile(new URL('../data/intelligence.json',import.meta.url),'utf8'));
test('Actual procurement snapshot validates and reconciles with its Python checksum',async()=>{
  assert.equal(validateSnapshot(snapshot),snapshot);assert.equal(await checksum(snapshot),snapshot.checksum);
  assert.ok(snapshot.records.length>1000);assert.equal(new Set(snapshot.records.map(r=>r.id)).size,snapshot.records.length);
});
test('All five account partitions reconcile with the territory',()=>{
  const all=qualifying(snapshot.records);const parts=ACCOUNTS.flatMap(a=>qualifying(snapshot.records,{},a.id));
  assert.equal(parts.length,all.length);assert.equal(sumAwards(parts),sumAwards(all));
  for(const a of ACCOUNTS)assert.ok(snapshot.records.some(r=>r.account===a.id),a.name+' has actual source records');
});
test('Supplier and purchase-type totals reconcile to original awards',()=>{
  const rs=qualifying(snapshot.records);const total=sumAwards(rs);
  for(const key of ['supplier','purchaseType'])assert.ok(Math.abs(groupAwards(rs,key).reduce((sum,g)=>sum+g.value,0)-total)<0.01);
  assert.ok(softwareOnly(rs).every(r=>r.purchaseType==='Software / licensing'));
});
test('The user-specified SAAQ Gartner assessment is advisory and not renewable software',()=>{
  const r=snapshot.records.find(r=>r.sourceUrl.includes('a8a7017a-816f-431a-b493-87b77fda370d'));
  assert.ok(r);assert.match(r.supplier,/GARTNER/i);assert.equal(r.purchaseType,'Advisory / assessment');
  assert.equal(softwareOnly([r]).length,0);assert.equal(renewable([r]).length,0);
});
test('Manual decisions are applied separately across consecutive snapshots',()=>{
  const r=snapshot.records.find(r=>r.relevance==='Needs review');const reviews={[r.id]:{decision:'include',purchaseType:'Software / licensing',solutionAreas:['Human capital management']}};
  const first=effectiveRecord(r,reviews);const second=effectiveRecord({...r,reportedContractValue:r.originalAwardValue+100},reviews);
  assert.equal(second.relevance,'Confirmed');assert.deepEqual(second.solutionAreas,first.solutionAreas);assert.equal(r.relevance,'Needs review');
  assert.equal(effectiveRecord(r,{[r.id]:{decision:'exclude'}}).relevance,'Out of scope');
});
test('Unknown terms produce no dates; published dates take precedence over estimates',()=>{
  const r=snapshot.records.find(r=>!r.endDate&&!r.term);assert.equal(endDate(r).date,null);
  const dated=snapshot.records.find(r=>r.endDate);assert.ok(dated);assert.equal(endDate(dated).date,dated.endDate);
  const estimated={...r,term:'12 months',awardDate:'2026-01-31',startDate:null};assert.deepEqual(endDate(estimated),{date:'2027-01-31',method:'Estimated using award date as a proxy'});
});
test('Open RFx filtering rejects expired, cancelled and unclassified notices by default',()=>{
  const now=new Date('2026-12-11T12:00:00Z');const r={id:'test-only',closingDate:'2026-12-12T12:00:00Z',status:'Open',solutionAreas:['ERP and financial management']};
  assert.equal(openRfx([r],now).length,1);assert.equal(openRfx([{...r,closingDate:'2026-12-10T12:00:00Z'}],now).length,0);
  assert.equal(openRfx([{...r,status:'Cancelled'}],now).length,0);assert.equal(openRfx([{...r,broad:true,solutionAreas:[]}],now).length,0);
  assert.equal(openRfx([{...r,broad:true,solutionAreas:[]}],now,true).length,1);
});
test('Actual strategic signals retain distinct facts, hypotheses and valid component scores',async()=>{
  validateIntelligence(intelligence);assert.equal(await checksum(intelligence),intelligence.checksum);
  for(const s of intelligence.signals){assert.ok(s.facts.length&&s.hypothesis);assert.ok(priorityScore(s)>=0&&priorityScore(s)<=100);}
  assert.ok(ACCOUNTS.every(a=>intelligence.signals.some(s=>s.account===a.id)));
});
test('Migrated awards preserve manual decisions stored under legacy alias IDs',()=>{
  const record=snapshot.records.find(r=>r.alternateRecordIds?.length>1);assert.ok(record);
  const alias=record.alternateRecordIds.find(id=>id!==record.id);const review={id:alias,decision:'exclude'};
  assert.equal(effectiveRecord(record,{[alias]:review}).relevance,'Out of scope');
});
test('Identical legacy and migrated copies are consolidated in the actual snapshot',()=>{
  const r=snapshot.records.filter(r=>r.ocid==='ocds-ec9k95-1790358'&&r.supplier==='SAP CANADA INC.'&&r.awardDate==='2023-12-20');
  assert.equal(r.length,1);assert.ok(r[0].alternateRecordIds.length>=2);
});
