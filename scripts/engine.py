#!/usr/bin/env python3
"""Read-only engineering utilities. Never builds, dispatches, publishes or edits a target."""
import argparse, hashlib, importlib.util, io, json, math, os, re, subprocess, sys, zipfile
from pathlib import Path

WORKFLOW='.github/workflows/android-release.yml'
ARTIFACT='app-release-apk'
MAX_APK=1024*1024*1024

def require(ok, msg):
    if not ok: raise ValueError(msg)
def hexstr(value, n):
    require(isinstance(value,str) and re.fullmatch(r'[a-fA-F0-9]{'+str(n)+r'}',value), 'Invalid hexadecimal identity')
    return value.lower()
def repo_id(repo):
    require(re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',repo) and repo.split('/')[1] not in ('.','..'), 'Invalid owner/repo')
    return repo

def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.PIPE,timeout=30).decode().strip()
def detect(root):
    root=Path(root); require(root.is_dir(),'Project directory is missing')
    kinds=[]
    if (root/'pubspec.yaml').is_file() and (root/'android').is_dir(): kinds.append('flutter')
    if (root/'package.json').is_file():
        data=json.loads((root/'package.json').read_text()); deps={**data.get('dependencies',{}),**data.get('devDependencies',{})}
        if 'react-native' in deps: kinds.append('react-native')
        if '@capacitor/android' in deps: kinds.append('capacitor')
    for base in (root,root/'android'):
        if any((base/x).is_file() for x in ('settings.gradle','settings.gradle.kts')):
            kinds.append('android-gradle'); break
    return {'technologies':kinds,'note':'Marker-based hints only; inspect actual modules, plugins and build configuration.'}

def fingerprint(root,cert,toolchain):
    root=Path(root).resolve(); cert=hexstr(cert,64)
    require(isinstance(toolchain,str) and bool(toolchain.strip()),'Explicit toolchain identity required')
    require(Path(git(root,'rev-parse','--show-toplevel')).resolve()==root,'Use repository root')
    require(not git(root,'status','--porcelain=v1','--untracked-files=all','--ignore-submodules=none'),'Dirty tree; commit reviewed inputs first')
    commit=hexstr(git(root,'rev-parse','HEAD'),40); tree=hexstr(git(root,'rev-parse','HEAD^{tree}'),40)
    inputs={'commit':commit,'tree':tree,'signer':cert,'toolchain':toolchain,'policy':'apk-release-only-v3'}
    return {**inputs,'fingerprint':hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest(),'limitations':['Exact commit only. Ignored files, external inputs, mutable dependencies and runner images are not proven by Git.']}

def matching_run(run,repo,sha):
    return (run.get('head_sha')==sha and run.get('event')=='workflow_dispatch' and run.get('path','').split('@')[0]==WORKFLOW and (run.get('head_repository') or {}).get('full_name','').lower()==repo.lower())

def classify_runs(runs,repo,sha):
    repo_id(repo); sha=hexstr(sha,40)
    matches=[r for r in runs if matching_run(r,repo,sha)]
    active=[r['id'] for r in matches if r.get('status')!='completed']
    good=[r['id'] for r in matches if r.get('status')=='completed' and r.get('conclusion')=='success']
    return {'decision':'WAIT_FOR_EXISTING_RUN' if active else 'CHECK_EXISTING_ARTIFACT' if good else 'BUILD_CANDIDATE','active_run_ids':active,'successful_run_ids':good,'note':'Never dispatch automatically. Verify artifact, signer, version and external inputs before reuse.'}

def gh_api(path, binary=False):
    # Explicit GET, fixed GitHub host, no user-supplied arbitrary URLs or credential output.
    env=dict(os.environ); env.pop('GH_DEBUG',None); env['GH_PROMPT_DISABLED']='1'
    p=subprocess.run(['gh','api','--hostname','github.com','--method','GET',path],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180,env=env)
    if p.returncode: raise ValueError('GitHub API request failed; check authentication, permissions and rate limits')
    return p.stdout if binary else json.loads(p.stdout)

def plan(repo,sha):
    repo=repo_id(repo); sha=hexstr(sha,40)
    result=gh_api(f'repos/{repo}/actions/workflows/android-release.yml/runs?head_sha={sha}&per_page=100')
    require(result['total_count']<=100,'More than 100 matching runs; inspect pagination before deciding')
    return classify_runs(result['workflow_runs'],repo,sha)

