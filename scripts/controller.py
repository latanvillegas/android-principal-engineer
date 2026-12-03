#!/usr/bin/env python3
"""Persistent task state, conservative CI planning and explicit authorized dispatch."""
import argparse, datetime as dt, hashlib, json, math, os, re, sqlite3, subprocess, sys
from pathlib import Path
import engine

MODES={
 'CREATE':['principal-architect','product-engineer','android-engineer','qa-engineer'],
 'MAINTAIN':['android-engineer','qa-engineer'], 'ENHANCE':['android-engineer','ui-ux-engineer','qa-engineer'],
 'REPAIR':['android-engineer','qa-engineer'], 'OPTIMIZE':['performance-engineer','qa-engineer'],
 'REVERSE':['reverse-engineer','security-engineer'], 'AUDIT':['security-engineer','supply-chain-auditor'],
 'MODERNIZE':['principal-architect','kotlin-java-expert','qa-engineer'], 'RELEASE':['ci-economy-engineer','ci-cd-engineer','store-release-engineer'],
 'STORE':['store-release-engineer','documentation-engineer'], 'RECOVER':['autonomous-orchestrator','qa-engineer']}
TRANSITIONS={'NEW':{'PLANNED','BLOCKED'},'PLANNED':{'IMPLEMENTING','BLOCKED'},'IMPLEMENTING':{'REVIEWED','BLOCKED'},'REVIEWED':{'CI_PENDING','IMPLEMENTING','BLOCKED'},'CI_PENDING':{'VERIFIED','BLOCKED','IMPLEMENTING'},'VERIFIED':{'DELIVERED','BLOCKED'},'BLOCKED':{'PLANNED'},'DELIVERED':set()}

def require(ok,msg):
    if not ok: raise ValueError(msg)
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def open_db(path):
    path=Path(path).absolute(); require(path.parent.is_dir() and not path.is_symlink(),'Use an existing trusted state directory')
    # State never belongs in the target checkout; caller chooses a separate directory.
    if not path.exists():
        try:
            fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
        except FileExistsError: pass
    conn=sqlite3.connect(path,timeout=10); conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA busy_timeout=10000')
    conn.executescript('''CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, mode TEXT NOT NULL, repository TEXT NOT NULL, commit_sha TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL); CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, task_id TEXT NOT NULL, state TEXT NOT NULL, evidence TEXT NOT NULL, timestamp TEXT NOT NULL); CREATE TABLE IF NOT EXISTS dispatches(repository TEXT NOT NULL, commit_sha TEXT NOT NULL, status TEXT NOT NULL, timestamp TEXT NOT NULL, PRIMARY KEY(repository,commit_sha));''')
    return conn

def new_task(db,task,mode,repo,sha):
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',task) and mode in MODES,'Invalid task or mode'); engine.repo_id(repo); sha=engine.hexstr(sha,40)
    with db: db.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?)',(task,mode,repo.lower(),sha,'NEW',now()))
    return status(db,task)
def status(db,task):
    row=db.execute('SELECT * FROM tasks WHERE id=?',(task,)).fetchone(); require(row is not None,'Unknown task')
    result=dict(row); result['profiles']=MODES[row['mode']]; result['events']=[dict(x) for x in db.execute('SELECT state,evidence,timestamp FROM events WHERE task_id=? ORDER BY id',(task,))]; return result

def advance(db,task,expected,target,evidence):
    require(target in TRANSITIONS.get(expected,set()),'Illegal transition')
    # Store only a digest, never raw user instructions, secrets, or logs.
    evidence=engine.hexstr(evidence,64)
    with db:
        n=db.execute('UPDATE tasks SET state=? WHERE id=? AND state=?',(target,task,expected)).rowcount
        require(n==1,'State changed or task missing')
        db.execute('INSERT INTO events(task_id,state,evidence,timestamp) VALUES(?,?,?,?)',(task,target,evidence,now()))
    return status(db,task)

def seconds(start,end):
    a=dt.datetime.fromisoformat(start.replace('Z','+00:00')); b=dt.datetime.fromisoformat(end.replace('Z','+00:00'))
    require(a.tzinfo and b.tzinfo and b>=a,'Invalid job timestamps'); return (b-a).total_seconds()

def job_minutes(jobs):
    require(isinstance(jobs,list),'Invalid jobs data')
    total=0
    for j in jobs:
        if j.get('conclusion')=='skipped': continue
        require(j.get('status')=='completed' and j.get('started_at') and j.get('completed_at'),'Unknown or incomplete runner usage')
        total+=math.ceil(seconds(j['started_at'],j['completed_at'])/60)
    return total

