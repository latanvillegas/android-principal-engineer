#!/usr/bin/env python3
"""Generate a component-only CycloneDX SBOM and optionally query public OSV data."""
import argparse, json, re, sys, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import quote

def components(data):
    if not isinstance(data,list) or not data: raise ValueError('Provide nonempty resolved Maven coordinate array')
    out=[]; seen=set()
    for row in data:
        if not isinstance(row,dict): raise ValueError('Expected component object')
        g,n,v=(row.get(k) for k in ('group','name','version'))
        if not all(isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_.-]+',x) for x in (g,n,v)) or v.lower() in ('latest','release','snapshot') or v.upper().endswith('-SNAPSHOT'):
            raise ValueError('Expected resolved, fixed Maven coordinates')
        purl=f'pkg:maven/{quote(g,safe="")}/{quote(n,safe="")}@{quote(v,safe="")}'
        if purl in seen: continue
        seen.add(purl); out.append({'type':'library','group':g,'name':n,'version':v,'purl':purl,'bom-ref':purl})
    return sorted(out,key=lambda x:x['purl'])

def sbom(data):
    return {'bomFormat':'CycloneDX','specVersion':'1.5','version':1,'metadata':{'properties':[{'name':'inventory.scope','value':'operator-supplied resolved Maven components only; completeness and dependency graph not established'}]},'components':components(data)}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): raise ValueError('Unexpected OSV redirect')

def query(queries):
    req=urllib.request.Request('https://api.osv.dev/v1/querybatch',data=json.dumps({'queries':queries}).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=30) as res:
        payload=res.read(8*1024*1024+1)
        if len(payload)>8*1024*1024: raise ValueError('OSV response too large')
        return json.loads(payload)

def vulnerabilities(data,send=query):
    cs=components(data); results=[]
    for i in range(0,len(cs),50):
        chunk=cs[i:i+50]; rows=send([{'package':{'ecosystem':'Maven','name':c['group']+':'+c['name']},'version':c['version']} for c in chunk])['results']
        if len(rows)!=len(chunk): raise ValueError('OSV response count mismatch')
        for c,row in zip(chunk,rows):
            if row.get('next_page_token'): raise ValueError('Paginated OSV results require additional review')
            results.append({'purl':c['purl'],'advisories':sorted({v['id'] for v in row.get('vulns',[])})})
    return {'status':'REVIEW_REQUIRED' if any(r['advisories'] for r in results) else 'NO_MATCHES_IN_SUPPLIED_COMPONENTS','results':results,'limitations':['No proof of complete dependency coverage, exploitability, license compliance or absence of vulnerabilities.']}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('inventory',type=Path); p.add_argument('--query-osv',action='store_true',help='Explicitly authorize transmission of supplied coordinates to public OSV API'); a=p.parse_args()
    try:
        data=json.loads(a.inventory.read_text()); print(json.dumps(vulnerabilities(data) if a.query_osv else sbom(data),indent=2))
    except (ValueError,TypeError,KeyError,OSError) as e: p.exit(1,f'Supply chain check failed: {type(e).__name__}: {e}\n')
if __name__=='__main__': main()
