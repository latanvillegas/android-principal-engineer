"""Validate small task DAGs and explicit evidence traceability without launching agents."""
import re
from pathlib import PurePosixPath, Path
from .common import require,identifier,digest

def path_value(x):
    require(isinstance(x,str) and x and len(x)<=500 and not any(c in x for c in ('\\','\x00',':','*','?','[',']')),'Use literal relative file paths')
    p=PurePosixPath(x); require(not p.is_absolute() and '..' not in p.parts and str(p) not in ('.','') and str(p)==x,'Unsafe or noncanonical path')
    return x

def overlap(a,b):
    a,b=a.casefold(),b.casefold()
    return a==b or a.startswith(b+'/') or b.startswith(a+'/')
def conflict(a,b):
    return any(overlap(x,y) for x in a['writes'] for y in b['reads']+b['writes']) or any(overlap(x,y) for x in b['writes'] for y in a['reads'])
def schedule(tasks, max_parallel=3):
    require(type(max_parallel) is int and 1<=max_parallel<=8,'Invalid concurrency limit')
    require(isinstance(tasks,list) and 0<len(tasks)<=200,'Expected 1-200 tasks'); index={}
    for t in tasks:
        i=identifier(t['id']); require(i not in index,'Duplicate task ID')
        for k in ('depends_on','reads','writes'): require(isinstance(t[k],list),'Task lists required')
        require(isinstance(t.get('acceptance'),str) and t['acceptance'].strip(),'Acceptance criterion required')
        index[i]={'id':i,'depends_on':[identifier(x) for x in t['depends_on']], 'reads':[path_value(x) for x in t['reads']], 'writes':[path_value(x) for x in t['writes']], 'acceptance':t['acceptance']}
    for t in index.values(): require(set(t['depends_on'])<=set(index) and t['id'] not in t['depends_on'],'Unknown or self dependency')
    done=set(); waves=[]
    while len(done)<len(index):
        ready=[t for k,t in index.items() if k not in done and set(t['depends_on'])<=done]; require(ready,'Dependency cycle')
        wave=[]
        for t in ready:
            if len(wave)<max_parallel and not any(conflict(t,x) for x in wave): wave.append(t)
        ids=[x['id'] for x in wave]; waves.append(ids); done.update(ids)
    return {'status':'PLAN_ONLY','waves':waves,'note':'Declared paths only. No agents launched; isolate worktrees and review actual diffs before integration. Hidden shared inputs require serialization.'}

def trace(spec, evidence_root):
    root=Path(evidence_root).resolve(); require(root.is_dir(),'Evidence directory required')
    requirements=spec['requirements']; tests=spec['tests']; require(isinstance(requirements,list) and requirements and isinstance(tests,list),'Requirements/tests lists required')
    rid={}; tid={}
    for r in requirements:
        k=identifier(r['id']); require(k not in rid and isinstance(r['acceptance'],str) and r['acceptance'].strip(),'Duplicate or missing acceptance criterion'); rid[k]=r
    for t in tests:
        k=identifier(t['id']); require(k not in tid,'Duplicate test ID'); tid[k]=t
        require(isinstance(t['requirements'],list) and t['requirements'] and set(t['requirements'])<=set(rid),'Invalid test requirement mapping')
        require(t['state'] in ('PENDING','PASS','FAIL'),'Unknown test state')
        if t['state']!='PENDING':
            p=(root/path_value(t['evidence_file'])).resolve(); require(p.is_relative_to(root) and p.is_file() and p.stat().st_size<=16*1024*1024,'Missing or invalid evidence')
            require(digest(p.read_bytes())==t['sha256'],'Evidence digest mismatch')
    rows=[]
    for k in rid:
        covered=[t for t in tests if k in t['requirements']]; status='FAIL' if any(t['state']=='FAIL' for t in covered) else 'PASS_RECORDED' if covered and all(t['state']=='PASS' for t in covered) else 'PENDING'
        rows.append({'id':k,'tests':[t['id'] for t in covered],'status':status})
    return {'status':'PASS_RECORDED' if all(x['status']=='PASS_RECORDED' for x in rows) else 'INCOMPLETE','requirements':rows,'note':'Evidence hashes prove file identity, not test validity or independent review.'}
