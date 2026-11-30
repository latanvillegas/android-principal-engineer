#!/usr/bin/env python3
"""Combine authenticated APK verification with store and upgrade preflight; never publish."""
import argparse,json,re,subprocess
from pathlib import Path
import controller,engine,store_ready

def upgrade(previous,current,sdk,app,cert):
    old=engine.verify_existing(previous,sdk,app,cert); new=engine.verify_existing(current,sdk,app,cert)
    if new['version_code']<=old['version_code']: raise ValueError('Version code must increase')
    return {'status':'UPGRADE_IDENTITY_PASSED','previous':old,'current':new,'note':'Actual installation, migrations and preservation of data still require device testing.'}

def store(repo,commit,run,apk,sdk,app,cert,listing):
    q=controller.quality(repo,commit,run,apk,sdk,app,cert)
    evidence={**q['local'],'commit':q['remote']['commit'],'run_url':f'https://github.com/{engine.repo_id(repo)}/actions/runs/{run}'}
    result=store_ready.validate(json.loads(listing.read_text()),evidence,apk,listing.parent)
    return {'status':'AUTHENTICATED_APK_AND_LISTING_PREFLIGHT_PASSED','artifact':q,'listing':result,'note':'Review current store rules, prior release history and device evidence; no upload or approval occurred.'}

def stable(repo,commit,run,tag,apk,sdk,app,cert,expected_sha,api=None):
    from urllib.parse import quote
    api=api or engine.gh_api; repo=engine.repo_id(repo); commit=engine.hexstr(commit,40); expected_sha=engine.hexstr(expected_sha,64)
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,127}',tag) or '..' in tag: raise ValueError('Invalid tag')
    local=engine.verify_existing(apk,sdk,app,cert)
    if local['sha256']!=expected_sha: raise ValueError('Expected reviewed original digest does not match')
    r=api(f'repos/{repo}/actions/runs/{run}')
    if not engine.matching_run(r,repo,commit) or r.get('status')!='completed' or r.get('conclusion')!='success': raise ValueError('Original run identity mismatch')
    rel=api(f'repos/{repo}/releases/tags/{quote(tag,safe="")}')
    if rel.get('tag_name')!=tag or rel.get('draft') is not False or rel.get('prerelease') is not False: raise ValueError('Expected a stable published release')
    if api(f'repos/{repo}/commits/{quote(tag,safe="")}')['sha']!=commit: raise ValueError('Release tag does not identify reviewed commit')
    assets=rel['assets']; matches=[a for a in assets if a.get('name')=='app-release.apk']
    if len(matches)!=1 or any(a.get('name','').lower().endswith(('.apk','.aab','.apks','.xapk')) and a.get('name')!='app-release.apk' for a in assets): raise ValueError('Unexpected Android release assets')
    a=matches[0]
    if a.get('digest')!='sha256:'+expected_sha or a.get('size')!=local['size_bytes'] or a.get('state')!='uploaded': raise ValueError('Release asset identity mismatch')
    return {'status':'STABLE_RELEASE_MATCHED','local':local,'tag':tag,'commit':commit,'run_id':run,'note':'Requires a trusted original digest recorded before artifact expiry. A successful run and matching release asset alone do not prove historical build provenance.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    for name in ('upgrade','store','stable'):
        s=sub.add_parser(name); s.add_argument('apk',type=Path); s.add_argument('--sdk',type=Path,required=True); s.add_argument('--app',required=True); s.add_argument('--cert',required=True)
        if name=='upgrade': s.add_argument('--previous',type=Path,required=True)
        else:
            s.add_argument('--repo',required=True); s.add_argument('--commit',required=True); s.add_argument('--run',type=int,required=True)
            if name=='store': s.add_argument('--listing',type=Path,required=True)
            else: s.add_argument('--tag',required=True); s.add_argument('--expected-sha',required=True)
    a=p.parse_args()
    try:
        if a.cmd=='upgrade': result=upgrade(a.previous,a.apk,a.sdk,a.app,a.cert)
        elif a.cmd=='store': result=store(a.repo,a.commit,a.run,a.apk,a.sdk,a.app,a.cert,a.listing)
        else: result=stable(a.repo,a.commit,a.run,a.tag,a.apk,a.sdk,a.app,a.cert,a.expected_sha)
        print(json.dumps(result,indent=2))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError): p.exit(1,'Release check failed; inspect trusted input and evidence.\n')
if __name__=='__main__': main()
