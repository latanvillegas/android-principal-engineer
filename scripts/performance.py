#!/usr/bin/env python3
"""Read-only measurements of an already installed application, and repeated-sample comparison."""
import argparse, json, math, re, statistics, subprocess
from pathlib import Path

def meminfo(text):
    # Android dumpsys summary varies by version: reject unknown or ambiguous layouts.
    m=re.findall(r'^\s*TOTAL PSS:\s*(\d+)\b',text,re.M)
    if len(m)!=1: raise ValueError('Missing or ambiguous TOTAL PSS; app must be running')
    return {'pss_kib':int(m[0])}

def sample(serial,package):
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',serial) or serial.startswith('-') or not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+',package): raise ValueError('Invalid serial or package')
    cmd=['adb','-s',serial,'shell','dumpsys','meminfo',package]
    p=subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    return {'package':package,'metrics':meminfo(p.stdout),'note':'Single PSS snapshot of an existing process, not peak RAM; independently establish release identity and workload.'}

def compare(before,after,limit):
    if not math.isfinite(limit) or limit<0: raise ValueError('Invalid regression threshold')
    for k in ('device','workload','method','package'):
        if not isinstance(before.get(k),str) or not before[k] or before[k]!=after.get(k): raise ValueError('Measurement context mismatch')
    if before.get('variant')!='release' or after.get('variant')!='release': raise ValueError('Only release measurements are supported')
    b,a=before['samples'],after['samples']
    if not isinstance(b,dict) or not b or set(b)!=set(a): raise ValueError('Metric sets mismatch')
    out={}
    for k in b:
        for vals in (b[k],a[k]):
            if not isinstance(vals,list) or len(vals)<5 or any(type(x) not in (float,int) or not math.isfinite(x) or x<0 for x in vals): raise ValueError('At least five finite nonnegative samples per metric required')
        m,n=statistics.median(b[k]),statistics.median(a[k])
        if m<=0: raise ValueError('Baseline median must be positive')
        pct=(n/m-1)*100; out[k]={'before_median':m,'after_median':n,'change_percent':pct,'regression':pct>limit,'before_n':len(b[k]),'after_n':len(a[k])}
    return {'status':'FAIL' if any(v['regression'] for v in out.values()) else 'PASS','metrics':out,'note':'Descriptive lower-is-better comparison; no statistical significance or device identity proof.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('sample'); a.add_argument('serial'); a.add_argument('package'); a.add_argument('--authorized-device',action='store_true')
    a=s.add_parser('compare'); a.add_argument('before',type=Path); a.add_argument('after',type=Path); a.add_argument('--limit',type=float,default=10)
    args=p.parse_args()
    try:
        if args.cmd=='sample':
            if not args.authorized_device: raise ValueError('Device access must be authorized')
            result=sample(args.serial,args.package)
        else: result=compare(json.loads(args.before.read_text()),json.loads(args.after.read_text()),args.limit)
        print(json.dumps(result,indent=2)); return int(result.get('status')=='FAIL')
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError): p.exit(1,'Measurement check failed; inspect authorized device or sample format.\n')
if __name__=='__main__': raise SystemExit(main())
