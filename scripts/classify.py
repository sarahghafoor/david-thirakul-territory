"""Conservative, bilingual rules. Supplier identity never establishes purchase type."""
import re, unicodedata

def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value or '')) if not unicodedata.combining(c)).lower()

AREAS = {
 'ERP and financial management': (r'\b(sap erp|sap ecc|s/4hana|s4hana|erp|progiciel de gestion integree?|enterprise resource planning|financial management|gestion financiere|gestion comptable|comptabilite|accounting software|financial system|gestion budgetaire|oracle financial|oracle e.business|peoplesoft financial|dynamics 365 finance|unit4|cloud erp|treasury management|collections management|gestion de tresorerie)\b', ['S/4HANA','Cloud ERP','RISE with SAP']),
 'Human capital management': (r'\b(successfactors|workday|dayforce|ukg|human capital|human resources information|hris|hcm software|hcm cloud|licences? hcm|payroll|paie|gestion des ressources humaines|gestion des talents|peoplesoft rh)\b', ['SuccessFactors','Payroll']),
 'Procurement and supplier management': (r'\b(ariba|coupa|ivalua|e-procurement|gestion des fournisseurs|supplier management|procure.to.pay|source.to.pay|approvisionnement electronique)\b', ['Ariba','Business Network']),
 'Travel, expense and invoice management': (r'\b(concur|emburse|expense management|travel management|gestion des depenses|frais de deplacement|comptes de depenses|invoice management)\b', ['Concur']),
 'Data, analytics and business platforms': (r'\b(snowflake|databricks|datasphere|analytics cloud|power bi|tableau de bord|tableau desktop|tableau server|licences? tableau|logiciel tableau|business intelligence|data warehouse|entrepot de donnees|data lake|integration suite|boomi|mulesoft|business technology platform|business data cloud|architecture analytique|analytique de donnees|analytique des donnees|plateforme analytique|intelligence d.affaires|plateforme de donnees)\b', ['Business Data Cloud','Datasphere','Analytics Cloud','BTP','Integration Suite']),
 'Customer and citizen experience': (r'\b(salesforce|crm|customer relationship|gestion de la relation|service cloud|sales cloud|citizen experience|experience citoyen|dynamics 365 customer|centre de contacts)\b', ['CX','Sales Cloud','Service Cloud']),
 'Supply chain and logistics': (r'\b(supply chain|chaine d.approvisionnement|warehouse management|gestion d.entrepot|inventory management|gestion des stocks|integrated business planning|sap ibp|sap ewm|digital manufacturing)\b', ['IBP','EWM','Digital Manufacturing']),
 'Enterprise asset management': (r'\b(asset management|gestion des actifs|gestion des immobilisations|eam|gmao|maximo|archibus|tririga|asset performance|maintenance assistee)\b', ['EAM','Asset Performance Management']),
 'Business process transformation': (r'\b(signavio|leanix|celonis|process mining|processus d.affaires|business process|cartographie des processus|architecture d.entreprise|enterprise architecture)\b', ['Signavio','LeanIX']),
 'Digital adoption': (r'\b(walkme|whatfix|digital adoption|adoption numerique)\b', ['WalkMe']),
 'External workforce management': (r'\b(fieldglass|external workforce|contingent workforce|vendor management system|main.d.oeuvre externe)\b', ['Fieldglass']),
 'Business AI': (r'\b(joule|business ai|generative ai|intelligence artificielle generative|intelligence artificielle|artificial intelligence)\b', ['Joule','Business AI']),
 'Sustainability and ESG': (r'\b(esg|sustainability management|carbon accounting|comptabilite carbone|gestion du developpement durable)\b', ['Sustainability']),
 'Industry-specific solutions': (r'\b(grants management|gestion des subventions|revenue management|gestion des revenus|public sector erp|tax administration|administration fiscale)\b', ['Public Sector','Grants Management','Revenue Management']),
}
PUBLISHERS = {
 'SAP': r'\b(sap|s/4hana|s4hana|successfactors|ariba|concur|fieldglass|signavio|leanix|walkme)\b',
 'Oracle': r'\b(oracle|peoplesoft|jd edwards)\b', 'Microsoft': r'\b(microsoft|dynamics 365|power bi)\b',
 'Workday': r'\bworkday\b', 'Salesforce': r'\b(salesforce|mulesoft)\b', 'ServiceNow': r'\bservicenow\b',
 'Coupa': r'\bcoupa\b','UKG': r'\b(ukg|kronos)\b','Dayforce': r'\b(dayforce|ceridian)\b',
 'IBM': r'\b(ibm|maximo)\b','Infor': r'\binfor\b','Snowflake': r'\bsnowflake\b','Databricks': r'\bdatabricks\b',
 'Celonis': r'\bcelonis\b','Ivalua': r'\bivalua\b','Unit4': r'\bunit4\b','Emburse': r'\bemburse\b',
 'Boomi': r'\bboomi\b','Whatfix': r'\bwhatfix\b',
}
SOFTWARE_TYPES = ['Software / licensing','Support / maintenance / hosting','Implementation / integration','Mixed software and services']
PRODUCTS={'SAP ECC':r'\bsap ecc\b','SAP S/4HANA':r'\bs/?4hana\b','SuccessFactors':r'\bsuccessfactors\b','Ariba':r'\bariba\b','Concur':r'\bconcur\b','Fieldglass':r'\bfieldglass\b','Signavio':r'\bsignavio\b','LeanIX':r'\bleanix\b','WalkMe':r'\bwalkme\b','PeopleSoft':r'\bpeoplesoft\b','Oracle Business Intelligence Publisher':r'oracle business intelligence publisher','Microsoft Dynamics 365':r'\bdynamics 365\b','Power BI':r'\bpower bi\b','IBM Maximo':r'\bmaximo\b','ARCHIBUS':r'\barchibus\b','TRIRIGA':r'\btririga\b','Celonis':r'\bcelonis\b','Espresso GRH/Paie':r'\bespresso\b.*(?:grh|paie)','Virtuo SM':r'\bvirtuo\b','Salesforce Health Cloud':r'\bhealthcloud\b','Snowflake':r'\bsnowflake\b','Databricks':r'\bdatabricks\b','AssetPlus':r'\bassetplus\b'}

