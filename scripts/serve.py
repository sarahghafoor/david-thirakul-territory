#!/usr/bin/env python3
"""Loopback static preview of the GitHub Pages build."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from build import build
from refresh import ROOT
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8000);args=p.parse_args()
    build(ROOT/'public')
    print('Local GitHub Pages preview: http://127.0.0.1:'+str(args.port),flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),partial(SimpleHTTPRequestHandler,directory=str(ROOT/'public'))).serve_forever()
