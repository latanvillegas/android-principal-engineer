"""Conservative Git tree comparison and non-binding duration forecasting."""
import math, os, re, statistics, subprocess
from pathlib import Path
from .common import require,number,digest,json_text

def git(root,*args):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    return subprocess.run(['git','--no-replace-objects','--no-pager','-c','core.fsmonitor=false','-C',str(root),*args],env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20).stdout

def commit(value):
    require(isinstance(value,str) and re.fullmatch('[0-9a-f]{40}',value),'Full lowercase Git SHA required'); return value

def tree(root,sha):
    sha=commit(sha); require(git(root,'cat-file','-t',sha).strip()==b'commit','Expected commit object')
    entries={}
    for record in git(root,'ls-tree','-r','-z',sha).split(b'\x00'):
        if not record: continue
        meta,path=record.split(b'\t',1); mode,kind,obj=meta.decode('ascii').split(' ')
        # Gitlinks and symlinks cannot establish complete build inputs.
        require(kind=='blob' and mode in ('100644','100755'),'Submodule or symbolic link requires separate input review')
        key=path.decode('utf-8'); require(key not in entries,'Duplicate tree path'); entries[key]=[mode,obj]
    return entries

def candidate(root,before,after,cert,toolchain,exclude=()):
    root=Path(root).resolve(); require(root.is_dir(),'Checkout required'); require(Path(git(root,'rev-parse','--show-toplevel').decode().strip()).resolve()==root,'Use root checkout')
    require(not git(root,'status','--porcelain=v1','--untracked-files=all','--ignore-submodules=none'),'Review and commit dirty inputs')
    require(re.fullmatch('[0-9a-f]{64}',cert or '') is not None,'Expected signing certificate digest')
    require(re.fullmatch('[0-9a-f]{64}',toolchain or '') is not None,'Expected reviewed toolchain digest')
    require(git(root,'rev-parse','HEAD').decode().strip()==after,'After commit must be checked out')
    require(isinstance(exclude,(list,tuple)) and len(set(exclude))==len(exclude),'Explicit unique documentation paths required')
    a,b=tree(root,before),tree(root,after)
    for x in exclude:
        require(isinstance(x,str) and re.fullmatch(r'(README|CHANGELOG|CONTRIBUTING)(\.[A-Za-z0-9_-]+)?\.md',x),'Only explicit root documentation paths may be excluded')
        require(x in a or x in b,'Excluded path not in either commit')
    changed=sorted(x for x in set(a)|set(b) if a.get(x)!=b.get(x)); excluded=set(exclude)
    def fp(entries): return digest(json_text({'tree':sorted((x,y) for x,y in entries.items() if x not in excluded),'certificate':cert,'toolchain':toolchain,'excluded':sorted(excluded)}).encode())
    f1,f2=fp(a),fp(b)
    return {'status':'REVIEW_EQUIVALENT_INPUTS' if f1==f2 else 'BUILD_INPUTS_CHANGED','before':before,'after':after,'before_fingerprint':f1,'after_fingerprint':f2,'changed':changed,'explicit_exclusions':sorted(excluded),'note':'Candidate only. Commit-sensitive versioning, Git history, external dependencies, secrets, runner image, generated inputs and documentation consumed by build can change outputs. Never dispatch or accept reuse automatically.'}

def forecast(samples,timeout_cap=55):
    require(isinstance(samples,list) and len(samples)>=5 and len(samples)<=1000,'At least five comparable successful runs required'); number(timeout_cap,1,1440)
    for n in samples: number(n,0.01,timeout_cap)
    s=sorted(samples); p90=s[math.ceil(.9*len(s))-1]
    return {'observed_median_minutes':statistics.median(s),'observed_p90_minutes':p90,'forecast_minutes':min(timeout_cap,math.ceil(p90*1.2)),'hard_reservation_minutes':timeout_cap,'samples':len(s),'note':'Advisory only. Preserve the controller hard timeout reservation, actual job-duration accounting and authorization. Not billing or guaranteed savings.'}
