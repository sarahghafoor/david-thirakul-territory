#!/usr/bin/env python3
"""Build a GitHub Pages artifact from validated government datasets."""
import argparse, json, shutil
from pathlib import Path
from refresh import ROOT, DATA, seal, validate_snapshot, atomic, NOW

def build(output):
    datasets={}
    for kind in ['snapshot','intelligence']:
        value=json.loads((DATA/(kind+'.json')).read_text());expected=value.get('checksum');seal(value)
        if value['checksum']!=expected:raise ValueError(kind+' checksum failed; refusing to publish')
        if kind=='snapshot':validate_snapshot(value)
        else:
            if not isinstance(value.get('signals'),list) or not isinstance(value.get('rfx'),list):raise ValueError('Invalid intelligence schema')
            ids=[s['id'] for s in value['signals']]
            if len(ids)!=len(set(ids)):raise ValueError('Duplicate strategic signals')
            if any(not s.get('facts') or not s.get('hypothesis') for s in value['signals']):raise ValueError('Facts and hypotheses must be distinct')
        datasets[kind]=value
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    source=ROOT/'public'
    if output!=source:
        for file in source.iterdir():
            if file.is_file():shutil.copy2(file,output/file.name)
    (output/'data').mkdir(exist_ok=True)
    for kind,value in datasets.items():atomic(output/'data'/(kind+'.json'),value)
    atomic(output/'data/status.json',{'hosting':'GitHub Pages','storage':'Browser IndexedDB for reviews; GitHub commits for shared data','builtAt':NOW(),'datasets':{k:{'checksum':v['checksum'],'generatedAt':v['generatedAt']} for k,v in datasets.items()},'access':'Controlled by GitHub Pages access settings'})
    (output/'.nojekyll').touch()
    print('Built verified GitHub Pages artifact:',output,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default=str(ROOT/'dist'));args=p.parse_args();build(args.output)
