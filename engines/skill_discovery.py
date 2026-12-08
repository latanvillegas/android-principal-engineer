"""Bounded public repository discovery and immutable skill inspection. No install or execution."""
import base64
import datetime
import hashlib
import json
import re
from pathlib import PurePosixPath
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from .common import require, digest
from .brand import profile_name
from . import resource_paths as resources

HOSTS={'github':'https://api.github.com/', 'gitlab':'https://gitlab.com/api/v4/'}
TOPICS=('skills','agent-skills','claude-skills','ai-skills')
SHA=re.compile(r'[a-f0-9]{40}')
SEGMENT=re.compile(r'[A-Za-z0-9_.-]{1,100}')
MAX_BYTES=12*1024*1024
MAX_SOURCE=256*1024

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect blocked; review public source URL')

def public_json(provider,path):
    require(provider in HOSTS and isinstance(path,str) and not path.startswith('/') and '://' not in path,'Invalid public API route')
    request=Request(HOSTS[provider]+path, headers={'Accept':'application/json','User-Agent':'android-principal-engineer-skill-discovery'})
    opener=build_opener(NoRedirect())
    with opener.open(request,timeout=15) as response:
        require(response.geturl()==request.full_url,'Unexpected response URL')
        raw=response.read(MAX_BYTES+1)
        require(len(raw)<=MAX_BYTES,'Response exceeds byte budget')
    return json.loads(raw)

def query_text(value):
    require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._+-]{0,119}',value.strip()),'Use short non-sensitive public technical keywords, not URLs or search operators')
    return ' '.join(value.strip().split())

def repo_name(value,provider):
    require(provider in HOSTS and isinstance(value,str) and len(value)<=300,'Invalid repository identity')
    parts=value.split('/')
    require((len(parts)==2 if provider=='github' else 2<=len(parts)<=8)
            and all(SEGMENT.fullmatch(p) and p not in ('.','..') for p in parts),'Invalid repository path')
    return value

def source_path(value):
    require(isinstance(value,str) and len(value)<=500 and '\\' not in value,'Invalid source path')
    path=PurePosixPath(value)
    require(not path.is_absolute() and str(path)==value and path.name=='SKILL.md'
            and all(SEGMENT.fullmatch(p) and p not in ('.','..') for p in path.parts),'Only a literal SKILL.md path is accepted')
    return value

def sha(value):
    require(isinstance(value,str) and SHA.fullmatch(value),'Expected immutable Git SHA')
    return value

def checked():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def search(provider,query,limit=10,topic='skills',fetch=None):
    require(provider in HOSTS and type(limit) is int and 1<=limit<=30,'Invalid search provider or limit')
    require(topic in TOPICS,'Unsupported GitHub topic')
    query=query_text(query); fetch=fetch or public_json
    if provider=='github':
        data=fetch(provider,'search/repositories?'+urlencode({'q':query+' topic:'+topic+' is:public archived:false','per_page':limit,'sort':'updated','order':'desc'}))
        rows=data['items']
        partial=bool(data.get('incomplete_results') or data.get('total_count',len(rows))>limit)
    else:
        data=fetch(provider,'projects?'+urlencode({'search':query,'visibility':'public','archived':'false','simple':'true','per_page':limit,'order_by':'last_activity_at','sort':'desc'}))
        rows=data; partial=len(rows)>=limit
    require(isinstance(rows,list),'Invalid search response')
    candidates=[]; seen=set()
    for row in rows[:limit]:
        if row.get('archived') or row.get('fork') or row.get('private') or row.get('visibility')!='public':
            continue
        name=repo_name(row['full_name' if provider=='github' else 'path_with_namespace'],provider)
        if name.casefold() in seen: continue
        seen.add(name.casefold())
        candidates.append({'repository':name,'url':('https://github.com/' if provider=='github' else 'https://gitlab.com/')+name,
                           'description':str(row.get('description') or '')[:500],
                           'stars':row.get('stargazers_count' if provider=='github' else 'star_count'),
                           'last_update':row.get('pushed_at' if provider=='github' else 'last_activity_at'),
                           'license_hint':(row.get('license') or {}).get('spdx_id') if provider=='github' else None,
                           'status':'UNREVIEWED_REPOSITORY'})
    return {'status':'DISCOVERY_ONLY','provider':provider,'query':query,'topic':topic if provider=='github' else None,
            'checked_at':checked(),'candidates':candidates,'partial':partial,
            'note':'Repository metadata, not verified skills. Scan selected repositories and inspect immutable source; popularity is not a security, relevance or license verdict.'}

def context(provider,repo,fetch):
    name=repo_name(repo,provider)
    if provider=='github':
        prefix='repos/'+name
        meta=fetch(provider,prefix)
        require(meta.get('visibility')=='public' and meta.get('private') is False and meta.get('full_name','').casefold()==name.casefold(),'Expected selected public GitHub repository')
    else:
        meta=fetch(provider,'projects/'+quote(name,safe='')+'?license=true')
        require(meta.get('visibility')=='public' and meta.get('path_with_namespace','').casefold()==name.casefold(),'Expected selected public GitLab project')
        pid=meta['id']; require(type(pid) is int and pid>0,'Invalid project ID')
        prefix='projects/'+str(pid)
    return prefix,meta