def account_for(buyer, source='SEAO'):
    b=fold(buyer)
    # Never classify a federal buyer by its delivery address.
    if re.search(r'government of canada|gouvernement du canada|public services and procurement canada|services publics et approvisionnement canada|shared services canada', b): return None
    if re.search(r'societe de l.assurance automobile|\bsaaq\b',b): return 'saaq'
    if re.search(r'ministere de la cybersecurite et du numerique|centre de services partages du quebec|infrastructures technologiques quebec',b): return 'mcn'
    if re.search(r'sante quebec|\bcisss\b|\bciusss\b|centre integre (universitaire )?de sante et de services sociaux|chu de quebec|chu sainte.justine|centre hospitalier de l.universite de montreal|centre universitaire de sante mcgill|mcgill university health centre|institut universitaire de cardiologie et de pneumologie|institut de cardiologie de montreal',b): return 'sante-quebec'
    if re.search(r'newfoundland and labrador health services|\bnl health services\b|eastern (regional )?health|central (regional )?health|western (regional )?health|labrador.grenfell (regional )?health|newfoundland and labrador centre for health information|\bnlchi\b',b): return 'nl-health'
    if re.search(r'government of newfoundland|government of nl|province of newfoundland|newfoundland and labrador.*(department|government)',b): return 'gov-nl'
    # PPA reports identify provincial departments; health entities are tested first.
    if source=='NL PPA' and re.search(r'^(department\s+of |finance$|digital government|transportation\s*(?:and|&)\s*infrastructure|justice\s*(?:and|&)\s*public safety|health\s*(?:and|&)\s*community services|public procurement agency|office of the chief information officer|ocio$|executive council$|education$|service nl$|environment\s*(?:and|&)\s*climate change|tourism, culture|children, seniors|industry, energy|fisheries, forestry)',b): return 'gov-nl'
    return None

