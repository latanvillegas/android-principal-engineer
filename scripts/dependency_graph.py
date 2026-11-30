#!/usr/bin/env python3
"""Convert the reviewed CI release-runtime inventory into scoped CycloneDX components."""
import argparse,json
from pathlib import Path
import supply_chain

def convert(data):
    if not isinstance(data,dict) or data.get('scope')!=':app:releaseRuntimeClasspath' or not isinstance(data.get('edges'),list): raise ValueError('Expected release runtime inventory')
    edges=data['edges']; seen=set()
    for e in edges:
        if not isinstance(e,dict) or set(e)!={'from','to'} or any(not isinstance(v,str) or not v or len(v)>1024 for v in e.values()): raise ValueError('Invalid resolution edge')
        seen.add((e['from'],e['to']))
    if not data.get('components'):
        if data.get('components')!=[]: raise ValueError('Invalid components array')
        bom={'bomFormat':'CycloneDX','specVersion':'1.5','version':1,'components':[],'metadata':{'properties':[]}}
    else: bom=supply_chain.sbom(data['components'])
    bom['metadata']['properties']=[{'name':'inventory.scope','value':data['scope']},{'name':'inventory.limitations','value':'CI summary supplied by operator; runtime Maven components only; excludes build plugins, local files, bundled native libraries and non-Maven packages'}]
    # Gradle display names are not canonical purls, so keep graph separately, never fabricate dependency references.
    return {'sbom':bom,'resolved_edges':[{'from':a,'to':b} for a,b in sorted(seen)],'note':'Review source run provenance and coverage; no assertion of complete SBOM.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('inventory',type=Path); a=p.parse_args()
    try: print(json.dumps(convert(json.loads(a.inventory.read_text())),indent=2))
    except (ValueError,OSError,KeyError,TypeError): p.exit(1,'Invalid resolved dependency inventory.\n')
