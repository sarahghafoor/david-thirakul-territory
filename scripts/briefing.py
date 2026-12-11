"""Generate an evidence-based Monday briefing as a GitHub workflow summary."""
import datetime as dt, json, os
from pathlib import Path
from zoneinfo import ZoneInfo
from refresh import DATA

def briefing():
    p=DATA/'intelligence.json';s=DATA/'snapshot.json'
    intelligence=json.loads(p.read_text());snapshot=json.loads(s.read_text())
    today=dt.datetime.now(ZoneInfo('America/Toronto'));one_week=(today-dt.timedelta(days=7)).isoformat()
    names={'saaq':'SAAQ','sante-quebec':'Santé Québec','mcn':'MCN','gov-nl':'Government of NL','nl-health':'NL Health Services'}
    lines=['# Territory briefing · '+today.strftime('%Y-%m-%d'),'','Research priorities, not deal forecasts.','', '## New strategic signals','']
    new=[x for x in intelligence['signals'] if (x.get('discoveredAt') or '')>=one_week]
    lines += ['- ['+x['title']+']('+x['sourceUrl']+')' for x in new] or ['No newly verified signals in the last seven days.']
    lines += ['', '## Open RFX matches','']
    notices=[n for n in intelligence['rfx'] if n['closingDate']>today.isoformat() and not n.get('broad')]
    lines += ['- ['+n['title']+']('+n['sourceUrl']+') · closes '+n['closingDate'] for n in notices] or ['No verified open matches in the connected feed; consult coverage for unavailable sources.']
    lines += ['', '## Upcoming published expirations','']
    expiries=[r for r in snapshot['records'] if r.get('endDate') and today.strftime('%Y-%m-%d')<=r['endDate']<=(today+dt.timedelta(days=365)).strftime('%Y-%m-%d') and r['purchaseType'] in ['Software / licensing','Support / maintenance / hosting','Implementation / integration','Mixed software and services'] and r['relevance'] in ['Confirmed','Likely relevant']]
    lines += ['- ['+r['title']+']('+r['sourceUrl']+') · '+r['endDate']+' · '+r['dateMethodology'] for r in expiries[:15]] or ['No published expirations in the next 12 months. Unknown terms need account verification.']
    lines += ['', '## Five recommended account actions','']
    for id,name in names.items():
        signals=sorted([x for x in intelligence['signals'] if x['account']==id],key=lambda s:sum(v['points'] for v in s['scoring'].values()),reverse=True)
        lines.append('- **'+name+'**: '+(signals[0]['nextAction']+' [Evidence]('+signals[0]['sourceUrl']+')' if signals else 'Verify current modernization priorities and resolve source-coverage gaps before proposing a solution.'))
    lines += ['', '## Coverage','']
    lines += ['- '+x['name']+': '+x.get('status','unknown') for x in snapshot['sources']+intelligence['sources'] if x.get('status')!='ok']
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    text=briefing(); (DATA/'territory-briefing.md').write_text(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:f.write(text)
    print('Territory briefing written; no messages sent.')