def classify(title, description='', supplier='', categories=''):
    body=fold(title+' '+description); category=fold(categories)
    evidence=[]; areas=[]
    for area,(pattern,_) in AREAS.items():
        match=re.search(pattern,body)
        if match:
            areas.append(area); evidence.append({'dimension':'solution area','rule':area,'matchedText':match.group(0)})
    publishers=[name for name,pattern in PUBLISHERS.items() if re.search(pattern,body)]
    if re.search(r'assistance personnelle|services sap/avq',body) and not re.search(r'logiciel|progiciel|erp|s/4hana|sap ecc',body):publishers=[p for p in publishers if p!='SAP']
    advisory=re.search(r'\b(advisory|assessment|audit|evaluation|evaluat|assess|independant|independent|gartner|etude|diagnostic|conseil strategique)\w*\b',body)
    staffing=re.search(r'\b(staffing|placement de personnel|ressources professionnelles|ressources specialisees|banque de ressources|services professionnels|professional services)\b',body)
    software=re.search(r'\b(licen[sc]e|licen[sc]es|licensing|logiciel|logiciels|software|abonnement|subscriptions?|progiciel|saas)\b',body)
    support_body=re.sub(r'gestion de la maintenance|maintenance assistee|computerized maintenance management','',body)
    support=re.search(r'\b(maintenance|support|soutien|hebergement|hosting|entretien)\b',support_body)
    implementation=re.search(r'\b(implementation|implantation|integration|migration|deploiement)\b',body)
    # Gartner's supplier identity reinforces an assessment; it is not SAP's identity.
    if advisory: purchase='Advisory / assessment'; match=advisory
    elif staffing and not software and not implementation: purchase='Staffing / professional services'; match=staffing
    elif software and (implementation or staffing): purchase='Mixed software and services'; match=implementation or staffing
    elif implementation and areas: purchase='Implementation / integration'; match=implementation
    elif support and (software or publishers): purchase='Support / maintenance / hosting'; match=support
    elif software: purchase='Software / licensing'; match=software
    else: purchase='Unclear purchase type'; match=None
    if match: evidence.append({'dimension':'purchase type','rule':purchase,'matchedText':match.group(0)})
    broad=re.search(r'informatique|information technology|logiciel|software|systeme d.information|communications.*informatique',body+' '+category)
    excluded=re.search(r'equipement medical|medical equipment|clinical software|dossier (medical|clinique)|electronic medical record|radiologie|radiology|telecommunication|telephone|firewall|pare.feu|ordinateur|computer hardware|laptop|imprimante|printer|switch|serveur physique',body)
    works=re.search(r'chaine analytique|reamenagement.*laboratoire|etude conceptuelle.*(?:mecanique|alimentaire)|postes de lavage de mains|electrical panel|tableau electrique',body)
    clinical=re.search(r'intelligence artificielle clinique|pour irm|clinical software|cancer screening|healthcloud|radiologie|electronic medical record|dossier medical|dossier clinique',body)
    business_context=re.search(r'finance|financial|budget|payroll|paie|human resources|ressources humaines|procurement|approvisionnement|gestion des fournisseurs|business process|processus d.affaires|citizen|citoyen|joule|business ai',body)
    generic_ai='Business AI' in areas and not business_context and areas==['Business AI']
    amendment=bool(re.search(r'^\s*(avenant|amendment|amendement)\b',body))
    if works or clinical and areas==['Business AI']: relevance='Out of scope'; reason='Laboratory, construction or clinical deliverable; no supported SAP enterprise-software use case.'
    elif amendment: relevance='Needs review'; reason='Explicit amendment disclosure: verify and link the original award; exclude this amount from original-award totals.'
    elif clinical or generic_ai: relevance='Needs review'; reason='Clinical or general AI use case requires specific SAP enterprise-business capability evidence.'
    elif excluded and not areas: relevance='Out of scope'; reason='Hardware, telecom, clinical or medical deliverable without an enterprise capability match.'
    elif areas and purchase!='Unclear purchase type': relevance='Confirmed'; reason='Specific capability and deliverable terms appear in the source title or description.'
    elif areas: relevance='Needs review'; reason='Specific capability reference, but the purchased deliverable is unclear.'
    elif software or broad: relevance='Needs review'; reason='Broad IT or software category without a specific enterprise capability match.'
    else: relevance='Out of scope'; reason='No specific SAP enterprise-software capability evidence.'
    s=fold(supplier)
    if re.search(r'^sap(?: canada| amerique| america| inc| se|$)',s): role='SAP awarded supplier'
    elif re.search(r'deloitte|accenture|\bc\.?g\.?i\.?\b|ibm consulting|kpmg|pwc|pricewaterhouse|ernst|^ey |fujitsu|softchoice|\bcdw\b|insight|converge|groupe createch|talan|r3d|novipro',s): role='Systems integrator / reseller'
    elif any(re.search(pattern,s) for name,pattern in PUBLISHERS.items() if name!='SAP'): role='Competitor awarded supplier'
    else: role='Other solution-related supplier'
    supplier_note=''
    if fold(title).strip()==s.strip() and title.strip():
        supplier_note='The published supplier field repeats the purchase description; the actual awarded recipient requires verification.'
        relevance='Needs review';reason=supplier_note;role='Other solution-related supplier'
    return {'purchaseType':purchase,'solutionAreas':areas,'referencedPublishers':publishers,'referencedProducts':[name for name,pattern in PRODUCTS.items() if re.search(pattern,body)],'supplierRole':role,'relevance':relevance,'classificationEvidence':evidence,'reviewReason':reason,'isAmendmentDisclosure':amendment,'supplierVerificationNote':supplier_note}
