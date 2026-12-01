"""Static Android resource checks; never rewrite or translate automatically."""
import re
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
from .brand import profile_name
from .common import require

# Java/Android Formatter common subset; preserve positional index, type, and multiplicity.
FORMAT=re.compile(r'%(?:(\d+)\$)?([-#+ 0,(<]*)(\d+)?(?:\.(\d+))?([tT][a-zA-Z]|[bBhHsScCdoxXeEfgGaA%n])')

def signature(text):
    result=Counter(); implicit=0; previous=None; pos=0
    while True:
        i=text.find('%',pos)
        if i<0: break
        m=FORMAT.match(text,i)
        if not m:
            # Literal percent (e.g. 20%) may be valid in nonformatted strings.
            pos=i+1; continue
        explicit,flags,_,_,kind=m.groups(); pos=m.end()
        if kind in ('%','n'):
            result[('literal',kind)]+=1
            continue
        if '<' in flags:
            require(previous is not None and explicit is None,'Invalid relative format index')
            index=previous
        elif explicit:
            index=int(explicit); require(index>0,'Invalid format index')
        else:
            implicit+=1; index=implicit
        previous=index
        result[(index,kind)]+=1
    return result

def resources(path):
    path=Path(path); require(path.is_file() and path.stat().st_size<=1024*1024,'Bounded resource file required')
    raw=path.read_bytes(); require(not re.search(br'<!\s*(DOCTYPE|ENTITY)',raw,re.I),'DTD/entity prohibited')
    try: root=ET.fromstring(raw)
    except ET.ParseError as exc: raise ValueError('Invalid resource XML') from exc
    require(root.tag=='resources','Expected Android resources')
    data={}
    for child in root:
        if child.tag not in ('string','plurals','string-array'): continue
        name=child.get('name',''); require(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.]*',name),'Invalid resource name')
        key=(child.tag,name); require(key not in data,'Duplicate resource')
        def value(el):
            text=''.join(el.itertext())
            sig=signature(text) if child.get('formatted')!='false' else Counter()
            return {'signature':sig,'empty':not text.strip()}
        if child.tag=='string':
            data[key]={'values':{'string':value(child)},'translatable':child.get('translatable')!='false'}
        else:
            values={}
            for n,item in enumerate(child.findall('item')):
                q=item.get('quantity','') if child.tag=='plurals' else str(n)
                require(q not in values and (child.tag!='plurals' or q in ('zero','one','two','few','many','other')),'Invalid or duplicate resource item')
                values[q]=value(item)
            require(values and (child.tag!='plurals' or 'other' in values),'Missing required resource items')
            data[key]={'values':values,'translatable':child.get('translatable')!='false'}
    return data

def compare(base,localized,profile):
    profile=profile_name(profile); a,b=resources(base),resources(localized); issues=[]
    for key,src in a.items():
        if not src['translatable']: continue
        label='/'.join(key)
        if key not in b:
            issues.append({'resource':label,'issue':'Missing localized resource; review intended fallback'}); continue
        old,new=src['values'],b[key]['values']
        if key[0]=='string-array' and set(old)!=set(new):
            issues.append({'resource':label,'issue':'Array length mismatch'})
        for q,v in new.items():
            expected=old.get(q,old.get('other') if key[0]=='plurals' else None)
            if expected is None: continue
            if v['signature']!=expected['signature']:
                issues.append({'resource':label,'item':q,'issue':'Formatter argument mismatch'})
            if v['empty'] and not expected['empty']:
                issues.append({'resource':label,'item':q,'issue':'Empty translation'})
    for key in b.keys()-a.keys():
        issues.append({'resource':'/'.join(key),'issue':'Localized-only resource; review'})
    return {'status':'REVIEW' if issues else 'PASS_DECLARED_CONFIG','profile':profile,'issues':issues,
            'editorial_checklist':['clarity','consistent voice','user relevance','evidence','specificity','appropriate tone','transparent consequences'],
            'note':'Static subset of resource and Formatter checks; review CLDR plural rules, xliff markup, escaping, UI truncation, accessibility and meaning manually. No edit applied.'}