def remote_plan(repo,sha,budget,api=None):
    api=api or engine.gh_api; repo=engine.repo_id(repo); sha=engine.hexstr(sha,40)
    require(type(budget) is int and budget>=0,'Invalid budget')
    meta=api(f'repos/{repo}'); branch=meta['default_branch']; require(isinstance(branch,str) and branch and len(branch)<256,'Invalid default branch'); require(branch == 'main','Protected production release requires main as default branch; do not change settings automatically')
    from urllib.parse import quote
    head=api(f'repos/{repo}/commits/{quote(branch,safe="")}')['sha']; require(head==sha,'Reviewed commit is not current default branch')
    data=api(f'repos/{repo}/actions/workflows/android-release.yml/runs?per_page=100')
    require(data['total_count']<=100,'Run history exceeds safe page limit; use reviewed pagination or reset budget window externally')
    runs=data['workflow_runs']; require(len(runs)==data['total_count'],'Incomplete run history')
    # All active runs block dispatch, regardless of commit. Failed/unknown historical runs count toward the exact-commit budget.
    active=[r['id'] for r in runs if r.get('status')!='completed']; same=[r for r in runs if engine.matching_run(r,repo,sha)]
    good=[r['id'] for r in same if r.get('status')=='completed' and r.get('conclusion')=='success']
    spent=0; attempts=0; completed_builds=set()
    for r in same:
        if r.get('status')!='completed': continue
        count=r.get('run_attempt',1); require(type(count) is int and 1<=count<=3,'Unexpected rerun history')
        attempts+=count
        for attempt in range(1,count+1):
            j=api(f'repos/{repo}/actions/runs/{r["id"]}/attempts/{attempt}/jobs?per_page=100'); require(j['total_count']<=100 and j['total_count']==len(j['jobs']),'Incomplete jobs history')
            spent+=job_minutes(j['jobs'])
            if any(job.get('name')=='build' and job.get('status')=='completed' and job.get('conclusion')=='success' for job in j['jobs']):
                completed_builds.add(r['id'])
    # A successful build may already have a usable encrypted handoff. Block a full retry
    # even if the transfer has expired: recovery or a new build needs separate review.
    decision='WAIT' if active else 'VERIFY_EXISTING' if good or completed_builds else 'STOP_BUDGET' if attempts>=3 or spent+58>budget else 'DISPATCH_CANDIDATE'
    recovery_note=' Review successful build jobs in runs '+','.join(map(str,sorted(completed_builds)))+' before any new dispatch; verify a retained CMS transfer and consider authorized sign-only recovery, or cleanup-only recovery when signing/upload succeeded. This is not a signed APK or approval.' if completed_builds and not good else ''
    return {'decision':decision,'repository':repo.lower(),'commit':sha,'branch':branch,'active_runs':active,'successful_runs':good,'observed_runner_minutes':spent,'attempts':attempts,'reserved_max_minutes':58,'budget_minutes':budget,'note':'Estimate from completed job durations, not a billing statement. Exact commit only. Manual or cross-host dispatch can race.'+recovery_note}

