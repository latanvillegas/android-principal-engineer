"""Parse Android frame summaries and inspect APK ZIP sizes without extraction."""
import re, subprocess, zipfile, collections
from pathlib import Path, PurePosixPath
from .common import require,number

def frames(text):
    def one(pattern):
        m=re.findall(pattern,text,re.M); require(len(m)==1,'Missing or ambiguous gfxinfo summary'); return m[0]
    total=int(one(r'^\s*Total frames rendered:\s*(\d+)\s*$')); jank=int(one(r'^\s*Janky frames:\s*(\d+)\s*\([^\n]*\)\s*$'))
    require(total>0 and 0<=jank<=total,'Invalid frame counts')
    out={'frames':total,'janky_frames':jank,'jank_percent':100*jank/total}
    for p in (50,90,95,99): out[f'p{p}_ms']=int(one(r'^\s*'+str(p)+r'th percentile:\s*(\d+)ms\s*$'))
    require(list(out[k] for k in ('p50_ms','p90_ms','p95_ms','p99_ms'))==sorted(out[k] for k in ('p50_ms','p90_ms','p95_ms','p99_ms')),'Invalid percentile order')
    return out

def sample_frames(serial,package):
    require(re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}',serial) and not serial.startswith('-') and re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+',package),'Invalid serial or package')
    p=subprocess.run(['adb','-s',serial,'shell','dumpsys','gfxinfo',package],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
    return {'package':package,'metrics':frames(p.stdout),'note':'Cumulative gfxinfo snapshot; no reset, no launch, no proof of release identity. Use an authorized comparable workload.'}

def apk_sizes(path):
    path=Path(path); require(path.is_file(),'APK required'); counts=collections.defaultdict(lambda:[0,0,0]); seen=set()
    with zipfile.ZipFile(path) as z:
        require(len(z.infolist())<=100000,'Too many ZIP entries')
        for i in z.infolist():
            p=PurePosixPath(i.filename); require(i.filename not in seen and not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename,'Invalid or duplicate ZIP path'); seen.add(i.filename)
            if i.is_dir(): continue
            cat='dex' if re.fullmatch(r'classes\d*\.dex',i.filename) else p.parts[0] if len(p.parts)>1 and p.parts[0] in ('lib','res','assets','META-INF') else 'other'
            counts[cat][0]+=i.file_size; counts[cat][1]+=i.compress_size; counts[cat][2]+=1
    require('AndroidManifest.xml' in seen,'APK manifest missing')
    return {'apk_bytes':path.stat().st_size,'categories':{k:{'uncompressed_bytes':v[0],'compressed_entry_bytes':v[1],'entries':v[2]} for k,v in sorted(counts.items())},'note':'Central directory size inventory only; not signature, integrity, or runtime verification. ZIP overhead excluded from categories.'}
