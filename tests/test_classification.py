import datetime as dt, json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from classify import classify,account_for
from schedule import due
from nl_pdf import parse_tables

class Classification(unittest.TestCase):
    def test_actual_gartner_award(self):
        rows=json.loads((Path(__file__).resolve().parents[1]/'data/snapshot.json').read_text())['records']
        record=next(r for r in rows if 'a8a7017a-816f-431a-b493-87b77fda370d' in r['sourceUrl'])
        result=classify(record['title'],record['description'],record['supplier'],record['categories'])
        self.assertEqual(result['purchaseType'],'Advisory / assessment');self.assertNotEqual(result['supplierRole'],'SAP awarded supplier')
    def test_publisher_names_are_not_a_software_purchase(self):
        self.assertEqual(classify('SAP',supplier='SAP Canada')['relevance'],'Out of scope')
        self.assertEqual(classify('Services professionnels SAP',supplier='CGI')['purchaseType'],'Staffing / professional services')
        self.assertEqual(classify('Licences Microsoft',supplier='Microsoft')['relevance'],'Needs review')
    def test_bilingual_context(self):
        self.assertEqual(classify('Renouvellement des licences SAP S/4HANA')['relevance'],'Confirmed')
        self.assertEqual(classify('Independent assessment of ERP transformation')['purchaseType'],'Advisory / assessment')
    def test_federal_and_health_account_separation(self):
        self.assertIsNone(account_for('Government of Canada — Newfoundland and Labrador'))
        self.assertEqual(account_for('Eastern Health'),'nl-health');self.assertEqual(account_for('Government of Newfoundland and Labrador'),'gov-nl')
        self.assertEqual(account_for('Newfoundland and Labrador Centre for Health Information'),'nl-health')
        self.assertEqual(account_for('CIUSSS du Centre-Sud-de-l’Île-de-Montréal'),'sante-quebec')
    def test_eastern_time_schedules_both_seasons(self):
        winter=dt.datetime(2026,12,14,11,tzinfo=dt.timezone.utc);summer=dt.datetime(2026,7,6,10,tzinfo=dt.timezone.utc)
        self.assertTrue(due('procurement','schedule','0 11 * * 1',winter));self.assertFalse(due('procurement','schedule','0 10 * * 1',winter))
        self.assertTrue(due('procurement','schedule','0 10 * * 1',summer));self.assertTrue(due('intelligence','schedule','30 11 * * *',summer))
        self.assertTrue(due('procurement','workflow_dispatch',None,winter))
    def test_laboratory_analytics_and_hospital_hcm_are_not_enterprise_software(self):
        self.assertEqual(classify("Réaménagement du laboratoire de biochimie pour l'implantation d'une chaîne analytique - Phase 2")['relevance'],'Out of scope')
        self.assertEqual(classify('Étude conceptuelle mécanique/électrique - Réaménagement des services alimentaires du HCM')['relevance'],'Out of scope')
        self.assertEqual(classify("Logiciel d'intelligence artificielle clinique")['relevance'],'Out of scope')
        self.assertEqual(classify("CONTRAT D’IMPLANTATION ET DE LICENCES D'UTILISATION D’UN ASSISTANT D’INTELLIGENCE ARTIFICIELLE")['relevance'],'Needs review')
    def test_functional_maintenance_is_not_support_and_explicit_services_are_mixed(self):
        self.assertEqual(classify('Acquisition de licences - logiciels de gestion de la maintenance assistée par ordinateur (GMAO)')['purchaseType'],'Software / licensing')
        self.assertEqual(classify('Licence CELONIS ET SERVICES PROFESSIONNELS')['purchaseType'],'Mixed software and services')

if __name__=='__main__':unittest.main()
