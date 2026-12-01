"""Scoped keyword datasets with provenance, unknown-aware totals and safe optional exports."""
import csv
import json
import re
from pathlib import Path
from .common import require, number, json_text, write_new
from .brand import profile_name, text_field
from .research import https_url, day

METRIC_KINDS=('measured','provider-estimate','model-estimate')
INTENTS=('informational','navigational','commercial','transactional')
PRIORITIES=('high','medium','low')
PLATFORMS=('web','google-play','other-store','ai-search')

def metric(record, ceiling=1e12, integer=False):
    if record is None:
        return None
    require(isinstance(record,dict) and set(record)=={'value','source','date','kind'},'Metric requires value, source, date and kind')
    value=number(record['value'],0,ceiling)
    require(not integer or type(value) is int,'Count must be integer')
    require(record['kind'] in METRIC_KINDS,'Unknown metric provenance')
    return {'value':value,'source':https_url(record['source']),'date':day(record['date']),'kind':record['kind']}

def optional_text(value, name, limit=500):
    if value is None: return None
    return text_field(value,name,limit)

def dataset(data,profile):
    profile=profile_name(profile)
    require(isinstance(data,dict),'Dataset object required')
    platform=data['platform']; require(platform in PLATFORMS,'Explicit platform required')
    regions=data['regions']
    require(isinstance(regions,list) and 1<=len(regions)<=40 and all(isinstance(x,str) and re.fullmatch(r'[A-Z]{2}|GLOBAL',x) for x in regions),'Use ISO alpha-2 country codes or GLOBAL')
    require(len(set(regions))==len(regions) and ('GLOBAL' not in regions or regions==['GLOBAL']),'GLOBAL cannot be mixed or inferred from countries')
    currency=data.get('currency')
    require(currency is None or isinstance(currency,str) and re.fullmatch(r'[A-Z]{3}',currency),'ISO currency required for CPC or traffic value')
    rows=data['keywords']; require(isinstance(rows,list) and 1<=len(rows)<=10000,'Expected 1-10000 keywords')
    seen=set(); keywords=[]
    for r in rows:
        term=text_field(r['keyword'],'keyword',200)
        require(term.casefold() not in seen,'Duplicate keyword'); seen.add(term.casefold())
        volumes=r['volumes']; require(isinstance(volumes,dict) and set(volumes)==set(regions),'Provide every selected region; use null for unknown')
        intent=r['intent']; require(intent in INTENTS,'Unknown intent')
        priority=r['priority']; require(priority in PRIORITIES,'Unknown priority')
        cpc=metric(r.get('cpc')); require(cpc is None or currency is not None,'CPC needs explicit currency')
        keywords.append({'keyword':term,'cluster':text_field(r['cluster'],'cluster',100),
            'intent':intent,'priority':priority,'volumes':{region:metric(volumes[region],integer=True) for region in regions},
            'difficulty':metric(r.get('difficulty'),100),'cpc':cpc,
            'parent_topic':optional_text(r.get('parent_topic'),'parent topic'),
            'content_type':optional_text(r.get('content_type'),'content type')})
    competitors=[]; domains=set()
    source_comp=data.get('competitors',[])
    require(isinstance(source_comp,list) and len(source_comp)<=500,'Too many competitors')
    for r in source_comp:
        name=text_field(r['name'],'competitor',160)
        require(name.casefold() not in domains,'Duplicate competitor'); domains.add(name.casefold())
        share=metric(r.get('traffic_share_pct'),100)
        value=metric(r.get('traffic_value')); require(value is None or currency is not None,'Traffic value needs currency')
        competitors.append({'name':name,'url':https_url(r['url']),'traffic_share_pct':share,
            'traffic_value':value,'authority_score':metric(r.get('authority_score'),100),
            'observation':optional_text(r.get('observation'),'observation')})
    gaps=[]; source_gaps=data.get('gaps',[])
    require(isinstance(source_gaps,list) and len(source_gaps)<=2000,'Too many gaps')
    for r in source_gaps:
        name=text_field(r['competitor'],'competitor',160)
        require(name.casefold() in domains,'Gap refers to unknown competitor')
        region=r['region']; require(region in regions,'Gap region not selected')
        gaps.append({'competitor':name,'keyword':text_field(r['keyword'],'gap keyword',200),'region':region,
                     'volume':metric(r.get('volume'),integer=True),'action':optional_text(r.get('action'),'action')})
    insights={}
    for key in ('findings','recommendations'):
        items=data.get(key,[]); require(isinstance(items,list) and len(items)<=100,'Invalid insight list')
        insights[key]=[text_field(x,key,1000) for x in items]
    return {'platform':platform,'regions':regions,'currency':currency,'profile':profile,'keywords':keywords,
            'competitors':competitors,'gaps':gaps,**insights}

