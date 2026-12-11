"""Deployment gate: refuse to publish assets unless GitHub reports private Pages."""
import json, os, urllib.request
repository=os.environ.get('GITHUB_REPOSITORY','sarahghafoor/david-thirakul-territory')
token=os.environ.get('GH_TOKEN')
if not token:raise RuntimeError('GitHub credential required to verify Pages privacy')
request=urllib.request.Request('https://api.github.com/repos/'+repository+'/pages',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'})
with urllib.request.urlopen(request,timeout=60) as response:pages=json.load(response)
if pages.get('public') is not False:raise RuntimeError('GitHub Pages is not configured as private. No application assets will be deployed.')
print('Verified private GitHub Pages:',pages.get('html_url',''))
