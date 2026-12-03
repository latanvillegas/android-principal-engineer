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
from engines import universal_discovery as universal, resource_discovery as resources
from engines.resource_paths import KINDS
from engines import external_discovery as external, resource_intelligence as intelligence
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
    s.add_parser('sources')
    a=s.add_parser('universal-plan'); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(PROFILES),required=True)
    a=s.add_parser('search-source'); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('query'); a.add_argument('--limit',type=int,default=10); a.add_argument('--topic',choices=discovery.TOPICS,default='skills'); a.add_argument('--cache-output',type=Path)
    a=s.add_parser('scan-source'); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('repo'); a.add_argument('query')
    a=s.add_parser('inspect-source'); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('repo'); a.add_argument('commit'); a.add_argument('path'); a.add_argument('blob_sha')
    a=s.add_parser('rank-sources'); a.add_argument('input',type=Path); a.add_argument('query'); a.add_argument('--profile',type=str.upper,choices=tuple(PROFILES),required=True); a.add_argument('--kind',choices=KINDS)
    a=s.add_parser('read-cache'); a.add_argument('input',type=Path); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('query'); a.add_argument('--max-age-minutes',type=int,default=60)
    s.add_parser('resource-sources')
    a=s.add_parser('resource-plan'); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(PROFILES),required=True)
    a=s.add_parser('search-resource'); a.add_argument('provider',choices=tuple(universal.SOURCES)+tuple(resources.ADDITIONAL)); a.add_argument('query'); a.add_argument('--kind',choices=KINDS,default='any'); a.add_argument('--limit',type=int,default=10)
    a.add_argument('--github-cli',action='store_true',help='Use existing authorized gh login for public GitHub metadata only'); a.add_argument('--cache-output',type=Path); a.add_argument('--ranked',action='store_true',help='Classify and rank bounded metadata; no approval')
    a=s.add_parser('license-evidence'); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('repo'); a.add_argument('commit'); a.add_argument('path'); a.add_argument('blob_sha')
    a=s.add_parser('catalog-find'); a.add_argument('query',help='Search via already installed reviewed Skills CLI; no install')
    a=s.add_parser('scan-resource'); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('repo'); a.add_argument('query'); a.add_argument('--kind',choices=KINDS,default='any')
    a=s.add_parser('inspect-resource'); a.add_argument('provider',choices=tuple(universal.SOURCES)); a.add_argument('repo'); a.add_argument('commit'); a.add_argument('path'); a.add_argument('blob_sha')
    args=p.parse_args()
    try:
        if args.cmd=='validate': out=skill.validate(args.root)
        elif args.cmd=='package': out=skill.package(args.root,args.output)
        elif args.cmd=='find': out=skill.discover(args.repo,args.query) if args.repo else skill.catalog_search(ROOT/'references/skill-catalog.json',args.query)
        elif args.cmd=='search-plan': out=discovery.plan(read_json(args.input),args.profile)
        elif args.cmd=='search-public': out=discovery.search(args.provider,args.query,args.limit,args.topic)
        elif args.cmd=='scan-public': out=discovery.scan(args.provider,args.repo,args.query)
        elif args.cmd=='inspect-public': out=discovery.inspect(args.provider,args.repo,args.commit,args.path,args.blob_sha)
        elif args.cmd=='sources': out=universal.registry()
        elif args.cmd=='universal-plan': out=universal.plan(read_json(args.input),args.profile)
        elif args.cmd=='search-source':
            out=universal.search(args.provider,args.query,args.limit,args.topic)
            if args.cache_output: universal.cache_write(args.cache_output,out)
        elif args.cmd=='scan-source': out=universal.scan(args.provider,args.repo,args.query)
        elif args.cmd=='inspect-source': out=universal.inspect(args.provider,args.repo,args.commit,args.path,args.blob_sha)
        elif args.cmd=='rank-sources': out=resources.rank(read_json(args.input),args.query,args.profile,args.kind)
        elif args.cmd=='read-cache': out=universal.cache_read(args.input,args.provider,args.query,args.max_age_minutes)
        elif args.cmd=='resource-sources': out=resources.sources()
        elif args.cmd=='resource-plan': out=resources.plan(read_json(args.input),args.profile)
        elif args.cmd=='search-resource':
            if args.github_cli and args.provider != 'github':
                raise ValueError('GitHub CLI is only valid for GitHub public metadata search')
            search = intelligence.ranked_search if args.ranked else resources.search
            out=search(args.provider,args.query,args.limit,args.kind,fetch=external.github_search_json if args.github_cli else None)
            if args.github_cli: out['transport']='GITHUB_CLI'
            if args.cache_output: universal.cache_write(args.cache_output,out)
        elif args.cmd=='license-evidence': out=intelligence.license_evidence(args.provider,args.repo,args.commit,args.path,args.blob_sha)
        elif args.cmd=='catalog-find': out=external.catalog_find(args.query)
        elif args.cmd=='scan-resource': out=universal.scan(args.provider,args.repo,args.query,resource_kind=args.kind)
        elif args.cmd=='inspect-resource': out=universal.inspect(args.provider,args.repo,args.commit,args.path,args.blob_sha,resource=True)
        else: out=skill.inspect(args.repo,args.blob_sha)
        print(json_text(out),end='')
        return 0
    except (ValueError,OSError,KeyError,TypeError,UnicodeError,ImportError,subprocess.SubprocessError,zipfile.BadZipFile,URLError,AttributeError):
        print('Skill operation blocked: verify metadata, input, permissions, connectivity or repository state.',file=sys.stderr)
        return 2

if __name__=='__main__': raise SystemExit(main())
