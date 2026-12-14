"""Deploy only when Pages matches the explicitly selected visibility."""
import argparse,json,os,urllib.request,urllib.error
p=argparse.ArgumentParser();p.add_argument('--probe',action='store_true');args=p.parse_args()
visibility=os.environ.get('PAGES_VISIBILITY','private').lower()
if visibility not in ['private','public']:raise RuntimeError('PAGES_VISIBILITY must be private or public')
repository=os.environ.get('GITHUB_REPOSITORY','sarahghafoor/public-sector-account-intelligence')
token=os.environ.get('GH_TOKEN')
if not token:raise RuntimeError('GitHub credential required to verify Pages privacy')
request=urllib.request.Request('https://api.github.com/repos/'+repository+'/pages',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'})
try:
    with urllib.request.urlopen(request,timeout=60) as response:pages=json.load(response)
except urllib.error.HTTPError as error:
    if error.code!=404:raise
    pages={}
ready=isinstance(pages.get('public'),bool) and pages['public']==(visibility=='public')
if args.probe:
    with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write('ready='+str(ready).lower()+'\n')
    message='Verified '+visibility+' Pages access.' if ready else 'Pages does not match the selected '+visibility+' visibility. Deployment is skipped; no application assets are published.'
    print(message)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as summary:summary.write(message+'\n')
elif not ready:raise RuntimeError('GitHub Pages does not match the selected '+visibility+' visibility. No application assets will be deployed.')
else:print('Verified '+visibility+' GitHub Pages:',pages.get('html_url',''))
