"""Apply rule corrections to retained history; manual reviews are separate."""
from refresh import DATA,load,atomic,seal,NOW
from classify import classify
from deduplicate import deduplicate

snapshot=load(DATA/'snapshot.json',{'records':[]})
for r in snapshot['records']:r.update(classify(r['title'],r.get('description',''),r['supplier'],r.get('categories','')))
snapshot['records'],count=deduplicate(snapshot['records'])
snapshot['records'].sort(key=lambda r:(r['awardDate'],r['id']),reverse=True)
snapshot['deduplication']={'legacyMigrationDuplicatesMerged':sum(max(0,len(set(r.get('alternateRecordIds',[])))-1) for r in snapshot['records']),'method':'OCDS + notice UUID + supplier + original award evidence; migrated/legacy copies retain alias IDs.'}
for s in snapshot['sources']:
    s['recordCount']=sum(r['source']==('SEAO' if s['id']=='seao' else 'NL PPA') for r in snapshot['records'])
    if s['id']=='seao':
        import re
        ends=[m[1] for name in s.get('processedResources',[]) for m in re.findall(r'(\d{8})_(\d{8})',name)]
        if ends:
            last=max(ends);s['coverageEnd']=last[:4]+'-'+last[4:6]+'-'+last[6:]
    elif s['id']=='nl-ppa':
        import re
        s['reportingPeriods']=sorted(set(y for url in s.get('discoveredPdfs',[]) for y in re.findall(r'202[1-6]',url)))
snapshot['lastSuccessfulRefresh']=max((s.get('lastSuccess') or '' for s in snapshot['sources']),default='') or None
snapshot['generatedAt']=NOW();atomic(DATA/'snapshot.json',seal(snapshot))
print('Reclassified',len(snapshot['records']),'records; merged',count,'verified legacy/migrated duplicates.')
