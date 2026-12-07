#!/usr/bin/env python3
"""Scoped synthetic Maven/PyPI SBOM and optional public OSV advisory review."""
import argparse
import datetime
import importlib.metadata
import json
import os
from pathlib import Path
import re
from urllib.parse import quote

import supply_chain

SCOPES = {':app:releaseRuntimeClasspath', ':app:releaseCompileClasspath',
          ':app:releaseUnitTestRuntimeClasspath', ':buildscript:classpath'}
MAX_COMPONENTS = 500

def maven_components(data):
    if not isinstance(data, dict) or data.get('schema') != 1 or not isinstance(data.get('scopes'), dict) or set(data['scopes']) != SCOPES:
        raise ValueError('Expected exact resolved synthetic Maven scopes')
    out = {}
    for scope, rows in sorted(data['scopes'].items()):
        if not isinstance(rows, list) or len(rows) > MAX_COMPONENTS:
            raise ValueError('Invalid scope inventory')
        for component in supply_chain.components(rows) if rows else []:
            item = out.setdefault(component['purl'], dict(component, properties=[]))
            item['properties'].append({'name':'inventory.scope','value':scope})
    if not out or not data['scopes'][':buildscript:classpath']:
        raise ValueError('Missing buildscript dependencies')
    return list(out.values())

def verify_buildscript_security(data, pins):
    """Validate actual selected versions, not just declared overrides."""
    rows = data['scopes'][':buildscript:classpath']
    versions = {}
    for row in rows:
        versions.setdefault(row['group']+':'+row['name'],set()).add(row['version'])
    for coordinate, version in pins.items():
        if versions.get(coordinate) != {version}:
            raise ValueError('Missing or mismatched resolved security pin: '+coordinate)

def python_components(distributions=None):
    rows = importlib.metadata.distributions() if distributions is None else distributions
    out = {}
    for dist in rows:
        name = dist.metadata.get('Name')
        version = dist.version
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}',name) or not isinstance(version,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+!_-]{0,199}',version):
            raise ValueError('Invalid installed distribution identity')
        name = re.sub(r'[-_.]+','-',name).lower()
        purl = 'pkg:pypi/'+quote(name,safe='')+'@'+quote(version,safe='')
        if name in out:
            raise ValueError('Duplicate installed Python distribution')
        properties = [{'name':'inventory.scope','value':'isolated-python-ci'}]
        expression = dist.metadata.get('License-Expression')
        if isinstance(expression,str) and 0 < len(expression) <= 512:
            properties.append({'name':'declared.license.expression','value':expression})
        out[name] = {'type':'library','name':name,'version':version,'purl':purl,'bom-ref':purl,'properties':properties}
        if len(out)>MAX_COMPONENTS:
            raise ValueError('Python inventory exceeds budget')
    if not out:
        raise ValueError('Empty Python environment')
    return list(out.values())

def inventory(components, scope):
    if not 1 <= len(components) <= MAX_COMPONENTS:
        raise ValueError('Component count outside budget')
    return {'bomFormat':'CycloneDX','specVersion':'1.5','version':1,
            'metadata':{'properties':[{'name':'inventory.scope','value':scope},
            {'name':'inventory.limitations','value':'Resolved component identities only; excludes native/system files, uncollected configurations, Gradle distribution internals, action internals and complete dependency edges.'}]},
            'components':sorted(components,key=lambda c:c['purl'])}

def scan(components, send=None):
    send = send or supply_chain.query
    results=[]
    for offset in range(0,len(components),50):
        chunk=components[offset:offset+50]
        queries=[]
        for c in chunk:
            package = {'ecosystem':'Maven','name':c['group']+':'+c['name']} if c['purl'].startswith('pkg:maven/') else {'ecosystem':'PyPI','name':c['name']}
            queries.append({'package':package,'version':c['version']})
        response=send(queries)
        rows=response.get('results') if isinstance(response,dict) else None
        if not isinstance(rows,list) or len(rows)!=len(chunk):
            raise ValueError('OSV response count mismatch')
        for c,row in zip(chunk,rows):
            if not isinstance(row,dict) or set(row)-{'vulns','next_page_token'} or row.get('next_page_token'):
                raise ValueError('Incomplete OSV response')
            vulns=row.get('vulns',[])
            if not isinstance(vulns,list) or any(not isinstance(v,dict) or not isinstance(v.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,200}',v['id']) for v in vulns):
                raise ValueError('Invalid advisory response')
            results.append({'purl':c['purl'],'advisories':sorted({v['id'] for v in vulns})})
    return {'status':'REVIEW_REQUIRED' if any(r['advisories'] for r in results) else 'NO_MATCHES_IN_COLLECTED_COMPONENTS','results':results,'queried_components':len(results)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--python',action='store_true')
    group.add_argument('--maven',type=Path)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--query-osv',action='store_true',help='Explicitly send only authorized public package coordinates to OSV')
    args=parser.parse_args()
    try:
        if args.python:
            cs=python_components(); scope='isolated-python-ci'
        else:
            if args.maven.is_symlink() or not args.maven.is_file() or args.maven.stat().st_size > 1024*1024:
                raise ValueError('Unsafe or oversized inventory')
            data=json.loads(args.maven.read_text(encoding='utf-8'))
            cs=maven_components(data); scope='synthetic-maven-scopes'
            pins=json.loads((Path(__file__).resolve().parents[1]/'references/starter-toolchain.json').read_text(encoding='utf-8'))
            verify_buildscript_security(data,pins['buildscript_security'])
        bom=inventory(cs,scope)
        commit=os.environ.get('GITHUB_SHA')
        if commit is not None and not re.fullmatch(r'[0-9a-f]{40}',commit):
            raise ValueError('Invalid candidate identity')
        args.output_dir.mkdir()
        def save(name,data):
            with (args.output_dir/name).open('x',encoding='utf-8') as handle:
                json.dump(data,handle,indent=2,sort_keys=True); handle.write('\n')
        save('sbom.cdx.json',bom)
        report={'status':'NOT_RUN','results':[]}
        if args.query_osv:
            try:
                report=scan(bom['components'])
            except (OSError,ValueError,TypeError,KeyError) as exc:
                report={'status':'INCOMPLETE','error':type(exc).__name__,'results':[]}
        report.update({'commit':commit,'scope':scope,'collected_components':len(cs),
                       'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       'note':'No matches is not a security guarantee; review coverage, licenses and all advisories independently. No retry or credential fallback.'})
        save('osv-report.json',report)
        print(json.dumps({'status':report['status'],'scope':scope,'components':len(cs)},indent=2))
        return int(args.query_osv and report['status']!='NO_MATCHES_IN_COLLECTED_COMPONENTS')
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(2,'Dependency inventory blocked: '+type(exc).__name__+'\n')

if __name__=='__main__':
    raise SystemExit(main())