def summary(data):
    groups={}
    for item in data['keywords']:
        groups.setdefault(item['cluster'],[]).append(item)
    result=[]
    for cluster,items in sorted(groups.items()):
        row={'cluster':cluster,'keyword_count':len(items)}
        for priority in PRIORITIES: row[priority]=sum(i['priority']==priority for i in items)
        for region in data['regions']:
            values=[i['volumes'][region]['value'] for i in items if i['volumes'][region] is not None]
            row[region+'_known_count']=len(values)
            row[region+'_unknown_count']=len(items)-len(values)
            row[region+'_known_sum']=sum(values) if values else None
            row[region+'_complete_total']=sum(values) if len(values)==len(items) else None
        result.append(row)
    return result

def flat_metric(row,key,m):
    for field in ('value','source','date','kind'):
        row[key+'_'+field]=m[field] if m is not None else None

def tables(data):
    keywords=[]; competitors=[]; gaps=[]
    for item in data['keywords']:
        r={k:item[k] for k in ('keyword','cluster','intent','priority','parent_topic','content_type')}
        for region,m in item['volumes'].items(): flat_metric(r,'volume_'+region,m)
        for key in ('difficulty','cpc'): flat_metric(r,key,item[key])
        keywords.append(r)
    for item in data['competitors']:
        r={k:item[k] for k in ('name','url','observation')}
        for key in ('traffic_share_pct','traffic_value','authority_score'): flat_metric(r,key,item[key])
        competitors.append({'section':'competitor',**r})
    for item in data['gaps']:
        r={k:item[k] for k in ('competitor','keyword','region','action')}
        flat_metric(r,'volume',item['volume'])
        gaps.append({'section':'gap',**r})
    extra=[{'section':k,'text':v} for k in ('findings','recommendations') for v in data[k]]
    return [('Clusters',summary(data)),('Keywords',keywords),('Competitors and gaps',competitors+gaps+extra)]

def columns(rows):
    return list(dict.fromkeys(k for r in rows for k in r))

def safe_csv(value):
    if isinstance(value,str) and (value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n'))):
        return "'"+value
    return value

def export(spec,destination,profile,xlsx=False):
    data=dataset(spec,profile); sections=tables(data)
    if xlsx:
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Font, PatternFill
    d=Path(destination); d.mkdir()
    report={'status':'EXPORTED','dataset':data,'clusters':sections[0][1],
            'note':'Declared metrics only; unknown is null/blank, zero is real zero. Known sums are partial when coverage is incomplete, not TAM. Web, store and AI metrics are not interchangeable.'}
    write_new(d/'research.json',json_text(report))
    for name,rows in sections:
        keys=columns(rows) or ['section']
        with (d/(name.lower().replace(' ','-')+'.csv')).open('x',encoding='utf-8',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=keys); writer.writeheader()
            writer.writerows({k:safe_csv(v) for k,v in r.items()} for r in rows)
    if xlsx:
        wb=Workbook(); wb.remove(wb.active)
        for name,rows in sections:
            sheet=wb.create_sheet(name); keys=columns(rows) or ['section']
            sheet.append(keys); sheet.freeze_panes='A2'
            for cell in sheet[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='233B59')
            for row in rows:
                sheet.append([row.get(k) for k in keys])
                for cell in sheet[sheet.max_row]:
                    if isinstance(cell.value,str): cell.data_type='s'
            if rows: sheet.auto_filter.ref=sheet.dimensions
        target=d/'keyword-research.xlsx'
        with target.open('xb') as stream: wb.save(stream)
        check=load_workbook(target,read_only=True,data_only=False)
        try:
            require(check.sheetnames==[n for n,_ in sections],'Workbook validation failed')
            require(not any(c.data_type=='f' for sheet in check for row in sheet.iter_rows() for c in row),'Unexpected formula')
        finally: check.close()
    return {'status':'EXPORTED','profile':data['profile'],'keywords':len(data['keywords']),'regions':data['regions'],'xlsx':xlsx}
