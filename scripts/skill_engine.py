#!/usr/bin/env python3
"""Skill lifecycle and opt-in discovery. No installation, code execution or publication."""
import argparse
import sys
from pathlib import Path
from urllib.error import URLError
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engines import skill_lifecycle as skill, skill_discovery as discovery
from engines.brand import PROFILES
from engines.common import json_text, read_json

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('validate'); a.add_argument('root',type=Path)
    a=s.add_parser('package'); a.add_argument('root',type=Path); a.add_argument('output',type=Path)
    a=s.add_parser('find'); a.add_argument('query'); a.add_argument('--repo',choices=sorted(skill.ONLINE_REPOS),help='Explicit online search of one public repository')
    a=s.add_parser('inspect'); a.add_argument('repo',choices=sorted(skill.ONLINE_REPOS)); a.add_argument('blob_sha')
    a=s.add_parser('search-plan'); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(PROFILES),required=True)
    a=s.add_parser('search-public'); a.add_argument('provider',choices=tuple(discovery.HOSTS)); a.add_argument('query'); a.add_argument('--limit',type=int,default=10); a.add_argument('--topic',choices=discovery.TOPICS,default='skills')
    a=s.add_parser('scan-public'); a.add_argument('provider',choices=tuple(discovery.HOSTS)); a.add_argument('repo'); a.add_argument('query')
    a=s.add_parser('inspect-public'); a.add_argument('provider',choices=tuple(discovery.HOSTS)); a.add_argument('repo'); a.add_argument('commit'); a.add_argument('path'); a.add_argument('blob_sha')
    args=p.parse_args()
    try:
        if args.cmd=='validate': out=skill.validate(args.root)
        elif args.cmd=='package': out=skill.package(args.root,args.output)
        elif args.cmd=='find': out=skill.discover(args.repo,args.query) if args.repo else skill.catalog_search(ROOT/'references/skill-catalog.json',args.query)
        elif args.cmd=='search-plan': out=discovery.plan(read_json(args.input),args.profile)
        elif args.cmd=='search-public': out=discovery.search(args.provider,args.query,args.limit,args.topic)
        elif args.cmd=='scan-public': out=discovery.scan(args.provider,args.repo,args.query)
        elif args.cmd=='inspect-public': out=discovery.inspect(args.provider,args.repo,args.commit,args.path,args.blob_sha)
        else: out=skill.inspect(args.repo,args.blob_sha)
        print(json_text(out),end='')
        return 0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError,ImportError,subprocess.SubprocessError,zipfile.BadZipFile,URLError):
        print('Skill operation blocked: verify metadata, input, permissions, connectivity or repository state.',file=sys.stderr)
        return 2

if __name__=='__main__': raise SystemExit(main())
