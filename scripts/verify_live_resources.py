#!/usr/bin/env python3
"""Real read-only API probes; explicit scoped GitHub/Gitea authentication is optional."""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from engines import universal_discovery as u, resource_discovery as r
import gitea_readonly_probe as authenticated
import github_readonly_probe as github_auth

PROBES={
    'github':('chrisbanes','chrisbanes/skills'),
    'gitlab':('gitlab cli','gitlab-org/cli'),
    'gitee':('android','jeecg/JeecgBoot'),
    'gitea':('tea','gitea/tea'),
    'forgejo':('forgejo','forgejo/forgejo'),
    'codeberg':('documentation','Codeberg/Documentation'),
}

def failure(exc):
    if isinstance(exc,HTTPError):
        result={'error':'HTTPError','http_status':exc.code,'action':'STOP_NO_RETRY'}
        # Only bounded public rate-limit metadata; never dump headers, bodies or tokens.
        for name in ('Retry-After','X-RateLimit-Limit','X-RateLimit-Remaining','X-RateLimit-Reset'):
            value=exc.headers.get(name) if exc.headers else None
            if isinstance(value,str) and re.fullmatch(r'[0-9]{1,15}',value):
                result[name.lower()]=int(value)
        if exc.code==429 or result.get('x-ratelimit-remaining')==0:
            result['category']='RATE_LIMIT'
        elif exc.code in (401,403):
            result['category']='ACCESS_RESTRICTED_OR_LIMIT'
        else:
            result['category']='HTTP_FAILURE'
        return result
    if isinstance(exc,TimeoutError):
        return {'error':'TimeoutError','category':'NETWORK_TIMEOUT','action':'STOP_NO_RETRY'}
    if isinstance(exc,URLError):
        return {'error':'URLError','reason':type(exc.reason).__name__}
    return {'error':type(exc).__name__,'reason':str(exc)[:160] if isinstance(exc,ValueError) else None}

