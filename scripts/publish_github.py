"""Prepare or push the project to its explicitly selected private GitHub repository."""
import argparse,json,os,shlex,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','push']);args=p.parse_args()
gh=shutil.which('gh') or str(ROOT/'.tools/gh/gh_2.107.0_macOS_arm64/bin/gh')
if (ROOT/'.cache/gh-auth').exists():os.environ.setdefault('GH_CONFIG_DIR',str(ROOT/'.cache/gh-auth'))
def run(argv,**kwargs):return subprocess.run(argv,cwd=ROOT,check=True,**kwargs)
if args.action=='prepare':
    identity=json.loads(run([gh,'api','user','--jq','{login: .login, id: .id}'],capture_output=True,text=True).stdout)
    run(['git','config','user.name',identity['login']]);run(['git','config','user.email',str(identity['id'])+'+'+identity['login']+'@users.noreply.github.com'])
    expected='https://github.com/sarahghafoor/public-sector-account-intelligence.git'
    current=subprocess.run(['git','remote','get-url','origin'],cwd=ROOT,capture_output=True,text=True)
    if current.returncode:run(['git','remote','add','origin',expected])
    elif current.stdout.strip()!=expected:raise RuntimeError('Existing origin differs; refusing to replace it')
    run(['git','config','--replace-all','credential.helper',''])
    run(['git','config','--add','credential.helper','!'+shlex.quote(gh)+' auth git-credential'])
    run(['git','add','-A']);run(['git','diff','--cached','--check'])
    if subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode:
        run(['git','commit','-m','Build GitHub-only public sector account intelligence dashboard'])
    print('Prepared reviewed source and actual data for the private GitHub repository.')
else:
    run(['git','-c','credential.helper=','-c','credential.helper=!'+shlex.quote(gh)+' auth git-credential','push','-u','origin','main'])
    print('Published source to https://github.com/sarahghafoor/public-sector-account-intelligence')
