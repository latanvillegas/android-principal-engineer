#!/usr/bin/env python3
"""Remove only the current run's encrypted transfer after verified release upload."""
import argparse
import json
import os
import re
import time
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Unexpected GitHub API redirect')

def require(condition, message):
    if not condition:
        raise ValueError(message)

def positive(value):
    require(isinstance(value,str) and re.fullmatch(r'[1-9][0-9]{0,19}',value),
            'Invalid artifact or run ID')
    return int(value)

def finalize(*, probe=False, preview=False):
    require(not (probe and preview), 'Select only one cleanup mode')
    require(os.environ.get('GITHUB_ACTIONS')=='true','Only GitHub Actions is supported')
    repo=os.environ['GITHUB_REPOSITORY']
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo)
            and all(x not in ('.','..') for x in repo.split('/')), 'Invalid repository')
    require(os.environ.get('GITHUB_API_URL')=='https://api.github.com','Only GitHub.com API is supported')
    run=positive(os.environ['GITHUB_RUN_ID'])
    transfer=positive(os.environ['TRANSFER_ARTIFACT_ID'])
    final=positive(os.environ['FINAL_ARTIFACT_ID'])
    require(transfer!=final,'Artifact identities must differ')
    token=os.environ['GH_TOKEN']; require(bool(token),'Missing scoped Actions token')
    transfer_name='artifact-cleanup-probe-transfer' if probe else ('preview-signing-input' if preview else 'internal-encrypted-transfer')
    final_name='artifact-cleanup-probe-final' if probe else ('app-branch-test-apk' if preview else 'app-release-apk')
    allowed={transfer:transfer_name,final:final_name}
    base='https://api.github.com/repos/'+repo+'/actions/'
    opener=build_opener(NoRedirect())
    def api(path,method='GET'):
        req=Request(base+path,method=method,headers={
            'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json',
            'X-GitHub-Api-Version':'2022-11-28','User-Agent':'ape-release-artifact-cleanup'})
        with opener.open(req,timeout=20) as response:
            require(response.geturl()==req.full_url,'Unexpected API response URL')
            if method=='DELETE':
                require(response.status==204,'Artifact deletion did not return HTTP 204')
                return None
            raw=response.read(1024*1024+1)
            require(len(raw)<=1024*1024,'Artifact listing too large')
            return json.loads(raw)
    def listing():
        data=api(f'runs/{run}/artifacts?per_page=100')
        rows=data['artifacts']
        require(isinstance(rows,list) and data['total_count']==len(rows)<=100,'Incomplete artifact listing')
        result={}
        for row in rows:
            ident=row['id']
            require(type(ident) is int and ident in allowed and ident not in result
                    and row['name']==allowed[ident], 'Unexpected artifact in this workflow run; no broad deletion')
            owner=row.get('workflow_run')
            if owner is not None:
                require(owner.get('id')==run,'Artifact run identity mismatch')
            result[ident]=row
        return result
    def valid_final(rows):
        row=rows.get(final)
        return row is not None and row.get('expired') is False and type(row.get('size_in_bytes')) is int and row['size_in_bytes']>0
    # Allow a short delay for REST indexing, not for HTTP failures or access denials.
    for i in range(5):
        rows=listing()
        if valid_final(rows):
            break
        if i<4: time.sleep(2)
    require(valid_final(rows),'Verified final artifact not visible; keep transfer for recovery')
    if transfer in rows:
        api(f'artifacts/{transfer}','DELETE')
    for i in range(5):
        rows=listing()
        require(valid_final(rows),'Final artifact unavailable after cleanup')
        if set(rows)=={final}:
            break
        if i<4: time.sleep(2)
    require(set(rows)=={final},'Expected precisely one final artifact; cleanup incomplete')
    print(f'FINAL_ARTIFACT_VERIFIED run={run} artifact={final} name={final_name} count=1')
    if probe:
        # A lifecycle probe uses real service calls but no APK; remove its last disposable file too.
        api(f'artifacts/{final}','DELETE')
        for i in range(5):
            rows=listing()
            if not rows: break
            if i<4: time.sleep(2)
        require(not rows,'Disposable lifecycle probe cleanup incomplete')
        print('LIVE_ARTIFACT_LIFECYCLE_PASSED count=0')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--probe',action='store_true',help='Use distinct disposable lifecycle-probe names; no APK')
    p.add_argument('--preview',action='store_true',help='Remove only the current preview signing input')
    args=p.parse_args()
    finalize(probe=args.probe, preview=args.preview)

if __name__=='__main__':
    main()
