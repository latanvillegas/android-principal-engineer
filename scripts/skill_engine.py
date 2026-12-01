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
from engines import skill_lifecycle as skill
from engines.common import json_text

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('validate'); a.add_argument('root',type=Path)
    a=s.add_parser('package'); a.add_argument('root',type=Path); a.add_argument('output',type=Path)
    a=s.add_parser('find'); a.add_argument('query'); a.add_argument('--repo',choices=sorted(skill.ONLINE_REPOS),help='Explicit online search of one public repository')
    a=s.add_parser('inspect'); a.add_argument('repo',choices=sorted(skill.ONLINE_REPOS)); a.add_argument('blob_sha')
    args=p.parse_args()
    try:
        if args.cmd=='validate': out=skill.validate(args.root)
        elif args.cmd=='package': out=skill.package(args.root,args.output)
        elif args.cmd=='find': out=skill.discover(args.repo,args.query) if args.repo else skill.catalog_search(ROOT/'references/skill-catalog.json',args.query)
        else: out=skill.inspect(args.repo,args.blob_sha)
        print(json_text(out),end='')
        return 0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError,ImportError,subprocess.SubprocessError,zipfile.BadZipFile,URLError):
        print('Skill operation blocked: verify metadata, input, permissions, connectivity or repository state.',file=sys.stderr)
        return 2

if __name__=='__main__': raise SystemExit(main())
