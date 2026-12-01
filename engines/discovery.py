"""Offline public-content readiness and declared answer/claim audit; not a ranking engine."""
from html.parser import HTMLParser
from pathlib import Path
from .common import require
from .brand import profile_name
from .research import https_url, day

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags=[]; self.meta={}; self.links={}; self.title=[]; self.in_title=False
        self.lang=None; self.hidden_depth=0; self.text=[]; self.jsonld=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        self.tags.append(tag)
        if tag=='html': self.lang=a.get('lang')
        if tag=='title': self.in_title=True
        if tag in ('script','style','template'): self.hidden_depth+=1
        if tag=='script' and a.get('type')=='application/ld+json': self.jsonld+=1
        if tag=='meta' and a.get('name'): self.meta[a['name'].lower()]=a.get('content','')
        if tag=='link' and a.get('rel'): self.links[a['rel'].lower()]=a.get('href','')
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
        if tag in ('script','style','template') and self.hidden_depth: self.hidden_depth-=1
    def handle_data(self,data):
        if self.in_title: self.title.append(data)
        elif not self.hidden_depth and data.strip(): self.text.append(data.strip())

def audit(path,profile):
    profile=profile_name(profile); path=Path(path)
    require(path.is_file() and path.stat().st_size<=2*1024*1024,'Bounded HTML snapshot required')
    p=Page(); p.feed(path.read_text(encoding='utf-8')); p.close()
    issues=[]
    for ok,name in [(bool(''.join(p.title).strip()),'Missing title'),(bool(p.meta.get('description')),'Missing description'),
                    (bool(p.lang),'Missing language declaration'),(p.tags.count('h1')>=1,'No H1 in static HTML'),
                    (bool(p.links.get('canonical')),'No declared canonical URL'),(bool(p.text),'No readable static text')]:
        if not ok: issues.append(name)
    if 'noindex' in p.meta.get('robots','').lower(): issues.append('Declared noindex; confirm intentional policy')
    return {'status':'REVIEW' if issues else 'PASS_DECLARED_CONFIG','profile':profile,'issues':issues,
            'observations':{'h1_count':p.tags.count('h1'),'jsonld_blocks':p.jsonld,'robots':p.meta.get('robots'),
                            'canonical':p.links.get('canonical'),'static_text_chars':sum(len(x) for x in p.text)},
            'note':'Static HTML only; no crawl, indexing, JSON-LD validation, robots.txt/HTTP policy, rendered accessibility, ranking or AI citation guarantee.'}

def claims(records,profile):
    profile=profile_name(profile)
    require(isinstance(records,list) and 1<=len(records)<=500,'Expected claim records')
    issues=[]; rows=[]
    for i,item in enumerate(records):
        claim=item['claim']; require(isinstance(claim,str) and 0<len(claim.strip())<=1000,'Invalid claim')
        source=item.get('source'); status=item['status']
        require(status in ('supported','contradicted','unknown'),'Unknown claim status')
        if source is not None: https_url(source); day(item['date'])
        if status!='supported' or source is None: issues.append({'index':i,'issue':'Needs independent evidence or correction'})
        rows.append({'index':i,'claim':claim,'status':status,'source':source,'date':item.get('date')})
    return {'status':'REVIEW' if issues else 'PASS_DECLARED_CONFIG','profile':profile,'issues':issues,'records':rows,
            'note':'Evidence ledger, not automated truth verification or AI-answer sampling.'}
