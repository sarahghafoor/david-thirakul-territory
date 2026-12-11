"""Conservative extraction of the published PPA table layouts."""
import datetime as dt, hashlib, re
from classify import account_for, classify

def parse_date(value):
    for format in ['%Y-%m-%d','%m/%d/%Y','%m/%d/%y','%d-%b-%y','%d-%b-%Y','%B %d, %Y','%b %d, %Y']:
        try: return dt.datetime.strptime(value.strip(),format).date().isoformat()
        except ValueError: pass
    return None

def parse_page(text,url,page_number):
    records=[]; unparsed=0
    for line in text.splitlines():
        parts=re.split(r'\s{2,}',line.strip())
        indexes=[i for i,p in enumerate(parts) if re.fullmatch(r'\$[\d,]+\.\d{2}(?:\s*(?:CAD|USD))?',p)]
        if not indexes: continue
        index=indexes[0]
        if index<5 or len(parts)<=index+2: unparsed+=1; continue
        buyer=parts[0]; account=account_for(buyer,'NL PPA')
        if not account: continue
        title=parts[index-4]; supplier=parts[index-3]; number=parts[index+1]
        award_date=parse_date(parts[index+2]); amount=float(re.sub(r'[^\d.]','',parts[index])); currency='USD' if 'USD' in parts[index] else 'CAD'
        if not award_date or not supplier or not title or not re.search(r'\d',number): unparsed+=1; continue
        if amount<=10000 or award_date<'2021-01-01': continue
        term=parts[index+3] if len(parts)>index+3 else None
        options=parts[index+4] if len(parts)>index+4 else None
        term=None if term in ['N/A','NA','Commodity','One Time','Commodity purchase'] else term
        options=None if options in ['N/A','NA'] else options
        end=None; start=None; method='Unknown'
        if term:
            dates=re.findall(r'(?:[A-Z][a-z]+\s+\d{1,2},\s*\d{4}|\d{4}-\d{2}-\d{2})',term)
            if len(dates)==2:
                start,end=map(parse_date,dates)
                method='Published contract end date' if end else 'Reported term dates requiring verification'
            elif re.fullmatch(r'\d+\s+(?:Years?|Months?|Days?)',term,re.I):
                method='Estimated using award date as a proxy'
            else: method='Reported term dates requiring verification'
        purchase=parts[1] if re.search(r'^(Open|Limited|Invitational|Other|Direct)',parts[1],re.I) else 'Exception to open call'
        c=classify(title,'',supplier)
        if c['relevance']=='Out of scope': continue
        # Contract number is stable across revised PDF reports; source-page provenance is retained.
        key='nl-ppa:'+hashlib.sha256((account+'|'+number+'|'+supplier).encode()).hexdigest()[:28]
        records.append({'id':key,'account':account,'buyer':buyer,'supplier':supplier,'title':title,'description':title,
            'originalAwardValue':amount,'reportedContractValue':None,'currency':currency,'awardDate':award_date,
            'startDate':start,'endDate':end,'dateMethodology':method,'term':term,'renewalOptions':options,'amendments':[],
            'procurementMethod':purchase,'contractStatus':'Not reported','source':'NL PPA','sourceUrl':url+'#page='+str(page_number),
            'sourcePdfUrl':url,'sourcePage':page_number,'noticeId':number,'awardId':number,'categories':'',**c})
    return records,unparsed

def parse_tables(tables,url,page_number,previous_header=None):
    header=previous_header; records=[]; skipped=0
    for table in tables:
        for row in table:
            cells=[' '.join(str(v or '').split()) for v in row]
            lower=[v.lower() for v in cells]
            if any('description' in v for v in lower) and any('contract price' in v for v in lower):
                def index(pattern): return next((i for i,v in enumerate(lower) if re.search(pattern,v)),None)
                header={'buyer':index(r'^(public body|legal name of)'), 'title':index(r'^(contract )?description$'),
                    'supplier':index(r'^(supplier|contractor) name$'),'amount':index(r'contract price'),
                    'number':index(r'contract\s*(#|number)|po#'),'date':index(r'date of award'),
                    'term':index(r'^the terms of contract$|^term of contract$'),
                    'options':index(r'renewal options'),'method':index(r'type of procurement')}
                continue
            if not header or any(header[k] is None for k in ['buyer','title','supplier','amount','number','date']): continue
            if len(cells)<=max(v for v in header.values() if v is not None): continue
            def cell(key): return cells[header[key]] if header[key] is not None else ''
            buyer=cell('buyer');account=account_for(buyer,'NL PPA')
            if not account: continue
            raw_amount=cell('amount')
            if not re.fullmatch(r'\$?[\d,]+\.\d{2}(?:\s*(?:CAD|USD))?',raw_amount):
                if cell('title'): skipped+=1
                continue
            amount=float(re.sub(r'[^\d.]','',raw_amount)); award_date=parse_date(cell('date'))
            if not award_date: skipped+=1; continue
            if amount<=10000 or award_date<'2021-01-01': continue
            title=cell('title');supplier=cell('supplier');number=cell('number')
            if not title or not supplier or not re.search(r'\d',number): skipped+=1; continue
            term=cell('term');options=cell('options');term=None if term in ['N/A','NA','','Commodity','Commodity purchase','One Time'] else term
            options=None if options in ['N/A','NA',''] else options
            start=None;end=None;method='Unknown'
            if term:
                dates=re.findall(r'(?:[A-Z][a-z]+\s+\d{1,2},\s*\d{4}|\d{4}-\d{2}-\d{2})',term)
                if len(dates)==2:
                    start,end=map(parse_date,dates); method='Published contract end date' if end else 'Reported term dates requiring verification'
                elif re.fullmatch(r'\d+\s+(?:Years?|Months?|Days?)',term,re.I): method='Estimated using award date as a proxy'
                else: method='Reported term dates requiring verification'
            c=classify(title,'',supplier)
            if c['relevance']=='Out of scope': continue
            key='nl-ppa:'+hashlib.sha256((account+'|'+re.sub(r'\s+','',number).upper()).encode()).hexdigest()[:28]
            records.append({'id':key,'account':account,'buyer':buyer,'supplier':supplier,'title':title,'description':title,
                'originalAwardValue':amount,'reportedContractValue':None,'currency':'USD' if 'USD' in raw_amount else 'CAD',
                'awardDate':award_date,'startDate':start,'endDate':end,'dateMethodology':method,'term':term,'renewalOptions':options,
                'amendments':[],'procurementMethod':cell('method') or 'Exception to open call','contractStatus':'Not reported',
                'source':'NL PPA','sourceUrl':url+'#page='+str(page_number),'sourcePdfUrl':url,'sourcePage':page_number,
                'noticeId':number,'awardId':number,'categories':'','extractionMethod':'PDF table cells',**c})
    return records,skipped,header
