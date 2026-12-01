"""Prepare isolated task handoffs and validate declared completion records; never launches agents."""
from . import planning
from .brand import profile_name, text_field
from .common import require, identifier

def prepare(tasks,profile,max_parallel=3):
    profile=profile_name(profile)
    plan=planning.schedule(tasks,max_parallel)
    index={}
    for task in tasks:
        resources=task.get('resources',[])
        require(isinstance(resources,list) and len(resources)<=30,'Invalid exclusive resource list')
        resources=[identifier(r).casefold() for r in resources]
        require(len(set(resources))==len(resources),'Duplicate resource')
        index[task['id']]={'id':task['id'],'context':text_field(task['context'],'task context',4000),
                           'reads':task['reads'],'writes':task['writes'],'depends_on':task['depends_on'],
                           'exclusive_resources':resources,
                           'acceptance':text_field(task['acceptance'],'acceptance',1000)}
    waves=[]
    for wave in plan['waves']:
        groups=[]
        for key in wave:
            task=index[key]
            for group in groups:
                held={r for j in group for r in index[j]['exclusive_resources']}
                if not held.intersection(task['exclusive_resources']):
                    group.append(key); break
            else:
                groups.append([key])
        waves.extend(groups)
    return {'status':'PLAN_ONLY','profile':profile,'waves':waves,'handoffs':list(index.values()),
            'note':'Dispatch only using actual available authorized agent tools; separate workspaces, no shared mutable resources. Verify actual diffs, tests and evidence before integration. No agent has been launched.'}


def review(tasks,results,profile,max_parallel=3):
    plan=prepare(tasks,profile,max_parallel)
    expected={t['id']:t for t in plan['handoffs']}
    require(isinstance(results,list) and len(results)<=len(expected),'Invalid result list')
    seen=set(); issues=[]
    for r in results:
        key=identifier(r['id'])
        require(key in expected and key not in seen,'Unknown or duplicate result')
        seen.add(key)
        require(r['state'] in ('PASS','FAIL','PENDING'),'Invalid state')
        changed=r.get('changed_files',[])
        require(isinstance(changed,list) and len(changed)<=1000,'Invalid changed file list')
        for path in changed:
            path=planning.path_value(path)
            # Casefold only for conservative scheduling; exact case required for declared permitted edits.
            if not any(path==p or path.startswith(p+'/') for p in expected[key]['writes']):
                issues.append({'id':key,'issue':'Out-of-scope declared change','path':path})
        if r['state']!='PASS':
            issues.append({'id':key,'issue':'Result is not PASS'})
        evidence=r.get('evidence_sha256','')
        import re
        if not isinstance(evidence,str) or not re.fullmatch('[a-f0-9]{64}',evidence):
            issues.append({'id':key,'issue':'Missing valid evidence digest'})
    for key in expected.keys()-seen:
        issues.append({'id':key,'issue':'Missing result'})
    return {'status':'REVIEW' if issues else 'DECLARED_RECORDS_ONLY','issues':issues,
            'note':'Declared result review only; independently compare Git diffs and evidence hashes, and run integration tests. No execution or test success inferred.'}