def scan(provider,repo,query,fetch=None,*,resource_kind='skill'):
    resources.kind(resource_kind)
    require(provider in HOSTS,'Unknown provider')
    query=query_text(query); fetch=fetch or public_json
    prefix,meta=context(provider,repo,fetch)
    branch=meta.get('default_branch')
    require(isinstance(branch,str) and 1<=len(branch)<=200,'Missing default branch')
    if provider=='github':
        commit=fetch(provider,prefix+'/commits/'+quote(branch,safe=''))
        ref=sha(commit['sha']); tree=sha(commit['commit']['tree']['sha'])
        data=fetch(provider,prefix+'/git/trees/'+tree+'?recursive=1')
        entries=data['tree']; partial=bool(data.get('truncated'))
    else:
        commit=fetch(provider,prefix+'/repository/commits/'+quote(branch,safe=''))
        ref=sha(commit['id'])
        # Root entries first: recursive pagination can otherwise omit README or LICENSE.
        entries=fetch(provider,prefix+'/repository/tree?'+urlencode({'ref':ref,'recursive':'false','per_page':100,'page':1}))
        require(isinstance(entries,list) and len(entries)<=100,'Invalid root tree page')
        partial=True
        for page in range(1,4):
            rows=fetch(provider,prefix+'/repository/tree?'+urlencode({'ref':ref,'recursive':'true','per_page':100,'page':page}))
            require(isinstance(rows,list) and len(rows)<=100,'Invalid tree page')
            entries.extend(rows)
            if len(rows)<100:
                partial=False; break
    require(isinstance(entries,list),'Invalid tree')
    matches=[]; seen=set(); words=query.casefold().split()
    for item in entries:
        path=item.get('path','')
        if item.get('type')!='blob' or item.get('mode') not in ('100644','100755') or not resources.match(path,resource_kind):
            continue
        if not all(w in path.casefold() or w in repo.casefold() for w in words):
            continue
        resources.path_value(path)
        if path in seen: continue
        seen.add(path)
        matches.append({'path':path,'blob_sha':sha(item['sha' if provider=='github' else 'id']),
                        'commit':ref,'kind':resources.classify(path),'status':'UNREVIEWED_SKILL' if resource_kind=='skill' else 'UNREVIEWED_RESOURCE'})
        if len(matches)==100: partial=True; break
    return {'status':'DISCOVERY_ONLY','provider':provider,'repository':repo,'commit':ref,'checked_at':checked(),
            'matches':matches,'partial':partial,'archived':bool(meta.get('archived')),
            'note':'Bounded file-name discovery only. Empty result does not prove no skill exists. No source executed.'}

def inspect(provider,repo,commit,path,blob_sha,fetch=None,*,resource=False):
    require(provider in HOSTS,'Unknown provider')
    commit=sha(commit); path=resources.path_value(path) if resource else source_path(path); blob_sha=sha(blob_sha)
    fetch=fetch or public_json
    prefix,meta=context(provider,repo,fetch)
    if provider=='github':
        data=fetch(provider,prefix+'/contents/'+quote(path,safe='/')+'?'+urlencode({'ref':commit}))
        require(data.get('type')=='file' and data.get('path')==path and data.get('sha')==blob_sha,'Unexpected GitHub source identity')
    else:
        data=fetch(provider,prefix+'/repository/files/'+quote(path,safe='')+'?'+urlencode({'ref':commit}))
        require(data.get('file_path')==path and data.get('commit_id')==commit and data.get('blob_id')==blob_sha,'Unexpected GitLab source identity')
    size=data.get('size')
    require(type(size) is int and 0<size<=MAX_SOURCE and data.get('encoding')=='base64','Invalid or oversized skill source')
    raw=base64.b64decode(''.join(data['content'].split()),validate=True)
    # Git SHA-1 object identity is a compatibility check, not cryptographic authentication.
    require(len(raw)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw, usedforsecurity=False).hexdigest()==blob_sha,'Git source hash mismatch')
    if provider=='gitlab' and data.get('content_sha256'):
        require(digest(raw)==data['content_sha256'],'GitLab content digest mismatch')
    license_meta=meta.get('license') or {}
    return {'status':'SOURCE_ONLY','provider':provider,'repository':repo,'commit':commit,'path':path,'blob_sha':blob_sha,
            'sha256':digest(raw),'license_hint':license_meta.get('spdx_id') or license_meta.get('key'),
            'content':raw.decode('utf-8'),'checked_at':checked(),
            'note':'Untrusted source. License metadata is only a hint; review actual license, referenced files, dependencies, permissions and behavior before use. No automatic install or execution.'}

def plan(spec,profile):
    profile=profile_name(profile)
    require(isinstance(spec,dict),'Expected capability request')
    gap=spec['gap']; require(gap in ('covered','partial','missing'),'Unknown capability gap')
    explicit=spec.get('explicit_search',False); require(type(explicit) is bool,'Expected explicit-search boolean')
    if gap=='covered' and not explicit:
        return {'status':'PLAN_ONLY','profile':profile,'action':'REUSE_EXISTING','note':'No unnecessary external search.'}
    query=query_text(spec['keywords'])
    budgets={'FAST':3,'STANDARD':6,'PRODUCTION':10,'ENTERPRISE':10}
    return {'status':'PLAN_ONLY','profile':profile,'action':'SEARCH_RELEVANT_PUBLIC_SOURCES','keywords':query,
            'candidate_budget':budgets[profile],'providers':['github','gitlab'],
            'review':['task fit','immutable source','actual license','referenced scripts and dependencies','permissions and network behavior','compatibility and tests'],
            'note':'Use existing authorized web/connectors first. Search with generic public keywords only; stop at access restrictions. Do not upload task code, secrets or user data. No execution or installation.'}
