#!/usr/bin/env python3
"""Official-source ingestion; atomic snapshots; no synthetic fallback records."""
import argparse, concurrent.futures, csv, datetime as dt, gzip, hashlib, io, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import urljoin, urlparse
from classify import account_for, classify, fold, AREAS

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.cache'
DATA=ROOT/'data'
SEAO='https://www.donneesquebec.ca/recherche/api/3/action/package_show?id=systeme-electronique-dappel-doffres-seao'
CANADA='https://open.canada.ca/data/api/3/action/resource_show?id=5870de7c-86fe-4d05-8d73-cd412e12fdeb'
NOW=lambda: dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00','Z')

def fetch(url, fresh=False, suffix=''):
    CACHE.mkdir(exist_ok=True)
    dest=CACHE/(hashlib.sha256(url.encode()).hexdigest()+suffix)
    if dest.exists() and not fresh: return dest
    tmp=dest.with_suffix('.part')
    p=subprocess.run(['curl','-sSL','--fail','--compressed','--retry','2','--max-time','180',url,'-o',str(tmp)],capture_output=True,text=True)
    if p.returncode: raise RuntimeError('Source download failed: '+p.stderr.strip()[:200])
    tmp.replace(dest)
    return dest

def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default

def atomic(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')))
    tmp.replace(path)

def envelope(kind, records, sources):
    key='records' if kind=='snapshot' else 'signals'
    value={'schemaVersion':1,'generatedAt':NOW(),key:records,'sources':sources}
    if kind=='intelligence': value['rfx']=[]
    return value

def seal(value):
    # SHA-256 of canonical JSON payload (all keys except checksum).
    def numbers(v):
        if isinstance(v,float) and v.is_integer(): return int(v)
        if isinstance(v,list): return [numbers(x) for x in v]
        if isinstance(v,dict): return {k:numbers(x) for k,x in v.items()}
        return v
    normalized=numbers(value); value.clear(); value.update(normalized)
    value.pop('checksum',None)
    value['checksum']=hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return value

def validate_snapshot(value):
    ids=set()
    for r in value['records']:
        if r['id'] in ids: raise ValueError('Duplicate stable record identifier')
        ids.add(r['id'])
        if not r.get('sourceUrl','').startswith('https://'): raise ValueError('Missing government evidence URL')
        if r['originalAwardValue']<=10000 or r['awardDate']<'2021-01-01': raise ValueError('Award outside reporting threshold')
        if r['account'] not in ['saaq','sante-quebec','mcn','gov-nl','nl-health']: raise ValueError('Unknown account')

def date(value): return str(value)[:10] if value else None

def normalize(release):
    buyer=release.get('buyer',{}).get('name','')
    account=account_for(buyer)
    if not account: return []
    tender=release.get('tender',{})
    title=tender.get('title','')
    description=tender.get('description','')
    categories='; '.join(str(i.get('description',''))+' '+str(i.get('classification',{}).get('description','')) for i in tender.get('items',[]))
    documents=tender.get('documents',[])+release.get('documents',[])
    url=next((d['url'] for d in documents if any(host in d.get('url','') for host in ['seao.gouv.qc.ca/','seao.ca/'])),'')
    if not url: return []
    rows=[]
    for award in release.get('awards',[]):
        value=award.get('value',{}); amount=value.get('amount')
        award_date=date(award.get('date'))
        if not isinstance(amount,(int,float)) or amount<=10000 or not award_date or award_date<'2021-01-01': continue
        contract=next((c for c in release.get('contracts',[]) if str(c.get('awardID'))==str(award.get('id'))),{})
        suppliers=award.get('suppliers',[])
        supplier='; '.join(s.get('name','') for s in suppliers) or 'Not disclosed'
        classification=classify(title,description,supplier,categories)
        # Out-of-scope counts remain visible in the coverage manifest; retain candidate records only.
        period=contract.get('period',{})
        end=date(period.get('endDate')); start=date(period.get('startDate'))
        methodology='Published contract end date' if end else 'Unknown'
        term=period.get('durationInDays')
        if not end and term and start:
            try:
                end=(dt.date.fromisoformat(start)+dt.timedelta(days=int(term))).isoformat(); methodology='Calculated from published commencement and term'
            except (ValueError,TypeError): pass
        r={'id':release['ocid']+':'+str(award['id']),'ocid':release['ocid'],'awardId':str(award['id']),'noticeId':tender.get('id'),
            'account':account,'buyer':buyer,'supplier':supplier,'supplierIds':[s.get('id') for s in suppliers],
            'title':title,'description':description,'categories':categories,'originalAwardValue':amount,
            'reportedContractValue':contract.get('value',{}).get('amount'),'currency':value.get('currency','CAD'),
            'awardDate':award_date,'startDate':start,'endDate':end,'dateMethodology':methodology,
            'term':str(term)+' days' if term else None,'renewalOptions':None,'amendments':contract.get('amendments',[]),
            'procurementMethod':tender.get('procurementMethodDetails') or tender.get('procurementMethod'),
            'contractStatus':contract.get('status') or award.get('status'),'source':'SEAO','sourceUrl':url,
            'sourcePage':None,'releaseDate':release.get('date'),'releaseId':release.get('id'),**classification}
        rows.append(r)
    return rows

def read_seao_resource(resource):
    p=fetch(resource['url'])
    package=json.loads(p.read_bytes())
    rows=[]
    for release in package.get('releases',[]): rows.extend(normalize(release))
    return rows,len(package.get('releases',[]))

def seao(old, args):
    source={'id':'seao','name':'Québec SEAO OCDS','url':SEAO,'checkedAt':NOW(),
        'coverageStart':'2021-03-01','limitations':['Monthly OCDS JSON begins March 2021; January and February 2021 have not been recovered. Award commitments are not payments or annual spend. Missing contract terms remain unknown.']}
    previous={r['id']:r for r in old if r.get('source')=='SEAO'}
    try:
        metadata=json.loads(fetch(SEAO,fresh=True).read_bytes())['result']
        resources=[r for r in metadata['resources'] if r.get('name','').startswith('mensuel_')]
        resources=sorted(resources,key=lambda x:x['name'])
        if args.incremental and previous: resources=resources[-3:]
        if args.limit: resources=resources[-args.limit:]
        last=max(r['name'][17:25] for r in resources)
        resources += [r for r in metadata['resources'] if r.get('name','').startswith('hebdo_') and r['name'][15:23]>last]
        source['availableMonthlyResources']=len([r for r in metadata['resources'] if r.get('name','').startswith('mensuel_')]); source['attemptedResources']=len(resources)
        successes=[]; failures=[]; raw_count=0; excluded=set()
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures={executor.submit(read_seao_resource,r):r for r in resources}
            for future in concurrent.futures.as_completed(futures):
                r=futures[future]
                try:
                    rows,total=future.result(); raw_count+=total; successes.append(r['name'])
                    for row in rows:
                        if row['relevance']=='Out of scope': excluded.add(row['id']); continue
                        prev=previous.get(row['id'])
                        if not prev or (row.get('releaseDate') or '')>=(prev.get('releaseDate') or ''): previous[row['id']]=row
                    print('SEAO',r['name'],len(rows),'mapped awards',flush=True)
                except Exception as e: failures.append({'resource':r['name'],'error':str(e)[:250]}); print('SEAO failed',r['name'],str(e)[:100],flush=True)
        source.update(status='partial' if failures or args.limit else 'ok',lastSuccess=NOW() if successes else None,
            processedResources=successes,failures=failures,recordCount=len(previous),outOfScopeAwardCount=len(excluded),releaseCount=raw_count)
        if args.limit: source['limitations'].append('Initial scoped ingestion; only the most recent '+str(args.limit)+' monthly releases processed. Historical backfill is incomplete.')
        if args.incremental and previous: source['limitations'].append('Incremental refresh of recent monthly and weekly releases; valid historical records are retained from the previous snapshot.')
        if not successes: source['status']='failed'
    except Exception as e: source.update(status='failed',error=str(e),recordCount=len(previous))
    return list(previous.values()),source

def nl_ppa(old, args):
    from bs4 import BeautifulSoup
    from pypdf import PdfReader
    from nl_pdf import parse_tables
    import pdfplumber
    import logging
    logging.getLogger('pypdf').setLevel(logging.ERROR)
    base='https://www.gov.nl.ca/ppa/contract-awards/'
    source={'id':'nl-ppa','name':'NL Public Procurement Agency','url':base,'checkedAt':NOW(),
        'limitations':['PPA reports may not cover all provincial procurement. PDF extraction may be imperfect. Only unambiguously parsed award rows are included; original PDF and page retained.']}
    rows={r['id']:r for r in old if r.get('source')=='NL PPA'}
    pdfs=set(); pages=[]; failures=[]
    seeds=[base]+['https://www.gov.nl.ca/ppa/'+str(y)+'-contract-awards/' for y in range(2021,2027)]
    seeds+=['https://www.gov.nl.ca/ppa/?s='+str(y)+'+contract+awards' for y in [2021,2025,2026]]
    for url in seeds:
        try:
            soup=BeautifulSoup(fetch(url,fresh=True).read_bytes(),'html.parser')
            for a in soup.find_all('a',href=True):
                href=urljoin(url,a['href']); text=a.get_text(' ',strip=True)
                if urlparse(href).hostname!='www.gov.nl.ca': continue
                if '.pdf' in href.lower() and re.search(r'award|exception|contract',href+' '+text,re.I): pdfs.add(href)
                elif re.search(r'202[1-6]',href+' '+text) and re.search(r'award|exception',href+' '+text,re.I) and href not in seeds: pages.append(href)
        except Exception as e: failures.append({'url':url,'error':str(e)[:200]})
    for url in sorted(set(pages))[:40]:
        try:
            soup=BeautifulSoup(fetch(url).read_bytes(),'html.parser')
            pdfs.update(urljoin(url,a['href']) for a in soup.find_all('a',href=True) if '.pdf' in a['href'].lower() and urlparse(urljoin(url,a['href'])).hostname=='www.gov.nl.ca')
        except Exception as e: failures.append({'url':url,'error':str(e)[:200]})
    unparsed=0
    for url in sorted(pdfs,key=lambda u:('revis' in u.lower(),u)):
        try:
            with pdfplumber.open(fetch(url,suffix='.pdf')) as pdf:
                header=None
                for page_number,page in enumerate(pdf.pages,1):
                    tables=page.extract_tables()
                    atomic(CACHE/(hashlib.sha256(url.encode()).hexdigest()+'.'+str(page_number)+'.tables.json'),{'url':url,'page':page_number,'tables':tables})
                    parsed,skipped,header=parse_tables(tables,url,page_number,header);unparsed+=skipped
                    for record in parsed: rows[record['id']]=record
            print('NL PDF inspected',url,flush=True)
        except Exception as e: failures.append({'url':url,'error':str(e)[:200]})
    source.update(status='partial' if pdfs else 'unavailable',lastSuccess=NOW() if pdfs else None,recordCount=len(rows),discoveredPdfs=sorted(pdfs),unparsedRows=unparsed,failures=failures)
    if not pdfs: source['limitations'].append('The retrieved award index exposes no report links. Annual-page discovery did not produce usable PDFs; zero records is not evidence of zero awards.')
    return list(rows.values()),source

def procurement(args):
    existing=load(DATA/'snapshot.json',{'records':[]})
    for r in existing['records']:r.update(classify(r['title'],r.get('description',''),r['supplier'],r.get('categories','')))
    qc,s1=seao(existing['records'],args)
    nl,s2=nl_ppa(existing['records'],args)
    from deduplicate import deduplicate
    combined,merged=deduplicate(qc+nl)
    snapshot=envelope('snapshot',sorted(combined,key=lambda r:(r['awardDate'],r['id']),reverse=True),[s1,s2])
    snapshot['deduplication']={'legacyMigrationDuplicatesMerged':sum(max(0,len(set(r.get('alternateRecordIds',[])))-1) for r in snapshot['records'])}
    for s in snapshot['sources']:s['recordCount']=sum(r['source']==('SEAO' if s['id']=='seao' else 'NL PPA') for r in snapshot['records'])
    for source in snapshot['sources']:
        if not source.get('lastSuccess'):
            source['lastSuccess']=next((s.get('lastSuccess') for s in existing.get('sources',[]) if s['id']==source['id']),None)
    snapshot['lastSuccessfulRefresh']=max((s.get('lastSuccess') or '' for s in snapshot['sources']),default='') or existing.get('lastSuccessfulRefresh')
    validate_snapshot(snapshot); seal(snapshot)
    if not snapshot['records'] and existing['records']: raise ValueError('Refusing to replace valid history with empty ingestion')
    atomic(DATA/'snapshot.json',snapshot)
    print('Validated snapshot:',len(snapshot['records']),'records',flush=True)

def canadaupdate(previous):
    source={'id':'canadabuys','name':'CanadaBuys official open tender CSV','url':CANADA,'checkedAt':NOW(),
        'limitations':['Buyer identity must match an account; delivery location is never sufficient. Broad unclassified IT notices are opt-in.']}
    try:
        meta=json.loads(fetch(CANADA,fresh=True).read_bytes())['result']; url=meta['url']
        text=fetch(url,fresh=True).read_text(encoding='utf-8-sig')
        reader=csv.DictReader(io.StringIO(text)); rows=[]; scanned=0
        for row in reader:
            scanned+=1
            def field(*terms):
                for k,v in row.items():
                    if any(t in fold(k) for t in terms) and v: return v.strip()
                return ''
            buyer=field('contractingentityname','organization name','organization_name','nom de l.organisation','buyer','contracting organization')
            account=account_for(buyer,'CanadaBuys')
            if not account: continue
            title=field('title','titre'); description=field('description')
            c=classify(title,description)
            if c['relevance']=='Out of scope': continue
            closing=field('closing date','closing_date','date de cloture','datecloture','tenderclosingdate')
            status=field('status','statut')
            notice_url=field('notice url','notice_url','link','url','lien')
            number=field('solicitationnumber','referencesnumber','reference number')
            if not notice_url.startswith('https://'): continue
            try:
                deadline=dt.datetime.fromisoformat(closing.replace('Z','+00:00'))
                if deadline.tzinfo is None: deadline=deadline.replace(tzinfo=dt.timezone.utc)
            except ValueError: continue
            # Presence in the official open-only feed establishes published status, with deadline separately checked.
            status=status or 'Open (official open tender CSV)'
            if deadline<=dt.datetime.now(dt.timezone.utc) or re.search(r'closed|cancel|ferme|annule',fold(status)): continue
            rows.append({'id':'canadabuys:'+str(number or hashlib.sha256(notice_url.encode()).hexdigest()),'account':account,'buyer':buyer,
                'title':title,'description':description,'solicitationNumber':number,'publicationDate':date(field('publication date','publication_date','datepublication')),
                'closingDate':deadline.isoformat(),'status':status,'sourceUrl':notice_url,'source':'CanadaBuys','noticeType':field('notice type','notice_type','type d.avis') or 'Other notice',
                'solutionAreas':c['solutionAreas'],'relevance':c['relevance'],'evidence':c['classificationEvidence'],'broad':not bool(c['solutionAreas'])})
        rows=list({r['id']:r for r in rows}.values())
        source.update(status='ok',lastSuccess=NOW(),recordCount=len(rows),scannedNotices=scanned,feedUrl=url,feedModified=meta.get('last_modified'))
        return rows,source
    except Exception as e:
        source.update(status='failed',error=str(e)[:300],recordCount=len(previous))
        return previous,source

def research_sources():
    return [
        ('saaq','SAAQ official website','https://saaq.gouv.qc.ca/','Agency announcement'),
        ('sante-quebec','Santé Québec official organization','https://sante.quebec/','Organizational announcement'),
        ('mcn','MCN publications','https://www.quebec.ca/gouvernement/ministere/cybersecurite-numerique/publications','Strategic plan'),
        ('mcn','Québec IT project dashboard','https://www.tableaudebordprojetsri.gouv.qc.ca/','IT project dashboard'),
        ('gov-nl','NL Budget 2026','https://www.gov.nl.ca/budget/2026/','Budget'),
        ('gov-nl','NL public announcements','https://www.gov.nl.ca/releases/','Government announcement'),
        ('nl-health','NL Health Services strategic planning','https://nlhealthservices.ca/about/strategic-plan/','Strategic plan'),
        ('nl-health','NL Health Services announcements','https://nlhealthservices.ca/news/','Agency announcement'),
    ]

def strategic_watch(existing):
    from bs4 import BeautifulSoup
    signals={s['id']:s for s in existing}
    sources=[]; candidates=load(DATA/'research-queue.json',[])
    seen={x['id'] for x in candidates}
    for account,name,url,kind in research_sources():
        src={'id':'research-'+account+'-'+hashlib.sha256(url.encode()).hexdigest()[:6],'name':name,'url':url,'checkedAt':NOW(),'sourceType':kind}
        try:
            soup=BeautifulSoup(fetch(url,fresh=True).read_bytes(),'html.parser')
            if soup.title and re.search(r'access denied|robot|just a moment|not found|404|page introuvable',soup.title.get_text(),re.I): raise ValueError('Page inaccessible or moved')
            main=soup.find('main') or soup
            for tag in main.select('script,style,nav,footer,header'): tag.decompose()
            content=main.get_text(' ',strip=True)
            if len(content)<180: raise ValueError('No usable publication content')
            # Discovery creates evidence candidates for verification, never qualified sales signals.
            for a in main.find_all('a',href=True):
                title=a.get_text(' ',strip=True); link=urljoin(url,a['href'])
                if urlparse(link).hostname!=urlparse(url).hostname: continue
                if len(title)<12 or not re.search(r'transform|digital|numerique|strateg|modern|system|annual|annuel|budget|workforce|finance|procure|approvision',fold(title)): continue
                key='research:'+hashlib.sha256(link.encode()).hexdigest()[:24]
                if key in seen: continue
                seen.add(key); candidates.append({'id':key,'account':account,'title':title,'sourceUrl':link,'discoveredAt':NOW(),'sourceType':kind,'status':'Needs verification'})
            src.update(status='ok',lastSuccess=NOW(),recordCount=sum(1 for s in signals.values() if s['sourceUrl']==url))
            for sig in signals.values():
                if sig['sourceUrl']==url:
                    quote=sig.get('evidenceQuote','')
                    sig['lastChecked']=NOW(); sig['evidenceStillPresent']=fold(quote) in fold(content) if quote else None
                    if sig['evidenceStillPresent'] is False: sig['verificationStatus']='Source changed — review required'
        except Exception as e: src.update(status='failed',error=str(e)[:250])
        sources.append(src)
    # Verify every scored signal's original evidence, including PDF publications.
    publications={}
    for sig in signals.values():
        original=sig['sourceUrl'];url=original.split('#')[0]
        src={'id':'evidence-'+sig['id'],'name':sig['sourceName'],'url':original,'checkedAt':NOW(),'recordCount':1}
        try:
            if 'seao.gouv.qc.ca' in url:
                records=load(DATA/'snapshot.json',{'records':[]})['records']
                record=next((r for r in records if r['sourceUrl']==original),None)
                if not record: raise ValueError('Procurement evidence not present in current snapshot')
                content=record['title']+' '+record['description']
            else:
                if url not in publications:
                    path=fetch(url,fresh=True)
                    if url.lower().endswith('.pdf'):
                        from pypdf import PdfReader
                        publications[url]=' '.join((p.extract_text() or '') for p in PdfReader(path).pages)
                    else:
                        soup=BeautifulSoup(path.read_bytes(),'html.parser');main=soup.find('main') or soup
                        for tag in main.select('script,style,header,footer,nav'):tag.decompose()
                        publications[url]=main.get_text(' ',strip=True)
                content=publications[url]
            normalize=lambda s:re.sub(r'\s+',' ',fold(s)).strip()
            present=normalize(sig['evidenceQuote']) in normalize(content)
            sig['lastChecked']=NOW();sig['evidenceStillPresent']=present
            sig['verificationStatus']='Original evidence verified' if present else 'Source changed — review required; prior verified facts retained'
            src.update(status='ok' if present else 'stale',lastSuccess=NOW() if present else sig.get('verifiedAt'))
        except Exception as e:
            src.update(status='failed',error=str(e)[:250],lastSuccess=sig.get('verifiedAt'))
            sig['verificationStatus']='Source check failed — prior verified evidence retained'
        sources.append(src)
    atomic(DATA/'research-queue.json',candidates)
    return list(signals.values()),sources

def supplemental():
    entries=[('merx','MERX — Government of NL','https://www.merx.com/govnl'),('nl-suppliers','NL Health Services supplier resources','https://nlhealthservices.ca/partners/suppliers/'),('biddingo','Biddingo','https://www.biddingo.com/'),('healthpro','HealthPRO suppliers','https://www.healthprocanada.com/suppliers')]
    sources=[]
    for sid,name,url in entries:
        src={'id':sid,'name':name,'url':url,'checkedAt':NOW(),'recordCount':0,'limitations':['No usable permitted machine-readable notice feed connected. This is incomplete coverage, not zero opportunities.']}
        try:
            fetch(url,fresh=True); src['status']='incomplete'
        except Exception as e: src.update(status='unavailable',error=str(e)[:250])
        sources.append(src)
    return sources

def intelligence(args):
    existing=load(DATA/'intelligence.json',{'signals':[],'rfx':[]})
    curated=load(DATA/'verified-signals.json',[])
    combined={s['id']:s for s in curated}
    combined.update({s['id']:s for s in existing['signals']})
    signals,research=strategic_watch(list(combined.values()))
    rfx,source=canadaupdate(existing.get('rfx',[]))
    result=envelope('intelligence',signals,research+[source]+supplemental()); result['rfx']=rfx
    result['researchQueue']=load(DATA/'research-queue.json',[])
    seal(result); atomic(DATA/'intelligence.json',result)
    print('Verified strategic signals:',len(signals),'active matched RFX:',len(rfx),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('kind',choices=['procurement','intelligence']); p.add_argument('--limit',type=int); p.add_argument('--incremental',action='store_true')
    args=p.parse_args(); DATA.mkdir(exist_ok=True)
    globals()[args.kind](args)
