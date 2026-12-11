"""Reconcile SEAO legacy/migrated identifiers using identical original award evidence."""
import collections, datetime as dt, re
from classify import fold

def deduplicate(records):
    groups=collections.defaultdict(list);other=[]
    for r in records:
        match=re.search(r'ItemId=([0-9a-f-]{36})',r['sourceUrl'],re.I)
        if r['source']!='SEAO' or not match:other.append(r);continue
        key=(r['ocid'],match.group(1).lower(),fold(r['supplier']),r['awardDate'],r['originalAwardValue'],r['currency'])
        groups[key].append(r)
    result=other;deduped=0
    for rows in groups.values():
        legacy=any('seao.ca/' in r['sourceUrl'] or any('seao.ca/' in u for u in r.get('originalSourceUrls',[])) for r in rows)
        current=any('seao.gouv.qc.ca/' in r['sourceUrl'] for r in rows)
        if len(rows)>1 and legacy and current:
            selected=max(rows,key=lambda r:('seao.gouv.qc.ca/' in r['sourceUrl'],r.get('releaseDate') or ''))
            originals=[r for r in rows if 'seao.ca/' in r['sourceUrl'] or r.get('migrationDeduplication')]
            canonical=min(originals,key=lambda r:(r.get('releaseDate') or '',r['id']))
            ids=sorted(set([r['id'] for r in rows]+[id for r in rows for id in r.get('alternateRecordIds',[])]))
            urls=sorted(set([r['sourceUrl'] for r in rows]+[url for r in rows for url in r.get('originalSourceUrls',[])]))
            selected={**selected,'id':canonical['id'],'alternateRecordIds':ids,'originalSourceUrls':urls,
                'alternateAwardIds':sorted(set([r['awardId'] for r in rows]+[id for r in rows for id in r.get('alternateAwardIds',[])])),
                'migrationDeduplication':'Identical OCDS process, notice ItemId, actual supplier, award date, currency and original award value in legacy and migrated SEAO records.'}
            result.append(selected);deduped+=len(rows)-1
        else:result.extend(rows)
    return result,deduped