def artifact_hash(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist(); require(len(infos)==1 and infos[0].filename=='app-release.apk','Artifact must contain one exact APK')
        i=infos[0]; require(0<i.file_size<=MAX_APK and not i.is_dir() and (i.external_attr>>16)&0o170000 != 0o120000,'Invalid APK entry')
        with z.open(i) as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        return {'sha256':digest,'size_bytes':i.file_size}

def verify_remote(repo,sha,run_id,expected_sha):
    repo=repo_id(repo); sha=hexstr(sha,40); expected_sha=hexstr(expected_sha,64)
    require(type(run_id) is int and run_id>0,'Invalid run ID')
    run=gh_api(f'repos/{repo}/actions/runs/{run_id}')
    require(matching_run(run,repo,sha) and run.get('status')=='completed' and run.get('conclusion')=='success','Run identity or result mismatch')
    data=gh_api(f'repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100')
    rows=data['artifacts']; names=[x.get('name') for x in rows]
    require(data['total_count']==len(rows) and names.count(ARTIFACT)==1 and names.count('internal-encrypted-transfer')<=1 and set(names)<={ARTIFACT,'internal-encrypted-transfer'},'Expected one final APK and at most one encrypted internal transfer')
    a=next(x for x in rows if x.get('name')==ARTIFACT); require(a.get('name')==ARTIFACT and a.get('expired') is False and type(a.get('id')) is int and 0<a.get('size_in_bytes',0)<=MAX_APK+65536,'Missing, expired or oversized release artifact')
    archive=gh_api(f"repos/{repo}/actions/artifacts/{a['id']}/zip",binary=True)
    server_digest=a.get('digest')
    require(isinstance(server_digest,str) and server_digest=='sha256:'+hashlib.sha256(archive).hexdigest(),'Artifact archive digest missing or mismatched')
    result=artifact_hash(archive); require(result['sha256']==expected_sha,'APK digest mismatch')
    return {**result,'status':'REMOTE_ARTIFACT_MATCHED','repository':repo,'commit':sha,'run_id':run_id,'artifact_id':a['id'],'note':'Run and bytes verified. Separately verify APK signature, manifest, version, reviewed workflow and current inputs.'}

def verify_existing(apk,sdk,appid,cert):
    apk=Path(apk); sdk=Path(sdk); cert=hexstr(cert,64)
    require(apk.name=='app-release.apk' and apk.is_file() and not apk.is_symlink(),'Expected exact verified APK filename')
    path=Path(__file__).resolve().parents[1]/'templates/native-kotlin/.github/release-tools/release_apk.py'
    spec=importlib.util.spec_from_file_location('release_checks',path); release=importlib.util.module_from_spec(spec); spec.loader.exec_module(release)
    release.inspect_zip(apk)
    tools=sdk/'build-tools/35.0.0'
    release.run(tools/'zipalign','-c','-P','16','4',apk)
    release.verify_cert(release.run(tools/'apksigner','verify','--verbose','--print-certs',apk,capture=True),cert)
    code,name=release.verify_manifest(release.run(sdk/'cmdline-tools/latest/bin/apkanalyzer','manifest','print',apk,capture=True),appid)
    require(code.isdecimal() and int(code)>0,'Invalid version code')
    with apk.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    return {'status':'APK_CHECKS_PASSED','application_id':appid,'version_code':int(code),'version_name':name,'certificate_sha256':cert,'sha256':digest,'size_bytes':apk.stat().st_size,'note':'Read-only inspection; no Android compilation or proof of device behavior.'}

def metrics(before,after,limit):
    require(isinstance(before,dict) and before and set(before)==set(after),'Metric sets must be nonempty and identical')
    require(type(limit) in (int,float) and math.isfinite(limit) and limit>=0,'Invalid percentage limit')
    changes={}
    for k,v in before.items():
        a=after[k]; require(type(v) in (int,float) and type(a) in (int,float) and math.isfinite(v) and math.isfinite(a) and v>0 and a>=0,'Metrics must be finite nonnegative measurements with positive baselines')
        changes[k]=100*(a/v-1)
    regressions=sorted(k for k,v in changes.items() if v>limit)
    return {'status':'FAIL' if regressions else 'PASS','regressions':regressions,'change_percent':changes,'note':'Lower-is-better metrics only. Same device, workload, build type and methodology required; measurement authenticity is not verified.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('detect'); s.add_argument('root',type=Path)
    s=sub.add_parser('fingerprint'); s.add_argument('root',type=Path); s.add_argument('--cert',required=True); s.add_argument('--toolchain',required=True)
    s=sub.add_parser('ci-plan'); s.add_argument('repo'); s.add_argument('commit')
    s=sub.add_parser('verify-remote'); s.add_argument('repo'); s.add_argument('commit'); s.add_argument('run_id',type=int); s.add_argument('sha256')
    s=sub.add_parser('verify-existing'); s.add_argument('apk',type=Path); s.add_argument('--sdk',type=Path,required=True); s.add_argument('--application-id',required=True); s.add_argument('--cert',required=True)
    s=sub.add_parser('metrics'); s.add_argument('before',type=Path); s.add_argument('after',type=Path); s.add_argument('--limit',type=float,default=10)
    a=p.parse_args()
    try:
        if a.cmd=='detect': out=detect(a.root)
        elif a.cmd=='fingerprint': out=fingerprint(a.root,a.cert,a.toolchain)
        elif a.cmd=='ci-plan': out=plan(a.repo,a.commit)
        elif a.cmd=='verify-remote': out=verify_remote(a.repo,a.commit,a.run_id,a.sha256)
        elif a.cmd=='verify-existing': out=verify_existing(a.apk,a.sdk,a.application_id,a.cert)
        else: out=metrics(json.loads(a.before.read_text()),json.loads(a.after.read_text()),a.limit)
        print(json.dumps(out,indent=2)); return int(out.get('status')=='FAIL')
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
        print(f'Check failed: {type(e).__name__}: {e}',file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
