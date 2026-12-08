#!/usr/bin/env python3
"""Read-only engineering utilities. Never builds, dispatches, publishes or edits a target."""
import argparse, hashlib, importlib.util, io, json, math, os, re, shutil, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engines.bounded_capture import capture_bytes, capture_to

WORKFLOW='.github/workflows/android-release.yml'
ADAPTIVE_WORKFLOW='.github/workflows/android-build.yml'
ARTIFACT='app-release-apk'
MAX_APK=1024*1024*1024
MAX_ARCHIVE=MAX_APK+65536
MAX_JSON=12*1024*1024

def require(ok, msg):
    if not ok: raise ValueError(msg)
def hexstr(value, n):
    require(isinstance(value,str) and re.fullmatch(r'[a-fA-F0-9]{'+str(n)+r'}',value), 'Invalid hexadecimal identity')
    return value.lower()
def repo_id(repo):
    require(re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',repo) and repo.split('/')[1] not in ('.','..'), 'Invalid owner/repo')
    return repo

def git(root,*args):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    return capture_bytes(['git','--no-replace-objects','--no-pager','-c','core.fsmonitor=false','-C',str(root),*args],env=env,max_bytes=MAX_JSON,timeout=30).decode().strip()
def detect(root):
    root=Path(root); require(root.is_dir(),'Project directory is missing')
    kinds=[]
    if (root/'pubspec.yaml').is_file() and (root/'android').is_dir(): kinds.append('flutter')
    package=root/'package.json'
    if package.is_file():
        require(not package.is_symlink() and package.stat().st_size<=512*1024,'Unsafe or oversized package manifest')
        data=json.loads(package.read_text(encoding='utf-8')); deps={**data.get('dependencies',{}),**data.get('devDependencies',{})}
        if 'react-native' in deps: kinds.append('react-native')
        if '@capacitor/android' in deps: kinds.append('capacitor')
    for base in (root,root/'android'):
        if any((base/x).is_file() for x in ('settings.gradle','settings.gradle.kts')):
            kinds.append('android-gradle'); break
    return {'technologies':kinds,'note':'Marker-based hints only; inspect actual modules, plugins and build configuration.'}

def configuration(root):
    """Bounded static hints; never evaluates Gradle, YAML, scripts or credentials."""
    import tomllib
    root=Path(root).resolve(strict=True); require(root.is_dir(),'Project directory is missing')
    rows=[]; skipped=[]; workflows=[]; bases=[root]
    def read(path):
        rel=path.relative_to(root).as_posix()
        if any(p.is_symlink() for p in (path,*path.parents) if p!=root and p.is_relative_to(root)):
            skipped.append(rel); return ''
        if not path.exists(): return ''
        try:
            require(path.is_file() and path.stat().st_size<=512*1024,'Bounded text required')
            flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
            import stat
            with os.fdopen(os.open(path,flags),'rb') as f:
                require(stat.S_ISREG(os.fstat(f.fileno()).st_mode),'Regular file required')
                raw=f.read(512*1024+1); require(len(raw)<=512*1024,'Bounded text required')
            return raw.decode('utf-8')
        except (OSError,ValueError): skipped.append(rel); return ''
    def children(path):
        if any(p.is_symlink() for p in (path,*path.parents) if p!=root and p.is_relative_to(root)):
            skipped.append(path.relative_to(root).as_posix()); return []
        if not path.is_dir(): return []
        with os.scandir(path) as entries:
            result=[]
            for item in entries:
                if len(result)>=500:
                    skipped.append(path.relative_to(root).as_posix()); return []
                result.append(Path(item.path))
        return sorted(result)
    def record(path,key,value):
        value=str(value)
        if re.fullmatch(r'[0-9]+(?:\.[0-9]+){0,3}(?:[-+][A-Za-z0-9.-]{1,32})?',value):
            rows.append({'path':path.relative_to(root).as_posix(),'key':key,'value':value})
    if (root/'android').is_dir() and not (root/'android').is_symlink(): bases.append(root/'android')
    for base in bases:
        catalog=base/'gradle/libs.versions.toml'; raw=read(catalog)
        if raw:
            try:
                data=tomllib.loads(raw); versions=data.get('versions',{})
                for key in ('agp','kotlin','ksp','gradle','compileSdk','minSdk','targetSdk','buildTools'):
                    if isinstance(versions.get(key),(str,int)): record(catalog,key,versions[key])
                for plugin in data.get('plugins',{}).values():
                    if not isinstance(plugin,dict): continue
                    key={'com.android.application':'agp','com.android.library':'agp','org.jetbrains.kotlin.android':'kotlin','org.jetbrains.kotlin.plugin.compose':'kotlin','com.google.devtools.ksp':'ksp'}.get(plugin.get('id'))
                    v=plugin.get('version')
                    if isinstance(v,dict): v=versions.get(v.get('ref'))
                    if key and isinstance(v,str): record(catalog,key,v)
            except (ValueError,TypeError,AttributeError): skipped.append(catalog.relative_to(root).as_posix())
        wrapper=base/'gradle/wrapper/gradle-wrapper.properties'
        for v in re.findall(r'gradle-([0-9.]+(?:-[A-Za-z0-9.-]+)?)-(?:bin|all)\.zip',read(wrapper)): record(wrapper,'gradle',v)
        modules=[base]+[p for p in children(base) if p.name not in ('android','build','gradle','node_modules') and not p.name.startswith('.') and p.is_dir() and not p.is_symlink()]
        for module in modules:
            for name in ('build.gradle','build.gradle.kts'):
                path=module/name; raw=read(path)
                for plugin,key in [('com.android.application','agp'),('com.android.library','agp'),('org.jetbrains.kotlin.android','kotlin'),('org.jetbrains.kotlin.plugin.compose','kotlin'),('com.google.devtools.ksp','ksp')]:
                    for v in re.findall(r'id\s*\(?[\'"]'+re.escape(plugin)+r'[\'"]\)?\s*version\s*[\'"]([0-9][A-Za-z0-9.+-]*)',raw): record(path,key,v)
                for v in re.findall(r'com\.android\.tools\.build:gradle:([0-9][A-Za-z0-9.+-]*)',raw): record(path,'agp',v)
                for key in ('compileSdk','minSdk','targetSdk','versionCode','versionName','buildToolsVersion'):
                    for value in re.findall(r'\b'+key+(r'(?:Version)?' if key in ('compileSdk','minSdk','targetSdk') else '')+r'\s*(?:=\s*|\s+)[\'"]?([0-9]+(?:\.[0-9]+){0,3}(?:[-+][A-Za-z0-9.-]+)?)',raw): record(path,key,value)
                for major,minor in re.findall(r'\bcompileSdk\s*\{\s*version\s*=\s*release\s*\(\s*(\d+)\s*\)\s*\{\s*minorApiLevel\s*=\s*(\d+)',raw): record(path,'compileSdk',major+'.'+minor)
                for v in re.findall(r'JavaVersion\.VERSION_(\d+)|jvmToolchain\s*\(\s*(\d+)\s*\)',raw): record(path,'java_target',v[0] or v[1])
    for path in children(root/'.github/workflows'):
        if path.suffix not in ('.yml','.yaml'): continue
        raw=read(path)
        if not raw: continue
        for v in re.findall(r'\bjava-version\s*:\s*[\'"]?(\d+)',raw): record(path,'ci_jdk',v)
        markers=[]
        for key,pattern in [('debug_tasks',r'\b(?:test\w*Debug\w*|lint\w*Debug\w*|assemble\w*Debug\w*)\b'),('bundle_tasks',r'\bbundle(?:\w*Release)?\b'),('aab_paths',r'\.aab\b'),('automatic_events',r'\b(?:push|pull_request|pull_request_target)\s*:'),('manual_dispatch',r'\bworkflow_dispatch\b'),('expected_commit',r'\bexpected_commit\b'),('encrypted_transfer',r'\binternal-encrypted-transfer\b'),('signing_secret_reference',r'\b(?:ANDROID_KEYSTORE_BASE64|KEYSTORE_BASE64|ANDROID_TRANSPORT_PRIVATE_KEY)\b')]:
            if re.search(pattern,raw): markers.append(key)
        workflows.append({'path':path.relative_to(root).as_posix(),'markers':markers})
    conflicts=sorted({m for w in workflows for m in w['markers'] if m in ('debug_tasks','bundle_tasks','aab_paths','automatic_events')})
    unique={tuple(r.values()):r for r in rows}
    return {'status':'REVIEW_REQUIRED','declarations':list(unique.values()),'workflows':workflows,'policy_review_markers':conflicts,'skipped':sorted(set(skipped)),'note':'Static literal hints only, including comments; not effective Gradle configuration or YAML semantics. Inspect nested modules, aliases, convention plugins, triggers, signing and actual artifacts. Never authorize dispatch or downgrade from this report.'}

def fingerprint(root,cert,toolchain):
    root=Path(root).resolve(); cert=hexstr(cert,64)
    require(isinstance(toolchain,str) and bool(toolchain.strip()),'Explicit toolchain identity required')
    require(Path(git(root,'rev-parse','--show-toplevel')).resolve()==root,'Use repository root')
    require(not git(root,'status','--porcelain=v1','--untracked-files=all','--ignore-submodules=none'),'Dirty tree; commit reviewed inputs first')
    commit=hexstr(git(root,'rev-parse','HEAD'),40); tree=hexstr(git(root,'rev-parse','HEAD^{tree}'),40)
    inputs={'commit':commit,'tree':tree,'signer':cert,'toolchain':toolchain,'policy':'apk-release-only-v3'}
    return {**inputs,'fingerprint':hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest(),'limitations':['Exact commit only. Ignored files, external inputs, mutable dependencies and runner images are not proven by Git.']}

def matching_run(run,repo,sha,workflow=WORKFLOW):
    return (workflow in (WORKFLOW,ADAPTIVE_WORKFLOW) and run.get('head_sha')==sha and run.get('event')=='workflow_dispatch' and run.get('path','').split('@')[0]==workflow and (run.get('head_repository') or {}).get('full_name','').lower()==repo.lower() and (workflow==WORKFLOW or run.get('display_title')=='Android release · '+sha))

def classify_runs(runs,repo,sha,workflow=WORKFLOW):
    repo_id(repo); sha=hexstr(sha,40)
    matches=[r for r in runs if matching_run(r,repo,sha,workflow)]
    active=[r['id'] for r in matches if r.get('status')!='completed']
    good=[r['id'] for r in matches if r.get('status')=='completed' and r.get('conclusion')=='success']
    return {'decision':'WAIT_FOR_EXISTING_RUN' if active else 'CHECK_EXISTING_ARTIFACT' if good else 'BUILD_CANDIDATE','active_run_ids':active,'successful_run_ids':good,'note':'Never dispatch automatically. Verify artifact, signer, version and external inputs before reuse.'}

def gh_api(path, binary=False, *, output=None, max_bytes=None):
    # Explicit GET and fixed host; never capture diagnostic/credential output.
    require(isinstance(path,str) and path.startswith('repos/') and len(path)<=4096
            and not any(c in path for c in '\r\n\\#') and '://' not in path,'Invalid GitHub API route')
    executable=shutil.which('gh')
    require(executable is not None and Path(executable).is_absolute(),'Reviewed gh CLI required')
    env=dict(os.environ); env.pop('GH_DEBUG',None); env.update(GH_PROMPT_DISABLED='1',GH_PAGER='cat')
    cmd=[executable,'api','--hostname','github.com','--method','GET',path]
    if binary:
        require(output is not None and type(max_bytes) is int and 0<max_bytes<=MAX_ARCHIVE,
                'Artifact download requires a bounded binary sink')
        return capture_to(cmd,output,max_bytes=max_bytes,timeout=180,env=env)
    require(output is None and max_bytes is None,'Unexpected JSON output options')
    return json.loads(capture_bytes(cmd,max_bytes=MAX_JSON,timeout=180,env=env))

def plan(repo,sha,profile='enterprise'):
    repo=repo_id(repo); sha=hexstr(sha,40)
    require(profile in ('enterprise','adaptive'),'Invalid CI profile')
    workflow=WORKFLOW if profile=='enterprise' else ADAPTIVE_WORKFLOW
    endpoint=f'repos/{repo}/actions/workflows/{workflow.rsplit("/",1)[-1]}/runs?head_sha={sha}&per_page=100'
    result=gh_api(endpoint)
    total=result['total_count']
    require(type(total) is int and 0<=total<=1000,'Large or invalid exact-commit history')
    seen=set(); active=[]; good=[]
    for page in range(1,max(1,(total+99)//100)+1):
        if page>1:
            result=gh_api(endpoint+f'&page={page}')
        rows=result['workflow_runs']
        require(result['total_count']==total and isinstance(rows,list) and len(rows)<=100,'Invalid or changing run page')
        for row in rows:
            identity=row['id']
            require(type(identity) is int and identity>0 and identity not in seen,'Invalid or duplicate run identity')
            seen.add(identity)
        state=classify_runs(rows,repo,sha,workflow)
        active.extend(state['active_run_ids']); good.extend(state['successful_run_ids'])
        del rows,result
    require(len(seen)==total,'Incomplete or changing run history; retry read-only plan')
    return {'decision':'WAIT_FOR_EXISTING_RUN' if active else 'CHECK_EXISTING_ARTIFACT' if good else 'BUILD_CANDIDATE',
            'active_run_ids':active,'successful_run_ids':good,'note':state['note']}

def artifact_hash(data):
    stream=io.BytesIO(data) if isinstance(data,bytes) else data
    # Reject multi-entry/ZIP64 archives before zipfile allocates directory metadata.
    stream.seek(0,os.SEEK_END); size=stream.tell()
    require(22<=size<=MAX_ARCHIVE,'Invalid artifact archive size')
    stream.seek(max(0,size-65557)); tail=stream.read(65557)
    pos=tail.rfind(b'PK\x05\x06')
    require(pos>=0 and len(tail)-pos>=22,'Missing ZIP directory record')
    _,disk,cd_disk,disk_count,count,cd_size,cd_offset,comment=struct.unpack_from('<4s4H2IH',tail,pos)
    end=size-len(tail)+pos
    require(disk==cd_disk==0 and disk_count==count==1 and 46<=cd_size<=65536
            and cd_offset+cd_size==end and len(tail)-pos==22+comment,'Invalid or oversized ZIP directory')
    if end>=20:
        stream.seek(end-20)
        require(stream.read(4)!=b'PK\x06\x07','ZIP64 directory not supported for bounded single APK')
    with zipfile.ZipFile(stream) as z:
        infos=z.infolist(); require(len(infos)==1 and infos[0].filename=='app-release.apk','Artifact must contain one exact APK')
        i=infos[0]; require(0<i.file_size<=MAX_APK and not i.is_dir() and (i.external_attr>>16)&0o170000 != 0o120000,'Invalid APK entry')
        require(i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and not i.flag_bits&1,
                'Unsupported or encrypted APK compression')
        with z.open(i) as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        return {'sha256':digest,'size_bytes':i.file_size}

def verify_remote(repo,sha,run_id,expected_sha):
    repo=repo_id(repo); sha=hexstr(sha,40); expected_sha=hexstr(expected_sha,64)
    require(type(run_id) is int and run_id>0,'Invalid run ID')
    run=gh_api(f'repos/{repo}/actions/runs/{run_id}')
    workflow=run.get('path','').split('@')[0]
    require(matching_run(run,repo,sha,workflow) and run.get('status')=='completed' and run.get('conclusion')=='success','Run identity or result mismatch')
    data=gh_api(f'repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100')
    rows=data['artifacts']; names=[x.get('name') for x in rows]
    require(data['total_count']==len(rows) and names.count(ARTIFACT)==1 and names.count('internal-encrypted-transfer')<=1 and set(names)<={ARTIFACT,'internal-encrypted-transfer'},'Expected one final APK and at most one encrypted internal transfer')
    if workflow==ADAPTIVE_WORKFLOW: require(names==[ARTIFACT],'Adaptive release must contain exactly one APK artifact')
    a=next(x for x in rows if x.get('name')==ARTIFACT)
    size=a.get('size_in_bytes')
    require(a.get('expired') is False and type(a.get('id')) is int and a['id']>0 and type(size) is int and 0<size<=MAX_ARCHIVE,'Missing, expired or oversized release artifact')
    server_digest=a.get('digest')
    require(isinstance(server_digest,str) and re.fullmatch(r'sha256:[a-f0-9]{64}',server_digest),'Artifact archive digest missing or invalid')
    with tempfile.TemporaryFile(mode='w+b') as archive:
        received=gh_api(f"repos/{repo}/actions/artifacts/{a['id']}/zip",binary=True,output=archive,max_bytes=size)
        require(received==size and archive.tell()==size,'Artifact archive size mismatch')
        archive.seek(0)
        require(server_digest=='sha256:'+hashlib.file_digest(archive,'sha256').hexdigest(),'Artifact archive digest missing or mismatched')
        result=artifact_hash(archive)
    require(result['sha256']==expected_sha,'APK digest mismatch')
    return {**result,'status':'REMOTE_ARTIFACT_MATCHED','repository':repo,'commit':sha,'run_id':run_id,'artifact_id':a['id'],'artifact_count':len(rows),'final_only':names==[ARTIFACT],'note':'Run and bytes verified. Separately verify APK signature, manifest, version, reviewed workflow and current inputs.'+(' Historical/internal transfer remains: not evidence of completed single-artifact cleanup.' if names!=[ARTIFACT] else '')}

def verify_existing(apk,sdk,appid,cert,build_tools="35.0.0"):
    apk=Path(apk); sdk=Path(sdk); cert=hexstr(cert,64)
    require(apk.name=='app-release.apk' and apk.is_file() and not apk.is_symlink(),'Expected exact verified APK filename')
    path=Path(__file__).resolve().parents[1]/'templates/native-kotlin/.github/release-tools/release_apk.py'
    spec=importlib.util.spec_from_file_location('release_checks',path); release=importlib.util.module_from_spec(spec); spec.loader.exec_module(release)
    require(isinstance(build_tools,str) and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',build_tools),'Explicit stable Build Tools version required')
    release.inspect_zip(apk)
    tools=sdk/'build-tools'/build_tools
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
    s=sub.add_parser('detect'); s.add_argument('root',type=Path); s.add_argument('--details',action='store_true')
    s=sub.add_parser('fingerprint'); s.add_argument('root',type=Path); s.add_argument('--cert',required=True); s.add_argument('--toolchain',required=True)
    s=sub.add_parser('ci-plan'); s.add_argument('repo'); s.add_argument('commit'); s.add_argument('--profile',choices=('enterprise','adaptive'),default='enterprise')
    s=sub.add_parser('verify-remote'); s.add_argument('repo'); s.add_argument('commit'); s.add_argument('run_id',type=int); s.add_argument('sha256')
    s=sub.add_parser('verify-existing'); s.add_argument('apk',type=Path); s.add_argument('--sdk',type=Path,required=True); s.add_argument('--application-id',required=True); s.add_argument('--cert',required=True); s.add_argument('--build-tools',default='35.0.0')
    s=sub.add_parser('metrics'); s.add_argument('before',type=Path); s.add_argument('after',type=Path); s.add_argument('--limit',type=float,default=10)
    a=p.parse_args()
    try:
        if a.cmd=='detect':
            out=detect(a.root)
            if a.details: out['configuration']=configuration(a.root)
        elif a.cmd=='fingerprint': out=fingerprint(a.root,a.cert,a.toolchain)
        elif a.cmd=='ci-plan': out=plan(a.repo,a.commit,a.profile)
        elif a.cmd=='verify-remote': out=verify_remote(a.repo,a.commit,a.run_id,a.sha256)
        elif a.cmd=='verify-existing': out=verify_existing(a.apk,a.sdk,a.application_id,a.cert,a.build_tools)
        else: out=metrics(json.loads(a.before.read_text()),json.loads(a.after.read_text()),a.limit)
        print(json.dumps(out,indent=2)); return int(out.get('status')=='FAIL')
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
        print(f'Check failed: {type(e).__name__}: {e}',file=sys.stderr); return 1
if __name__=='__main__': raise SystemExit(main())