def verify(provider, *, gitea_token=None, github_token=None):
    query,selected=PROBES[provider]
    row={'provider':provider,'query':query,'mode':'LIVE_HTTP','status':'UNVERIFIED','checks':{}}
    try:
        if gitea_token is not None:
            if provider!='gitea': raise ValueError('Token cannot be used with another provider')
            authenticated.validate_token(gitea_token)
        if github_token is not None:
            if provider!='github': raise ValueError('Token cannot be used with another provider')
            github_auth.validate_token(github_token)
        mode=('AUTHENTICATED_PUBLIC_GITEA' if gitea_token is not None else
              'AUTHENTICATED_PUBLIC_GITHUB' if github_token is not None else 'ANONYMOUS_PUBLIC_HTTP')
        cache={}
        row['checks']['transport']={'requests':0,'cache_hits':0,'last_stage':'search','mode':mode,
                                    'timeout_seconds':45 if provider=='codeberg' else 15}
        def real_fetch(p,route):
            key=(p,route)
            if key in cache:
                row['checks']['transport']['cache_hits']+=1
                return cache[key]
            row['checks']['transport']['requests']+=1
            if github_token is not None:
                data=github_auth.fetch_json(p,route,github_token)
            elif gitea_token is not None:
                data=authenticated.fetch_json(p,route,gitea_token)
            else:
                data=u.fetch_json(p,route)
            # Cache only identical responses for this probe, never across runs.
            # The pinned commit and verified content checks remain mandatory.
            cache[key]=data
            if p in u.FORGE and isinstance(data,dict) and isinstance(data.get('data'),list):
                rows=data['data']
                row['checks']['response_shape']={
                    'raw_rows':len(rows),
                    'public_original_non_archived_rows':sum(
                        isinstance(x,dict) and x.get('private') is False
                        and x.get('internal') is not True and not x.get('fork')
                        and not x.get('archived') and x.get('visibility') in (None,'public')
                        for x in rows)}
            if p=='gitee' and isinstance(data,list):
                row['checks']['response_shape']={'raw_rows':len(data),'visibility_fields':[{k:x[k] for k in ('private','public','visibility','internal','fork','archived') if k in x} for x in data[:5]]}
            return data
        # Named public repositories on Gitee and Codeberg are independent of global discovery.
        # Never use this route as an automatic retry after an access restriction.
        if provider in ('gitee', 'codeberg'):
            row['checks']['search']={'status':'NOT_RUN','reason':'DIRECT_REPOSITORY_PROBE'}
            repo=selected
        else:
            result=r.search(provider,query,limit=5,fetch=real_fetch)
            candidates=result['candidates']
            if not candidates:
                row['checks']['search']={'status':'EMPTY','candidate_count':0}
                return row
            row['checks']['search']={'status':'PASS','candidate_count':len(candidates),'repositories':[x['repository'] for x in candidates]}
            repo=selected or candidates[0]['repository']
        row['repository']=repo
        row['checks']['transport']['last_stage']='tree'
        found=u.scan(provider,repo,'README',fetch=real_fetch,resource_kind='documentation')
        matches=found['matches']
        row['checks']['tree']={'status':'PASS' if matches else 'EMPTY','commit':found['commit'],'matches':len(matches),'partial':found['partial']}
        if not matches: return row
        item=min(matches,key=lambda x:(x['path'].count('/'),len(x['path']),x['path']))
        row['checks']['transport']['last_stage']='content'
        result=u.inspect(provider,repo,item['commit'],item['path'],item['blob_sha'],fetch=real_fetch,resource=True)
        if result['status']!='SOURCE_ONLY' or not result.get('content'):
            row['checks']['content']={'status':'UNVERIFIED'}
            return row
        row['checks']['content']={'status':'PASS','commit':result['commit'],'path':result['path'],
                                  'blob_sha':result['blob_sha'],'sha256':result['sha256'],'bytes':len(result['content'].encode('utf-8'))}
        row['status']='VERIFIED_DIRECT_SOURCE' if provider in ('gitee','codeberg') else 'VERIFIED_SEARCH_AND_SOURCE'
    except (ValueError,OSError,KeyError,TypeError,AttributeError,UnicodeError) as exc:
        row['failure']=failure(exc)
    return row

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--provider',choices=tuple(PROBES),action='append')
    p.add_argument('--output',type=Path)
    p.add_argument('--authenticated-gitea',action='store_true',help='Explicit authorized Gitea public-read probe using APE_GITEA_READONLY_TOKEN; no fallback')
    p.add_argument('--authenticated-github',action='store_true',help='Explicit GitHub Actions read-only probe using APE_GITHUB_READONLY_TOKEN; no fallback')
    a=p.parse_args()
    selected=list(dict.fromkeys(a.provider or ['github','gitlab','gitea','forgejo']))
    token=None
    if a.authenticated_gitea:
        if 'gitea' not in selected: p.error('Authenticated probe requires Gitea in selected providers')
        token=os.environ.pop('APE_GITEA_READONLY_TOKEN','')
    github_token=None
    if a.authenticated_github:
        if 'github' not in selected: p.error('Authenticated probe requires GitHub in selected providers')
        github_token=os.environ.pop('APE_GITHUB_READONLY_TOKEN','')
    # Credentials only enter their fixed provider adapter; missing/invalid token is UNVERIFIED.
    with ThreadPoolExecutor(max_workers=1) as pool:
        rows=list(pool.map(lambda provider: verify(provider,
            gitea_token=token if provider=='gitea' else None,
            github_token=github_token if provider=='github' else None),selected))
    report={'not_checked':[p for p in PROBES if p not in selected],'mode':'LIVE_HTTP','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'providers':rows,'status':('PASS_SELECTED' if set(selected)!=set(PROBES) else 'PASS') if all(x['status'].startswith('VERIFIED_') for x in rows) else 'INCOMPLETE',
            'note':'Real public resource requests only. Explicit authenticated GitHub and Gitea are reported separately from anonymous transport. No fallback or retry. Verification limited to these operations, repositories, time and runner.'}
    content=json.dumps(report,indent=2,ensure_ascii=True)+'\n'
    print(content,end='')
    if a.output:
        with a.output.open('x',encoding='utf-8') as handle: handle.write(content)
    return int(report['status'] not in ('PASS','PASS_SELECTED'))

if __name__=='__main__': raise SystemExit(main())
