"""Summarize explicitly scored fresh-context agent evaluations, never launch a model."""
from pathlib import Path
from .common import require,identifier,digest
from .planning import path_value

def evaluate(cases,records,root):
    root=Path(root).resolve(); require(root.is_dir(),'Evidence directory required')
    require(isinstance(cases,list) and cases and isinstance(records,list),'Expected cases and records'); ids=[identifier(x['id']) for x in cases]; require(len(set(ids))==len(ids),'Duplicate case')
    seen=set(); transcript_paths=set(); results={i:{'control':[],'skill':[]} for i in ids}
    for r in records:
        i=r['case']; arm=r['arm']; rep=r['rep']; require(i in results and arm in ('control','skill') and type(rep) is int and 1<=rep<=100,'Invalid evaluation identity')
        require((i,arm,rep) not in seen,'Duplicate evaluation'); seen.add((i,arm,rep))
        require(type(r['pass']) is bool and r.get('fresh_context') is True and r.get('manual_review') is True,'Reviewed fresh-context outcome required')
        p=(root/path_value(r['transcript'])).resolve(); require(p.is_relative_to(root) and p.is_file() and p.stat().st_size<=16*1024*1024,'Invalid transcript path')
        require(p not in transcript_paths,'Transcript path reused across evaluation repetitions'); transcript_paths.add(p)
        require(digest(p.read_bytes())==r['sha256'],'Transcript digest mismatch'); results[i][arm].append(r['pass'])
    out={}; complete=True
    for i,arms in results.items():
        c,s=arms['control'],arms['skill']; ready=len(c)>=5 and len(s)>=5; complete &= ready
        out[i]={'control_n':len(c),'skill_n':len(s),'control_pass':sum(c),'skill_pass':sum(s),'status':'INCOMPLETE' if not ready else 'NO_BASELINE_FAILURE' if all(c) else 'OBSERVED_IMPROVEMENT' if all(s) else 'SKILL_FAILURE_OBSERVED'}
    return {'status':'RECORDED_RESULTS' if complete else 'INCOMPLETE','cases':out,'note':'Manual scores and transcript identity only; no independent execution, no causal or statistical guarantee.'}
