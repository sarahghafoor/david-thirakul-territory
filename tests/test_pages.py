import contextlib,io,json,os,runpy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
SCRIPT=Path(__file__).resolve().parents[1]/'scripts/check_pages.py'
class Response:
    def __init__(self,value):self.value=value
    def __enter__(self):return io.StringIO(json.dumps(self.value))
    def __exit__(self,*args):pass
class PagesVisibility(unittest.TestCase):
    def probe(self,value=None,error=None,visibility='private'):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'output'
            with patch.dict(os.environ,{'GH_TOKEN':'test-only','GITHUB_OUTPUT':str(output),'PAGES_VISIBILITY':visibility}),patch.object(sys,'argv',[str(SCRIPT),'--probe']),patch('urllib.request.urlopen',side_effect=error,return_value=Response(value)),contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(SCRIPT),run_name='__main__')
            return output.read_text().strip()
    def test_only_explicit_private_pages_can_deploy(self):
        self.assertEqual(self.probe({'public':False}),'ready=true')
        self.assertEqual(self.probe({'public':True}),'ready=false')
        self.assertEqual(self.probe({}),'ready=false')
    def test_missing_site_skips_publication(self):
        self.assertEqual(self.probe(error=HTTPError('https://api.github.com',404,'Not Found',None,None)),'ready=false')
    def test_public_pages_requires_explicit_public_selection(self):
        self.assertEqual(self.probe({'public':True},visibility='public'),'ready=true')
        self.assertEqual(self.probe({'public':False},visibility='public'),'ready=false')
        self.assertEqual(self.probe({},visibility='public'),'ready=false')
    def test_invalid_visibility_rejects_publication(self):
        with self.assertRaises(RuntimeError):self.probe({'public':True},visibility='unknown')
    def test_deploy_recheck_rejects_public_visibility(self):
        with patch.dict(os.environ,{'GH_TOKEN':'test-only'}),patch.object(sys,'argv',[str(SCRIPT)]),patch('urllib.request.urlopen',return_value=Response({'public':True})),self.assertRaises(RuntimeError):
            runpy.run_path(str(SCRIPT),run_name='__main__')
