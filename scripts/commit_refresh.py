"""Commit only validated shared datasets; never commit browser review decisions."""
import argparse, subprocess
from build import build
from refresh import ROOT
p=argparse.ArgumentParser();p.add_argument('kind',choices=['procurement','intelligence']);args=p.parse_args()
build(ROOT/'dist')
files=['data/snapshot.json'] if args.kind=='procurement' else ['data/intelligence.json','data/research-queue.json','data/territory-briefing.md']
files=[path for path in files if (ROOT/path).exists()]
def git(*argv):return subprocess.run(['git',*argv],cwd=ROOT,check=True)
git('config','user.name','github-actions[bot]');git('config','user.email','41898282+github-actions[bot]@users.noreply.github.com')
git('add','--',*files)
if subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode==0:print('Validated update contains no changes.')
else:
    git('commit','-m','Refresh '+args.kind+' intelligence from official sources')
    git('pull','--rebase','origin','main')
    git('push','origin','HEAD:main')
    print('Committed and pushed validated shared datasets.')
