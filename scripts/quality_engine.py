#!/usr/bin/env python3
"""Android Principal Engineer v5 offline quality tools. No Android compilation or automatic mutation."""
import argparse, json, sqlite3, subprocess, sys, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engines import logo_review,billing,retention,market_research,discovery,research,copy_review,dispatch,design_handoff,diagrams,assets,design_extract,interaction,brand,design,motion,database,safety,planning,ci_economy,diagnostics,reporting,measurements,evaluation
from engines import color_intelligence
from engines.common import read_json,json_text,require

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    color_intelligence.register(s, brand.PROFILES)
    for name in ('palette','icon','playground'):
        a=s.add_parser(name); a.add_argument('seed'); a.add_argument('output',type=Path)
    a=s.add_parser('design-system'); a.add_argument('input',type=Path); a.add_argument('output',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('logo-audit'); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('brand-audit'); a.add_argument('approved',type=Path); a.add_argument('observed',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('extract-design'); a.add_argument('root',type=Path); a.add_argument('output',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('interaction-review'); a.add_argument('input',type=Path)
    a=s.add_parser('diagram'); a.add_argument('input',type=Path); a.add_argument('output',type=Path); a.add_argument('--format',choices=diagrams.FORMATS,required=True)
    a=s.add_parser('asset-batch'); a.add_argument('root',type=Path); a.add_argument('input',type=Path); a.add_argument('output',type=Path)
    a=s.add_parser('design-preset'); a.add_argument('name',choices=design_handoff.PRESETS); a.add_argument('brand'); a.add_argument('revision'); a.add_argument('output',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('token-hierarchy'); a.add_argument('input',type=Path); a.add_argument('components',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('prototype'); a.add_argument('input',type=Path); a.add_argument('output',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    a=s.add_parser('dispatch-plan'); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True); a.add_argument('--max-parallel',type=int,default=3)
    a=s.add_parser('dispatch-review'); a.add_argument('input',type=Path); a.add_argument('results',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True); a.add_argument('--max-parallel',type=int,default=3)
    for name in ('research-route','research-evidence','copy-review'):
        a=s.add_parser(name); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
        if name=='copy-review': a.add_argument('localized',type=Path)
    a=s.add_parser('market-research'); a.add_argument('input',type=Path); a.add_argument('output',type=Path); a.add_argument('--xlsx',action='store_true'); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    for name in ('discovery-audit','claim-review'):
        a=s.add_parser(name); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    for name in ('billing-review','billing-simulate','retention-metrics','cancel-review'):
        a=s.add_parser(name); a.add_argument('input',type=Path); a.add_argument('--profile',type=str.upper,choices=tuple(brand.PROFILES),required=True)
    for name in ('contrast','motion','schedule','forecast','guard','frames'):
        a=s.add_parser(name); a.add_argument('input',type=Path)
        if name=='schedule': a.add_argument('--max-parallel',type=int,default=3)
        if name=='guard': a.add_argument('--artifact',choices=('release','debug','aab'),default='release'); a.add_argument('--enterprise',action='store_true'); a.add_argument('--ci',action='store_true')
    for name in ('dashboard','architecture'):
        a=s.add_parser(name); a.add_argument('input',type=Path); a.add_argument('output',type=Path)
    a=s.add_parser('sqlite-plan'); a.add_argument('database',type=Path); a.add_argument('query',type=Path)
    a=s.add_parser('sqlite-schema'); a.add_argument('database',type=Path)
    a=s.add_parser('migration'); a.add_argument('before',type=Path); a.add_argument('after',type=Path)
    a=s.add_parser('trace'); a.add_argument('spec',type=Path); a.add_argument('evidence_root',type=Path)
    a=s.add_parser('evaluate'); a.add_argument('cases',type=Path); a.add_argument('records',type=Path); a.add_argument('evidence_root',type=Path)
    a=s.add_parser('fingerprint'); a.add_argument('root',type=Path); a.add_argument('before'); a.add_argument('after'); a.add_argument('--certificate',required=True); a.add_argument('--toolchain',required=True); a.add_argument('--exclude-doc',action='append',default=[])
    a=s.add_parser('diagnose'); a.add_argument('log',type=Path)
    a=s.add_parser('apk-size'); a.add_argument('apk',type=Path)
    a=s.add_parser('adb-frames'); a.add_argument('serial'); a.add_argument('package'); a.add_argument('--authorized-device',action='store_true')
    a=p.parse_args()
    try:
        c=a.cmd
        if c in color_intelligence.COMMANDS: out=color_intelligence.run(a)
        elif c=='palette': out=design.export(a.seed,a.output)
        elif c=='icon': out=design.icon(a.seed,a.output)
        elif c=='playground': out=design.playground(a.seed,a.output)
        elif c=='design-system': out=brand.export(read_json(a.input),a.output,a.profile)
        elif c=='logo-audit': out=logo_review.audit(a.input,a.profile)
        elif c=='brand-audit': out=brand.audit(read_json(a.approved),read_json(a.observed),a.profile)
        elif c=='extract-design': out=design_extract.export(a.root,a.output,a.profile)
        elif c=='interaction-review': out=interaction.review(read_json(a.input))
        elif c=='diagram': out=diagrams.export(read_json(a.input),a.output,a.format)
        elif c=='asset-batch': out=assets.batch(a.root,read_json(a.input),a.output)
        elif c=='design-preset':
            from engines.common import write_new
            out=design_handoff.preset(a.name,a.brand,a.revision,a.profile); write_new(a.output,json_text(out))
        elif c=='token-hierarchy': out=design_handoff.hierarchy(read_json(a.input),read_json(a.components),a.profile)
        elif c=='prototype': out=design_handoff.prototype(read_json(a.input),a.output,a.profile)
        elif c=='dispatch-plan': out=dispatch.prepare(read_json(a.input),a.profile,a.max_parallel)
        elif c=='dispatch-review': out=dispatch.review(read_json(a.input),read_json(a.results),a.profile,a.max_parallel)
        elif c=='research-route': out=research.route(read_json(a.input),a.profile)
        elif c=='research-evidence': out=research.evidence(read_json(a.input),a.profile)
        elif c=='copy-review': out=copy_review.compare(a.input,a.localized,a.profile)
        elif c=='market-research': out=market_research.export(read_json(a.input),a.output,a.profile,a.xlsx)
        elif c=='discovery-audit': out=discovery.audit(a.input,a.profile)
        elif c=='claim-review': out=discovery.claims(read_json(a.input),a.profile)
        elif c=='billing-review': out=billing.review(read_json(a.input),a.profile)
        elif c=='billing-simulate': out=billing.simulate(read_json(a.input),a.profile)
        elif c=='retention-metrics': out=retention.metrics(read_json(a.input),a.profile)
        elif c=='cancel-review': out=retention.review(read_json(a.input),a.profile)
        elif c=='contrast': out=design.audit_pairs(read_json(a.input))
        elif c=='motion': out=motion.audit(read_json(a.input))
        elif c=='schedule': out=planning.schedule(read_json(a.input),a.max_parallel)
        elif c=='forecast': out=ci_economy.forecast(read_json(a.input))
        elif c=='guard': out=safety.assess(read_json(a.input),ci=a.ci,artifact=a.artifact,enterprise=a.enterprise) # advisory only; flags do not confer authorization
        elif c=='frames': out=measurements.frames(read_json(a.input))
        elif c=='dashboard': out=reporting.dashboard(read_json(a.input),a.output)
        elif c=='architecture': out=reporting.architecture(read_json(a.input),a.output)
        elif c=='sqlite-plan':
            q=read_json(a.query); out=database.plan(a.database,q['sql'],q.get('params',[]))
        elif c=='sqlite-schema': out=database.snapshot(a.database)
        elif c=='migration': out=database.compare(database.snapshot(a.before),database.snapshot(a.after))
        elif c=='trace': out=planning.trace(read_json(a.spec),a.evidence_root)
        elif c=='evaluate': out=evaluation.evaluate(read_json(a.cases),read_json(a.records),a.evidence_root)
        elif c=='fingerprint': out=ci_economy.candidate(a.root,a.before,a.after,a.certificate,a.toolchain,a.exclude_doc)
        elif c=='diagnose':
            require(a.log.is_file() and a.log.stat().st_size<=4*1024*1024,'Bounded log required'); out=diagnostics.classify(a.log.read_text(errors='replace'))
        elif c=='apk-size': out=measurements.apk_sizes(a.apk)
        else:
            require(a.authorized_device,'Device access requires authorization'); out=measurements.sample_frames(a.serial,a.package)
        print(json_text(out),end=''); return int(out.get('status') in ('FAIL','BLOCK','REVIEW','INCOMPLETE'))
    except (ValueError,OSError,KeyError,TypeError,sqlite3.Error,subprocess.SubprocessError,zipfile.BadZipFile,ImportError,OverflowError,AttributeError):
        print('Quality tool blocked: inspect input format, authorization, dependencies and documented limits.',file=sys.stderr); return 2
if __name__=='__main__': raise SystemExit(main())