def preflight(root,sha):
    root=Path(root).resolve(); require(root.is_dir(),'Missing checkout')
    require(Path(engine.git(root,'rev-parse','--show-toplevel')).resolve()==root,'Use checkout root')
    require(engine.git(root,'rev-parse','HEAD')==engine.hexstr(sha,40),'Checkout commit mismatch')
    require(not engine.git(root,'status','--porcelain=v1','--untracked-files=all','--ignore-submodules=none'),'Commit reviewed inputs before dispatch')
    workflow=root/engine.WORKFLOW; cert=root/'.github/release-tools/transport-cert.pem'
    for f in (workflow,cert):
        require(f.is_file() and not f.is_symlink(),'Missing standard workflow or public transport certificate; inspect existing project with engine.py detect ROOT --details before adapting')
        require(bool(engine.git(root,'ls-files','--',str(f.relative_to(root)))),'Release input is not tracked')
    w=workflow.read_text(); require('expected_commit:' in w and 'internal-encrypted-transfer' in w and 'ANDROID_TRANSPORT_PRIVATE_KEY' in w,'Expected reviewed v4 release workflow; review and adapt existing CI without weakening policy')
    require('PRIVATE KEY' not in cert.read_text(),'Transport private key must never be committed')
    subprocess.run(['openssl','x509','-in',str(cert),'-checkend','0','-noout'],check=True,timeout=15,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if (root/'gradle/wrapper/gradle-wrapper.jar').exists() or (root/'gradle/wrapper/gradle-wrapper.properties').exists():
        import check_wrapper
        check_wrapper.verify(root)
    return {'status':'STATIC_PREFLIGHT_PASSED','commit':sha,'note':'Presence and identity checks only; human review, configuration, secrets and CI tests remain required.'}

def dispatch(db,repo,sha,budget,authorized,api=None,sender=None,root=None):
    require(authorized,'Explicit authorization required for dispatch')
    # A shared local ledger prevents concurrent dispatch by this controller. Unknown outcomes must be reconciled manually.
    repo=engine.repo_id(repo).lower(); sha=engine.hexstr(sha,40)
    if root is not None: preflight(root,sha)
    elif sender is None: raise ValueError('A reviewed clean checkout is required')
    plan=remote_plan(repo,sha,budget,api)
    require(plan['decision']=='DISPATCH_CANDIDATE',f"Dispatch blocked: {plan['decision']}")
    with db:
        db.execute('INSERT INTO dispatches VALUES(?,?,?,?)',(repo,sha,'PENDING_OR_UNKNOWN',now()))
    if sender is None:
        def sender():
            env=dict(os.environ); env.pop('GH_DEBUG',None); env['GH_PROMPT_DISABLED']='1'
            subprocess.run(['gh','workflow','run','android-release.yml','--repo','github.com/'+repo,'--ref',plan['branch'],'--field',f'expected_commit={sha}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60,env=env)
    sender()
    with db: db.execute('UPDATE dispatches SET status=? WHERE repository=? AND commit_sha=?',('REQUEST_SENT',repo,sha))
    return {**plan,'decision':'REQUEST_SENT','note':'Dispatch accepted by CLI, not proof of run success. Reconcile via GitHub API; do not retry unknown requests.'}

def reconcile(db,repo,sha,run_id,api=None):
    api=api or engine.gh_api; repo=engine.repo_id(repo).lower(); sha=engine.hexstr(sha,40)
    require(type(run_id) is int and run_id>0,'Invalid run ID')
    r=api(f'repos/{repo}/actions/runs/{run_id}')
    require(engine.matching_run(r,repo,sha) and r.get('status')=='completed' and r.get('conclusion') in ('failure','cancelled','timed_out','startup_failure'),'Only a confirmed terminal unsuccessful matching run permits retry')
    with db:
        row=db.execute('SELECT timestamp FROM dispatches WHERE repository=? AND commit_sha=?',(repo,sha)).fetchone(); require(row is not None,'No outstanding request')
        require(dt.datetime.fromisoformat(r['created_at'].replace('Z','+00:00'))>=dt.datetime.fromisoformat(row['timestamp'])-dt.timedelta(seconds=5),'Run predates dispatch claim')
        db.execute('DELETE FROM dispatches WHERE repository=? AND commit_sha=?',(repo,sha))
    return {'status':'FAILED_REQUEST_RECONCILED','run_id':run_id,'note':'Correct root cause before any authorized retry; a fresh plan still enforces budget.'}

def quality(repo,sha,run_id,apk,sdk,app,cert,build_tools="35.0.0"):
    local=engine.verify_existing(apk,sdk,app,cert,build_tools)
    remote=engine.verify_remote(repo,sha,run_id,local['sha256'])
    require(local['size_bytes']==remote['size_bytes'],'Remote size mismatch')
    return {'status':'ARTIFACT_CHECKS_PASSED','local':local,'remote':remote,'limitations':['Device tests, security review, store approval and external inputs require separate evidence.']}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--db',type=Path); sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('new'); s.add_argument('task'); s.add_argument('mode',choices=MODES); s.add_argument('repo'); s.add_argument('commit')
    s=sub.add_parser('status'); s.add_argument('task')
    s=sub.add_parser('advance'); s.add_argument('task'); s.add_argument('expected'); s.add_argument('target'); s.add_argument('evidence_sha256')
    for name in ('plan','dispatch'):
        s=sub.add_parser(name); s.add_argument('repo'); s.add_argument('commit'); s.add_argument('--budget',type=int,required=True)
        if name=='dispatch':
            s.add_argument('--authorized',action='store_true'); s.add_argument('--root',type=Path,required=True)
    s=sub.add_parser('preflight'); s.add_argument('root',type=Path); s.add_argument('commit')
    s=sub.add_parser('reconcile'); s.add_argument('repo'); s.add_argument('commit'); s.add_argument('run_id',type=int)
    s=sub.add_parser('quality'); s.add_argument('repo'); s.add_argument('commit'); s.add_argument('run_id',type=int); s.add_argument('apk',type=Path); s.add_argument('--sdk',type=Path,required=True); s.add_argument('--app',required=True); s.add_argument('--cert',required=True); s.add_argument('--build-tools',default='35.0.0')
    a=p.parse_args(); db=None
    try:
        if a.cmd=='preflight': out=preflight(a.root,a.commit)
        elif a.cmd=='plan': out=remote_plan(a.repo,a.commit,a.budget)
        elif a.cmd=='quality': out=quality(a.repo,a.commit,a.run_id,a.apk,a.sdk,a.app,a.cert,a.build_tools)
        else:
            require(a.db is not None,'State database required'); db=open_db(a.db)
            if a.cmd=='new': out=new_task(db,a.task,a.mode,a.repo,a.commit)
            elif a.cmd=='status': out=status(db,a.task)
            elif a.cmd=='advance': out=advance(db,a.task,a.expected,a.target,a.evidence_sha256)
            elif a.cmd=='dispatch': out=dispatch(db,a.repo,a.commit,a.budget,a.authorized,root=a.root)
            else: out=reconcile(db,a.repo,a.commit,a.run_id)
        print(json.dumps(out,indent=2)); return 0
    except (ValueError,OSError,KeyError,TypeError,sqlite3.Error,subprocess.SubprocessError) as e:
        print(f'Controller blocked: {type(e).__name__}: {e if isinstance(e,ValueError) else "inspect trusted inputs and local state"}',file=sys.stderr); return 1
    finally:
        if db: db.close()
if __name__=='__main__': raise SystemExit(main())
