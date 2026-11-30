#!/usr/bin/env python3
"""Read-only Android source inventory and audit record validation; never executes target code."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

UNITS = ('manifest-ipc', 'webview-links', 'storage-privacy', 'network-auth', 'native', 'dependencies', 'ci-release', 'application-logic')
EXCLUDED = {'.git', '.gradle', '.idea', 'build', 'node_modules', '__pycache__', '.venv'}
MAX_FILE = 16 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
MAX_FILES = 20000
AGENT = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}\Z')
HEX = re.compile(r'[0-9a-f]{64}\Z')


def categories(path):
    p = PurePosixPath(path); n = p.name.lower(); s = path.lower(); out = set()
    if n == 'androidmanifest.xml' or n.endswith(('.aidl', '.kt', '.java')): out.add('manifest-ipc')
    if n.endswith(('.kt','.java','.xml','.html','.js','.ts','.dart')): out.update(('webview-links','storage-privacy','network-auth','application-logic'))
    if n.endswith(('.so','.c','.cpp','.h','.hpp','.rs')) or n in ('cmakelists.txt','android.mk','application.mk'): out.add('native')
    if 'gradle' in n or n in ('pom.xml','package.json','pubspec.yaml','cargo.toml','libs.versions.toml','package-lock.json','pubspec.lock','cargo.lock'): out.add('dependencies')
    if s.startswith('.github/') or 'gradle' in n or n.endswith(('.sh','.ps1','.bat')): out.add('ci-release')
    return out or {'application-logic'}


def read_regular(path):
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
    # Operate on a quiescent checkout; this is not an OS sandbox for hostile concurrent writers.
    if path.is_symlink(): raise ValueError('Symbolic link')
    with os.fdopen(os.open(path, flags), 'rb') as f:
        a = os.fstat(f.fileno())
        if not stat.S_ISREG(a.st_mode) or a.st_size > MAX_FILE or a.st_nlink != 1: raise ValueError('Unsupported file or size')
        data = f.read(MAX_FILE + 1); b = os.fstat(f.fileno())
        if len(data) != a.st_size or len(data) > MAX_FILE or (a.st_size,a.st_mtime_ns,a.st_ino)!=(b.st_size,b.st_mtime_ns,b.st_ino): raise ValueError('File changed during inventory')
        return data


def inventory(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir(): raise ValueError('Source must be a directory')
    files = {}; skipped = {}; total = 0; seen = 0
    units = {u: {'paths': [], 'status':'planned', 'rationale':''} for u in UNITS}
    def onerror(e): raise e
    for base, dirs, names in os.walk(root, followlinks=False, onerror=onerror):
        base = Path(base)
        for d in sorted(dirs):
            p=base/d
            if p.is_symlink(): skipped[p.relative_to(root).as_posix()]='symlink'; dirs.remove(d)
            elif d in EXCLUDED: dirs.remove(d)
        dirs.sort()
        for name in sorted(names):
            seen += 1
            if seen > MAX_FILES: raise ValueError('Inventory file limit exceeded; narrow scope')
            p=base/name; rel=p.relative_to(root).as_posix()
            if p.is_symlink(): skipped[rel]='symlink'; continue
            # Never open credential stores or typical secret files.
            if name.lower().endswith(('.jks','.keystore','.p12','.pfx','.pem','.key')) or name.startswith('.env') or name in ('local.properties','keystore.properties'):
                skipped[rel]='sensitive file excluded'; continue
            try: data=read_regular(p)
            except (ValueError,OSError) as e: skipped[rel]=type(e).__name__; continue
            total += len(data)
            if total > MAX_TOTAL: raise ValueError('Inventory byte limit exceeded; narrow scope')
            try: lines=len(data.decode('utf-8').splitlines()) if b'\x00' not in data else None
            except UnicodeDecodeError: lines=None
            files[rel]={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'lines':lines}
            for u in categories(rel): units[u]['paths'].append(rel)
    for u in units.values(): u['paths'].sort()
    return {'schema_version':1,'files':files,'units':units,'skipped':skipped,'excluded_directories':sorted(EXCLUDED)}


def compare(old,new):
    a,b=old['files'],new['files']; x,y=set(a),set(b)
    return {'added':sorted(y-x),'removed':sorted(x-y),'changed':sorted(p for p in x&y if a[p]!=b[p]),'skipped_changed':old['skipped']!=new['skipped']}


def nonblank(v): return isinstance(v,str) and bool(v.strip())

def check_ledger(ledger):
    if ledger.get('schema_version')!=1 or set(ledger['units'])!=set(UNITS): raise ValueError('Unknown ledger format')
    for p,m in ledger['files'].items():
        pos=PurePosixPath(p)
        if not p or pos.is_absolute() or '..' in pos.parts or '\\' in p or ':' in p or pos.as_posix()!=p or p=='.': raise ValueError('Unsafe source path')
        if not HEX.fullmatch(m['sha256']) or type(m['bytes']) is not int or m['bytes']<0 or (m['lines'] is not None and (type(m['lines']) is not int or m['lines']<0)): raise ValueError('Invalid source metadata')
    for u,m in ledger['units'].items():
        expected=sorted(p for p in ledger['files'] if u in categories(p))
        if m['paths']!=expected: raise ValueError('Coverage paths do not match inventory')
        if m['status'] not in ('planned','reviewed','blocked','not_applicable'): raise ValueError('Invalid coverage status')
        if m['status']!='planned' and not nonblank(m['rationale']): raise ValueError('Coverage decision requires rationale')
    if not isinstance(ledger['skipped'],dict): raise ValueError('Invalid skipped records')


def coverage(ledger):
    check_ledger(ledger)
    statuses=[m['status'] for m in ledger['units'].values()]
    done=sum(s in ('reviewed','not_applicable') for s in statuses)
    return {'units':len(statuses),'reviewed':statuses.count('reviewed'),'not_applicable':statuses.count('not_applicable'),'blocked':statuses.count('blocked'),'skipped_paths':len(ledger['skipped']),'complete':done==len(statuses) and not ledger['skipped'], 'meaning':'Declared coverage, not proof of security'}


def validate(ledger,findings,current=None):
    check_ledger(ledger)
    if current is not None:
        check_ledger(current)
        if ledger['files']!=current['files'] or ledger['skipped']!=current['skipped']: raise ValueError('Stale inventory; revalidate affected findings')
    if not isinstance(findings,list): raise ValueError('Findings must be an array')
    ids=set()
    for r in findings:
        if not isinstance(r,dict) or not all(k in r for k in ('id','unit','verdict','finder','verifier','severity','impact','boundary','evidence','observed','unresolved','rationale')): raise ValueError('Missing finding fields')
        if not nonblank(r['id']) or r['id'] in ids: raise ValueError('Missing or duplicate finding ID')
        ids.add(r['id']); u=r['unit']; verdict=r['verdict']
        if u not in UNITS or verdict not in ('confirmed','needs_validation','rejected') or not nonblank(r['boundary']) or not nonblank(r['rationale']): raise ValueError('Invalid finding scope or verdict')
        if not isinstance(r['finder'],str) or not AGENT.fullmatch(r['finder']): raise ValueError('Invalid finder')
        v=r['verifier']
        if v is not None and (not isinstance(v,str) or not AGENT.fullmatch(v) or v==r['finder']): raise ValueError('Verifier must have a different valid ID')
        if not isinstance(r['evidence'],list) or not r['evidence']: raise ValueError('Source evidence required')
        for e in r['evidence']:
            p=e['path']; start=e['start']; end=e['end']
            if p not in ledger['units'][u]['paths'] or type(start) is not int or type(end) is not int or ledger['files'][p]['lines'] is None or not 1<=start<=end<=ledger['files'][p]['lines']: raise ValueError('Evidence outside source or coverage unit')
        if verdict=='confirmed':
            if not v or r['severity'] not in ('critical','high','medium','low') or not nonblank(r['impact']) or not nonblank(r['observed']) or r['unresolved']!='': raise ValueError('Confirmed record requires independent verification, observed impact and no blockers')
        elif verdict=='needs_validation':
            if r['severity'] is not None or not nonblank(r['unresolved']): raise ValueError('Pending record needs an exact blocker and no severity')
        else:
            if r['severity'] is not None or not v or not nonblank(r['observed']) or r['unresolved']!='': raise ValueError('Rejected record needs independent disproof and no severity')
    return {'confirmed':sum(r['verdict']=='confirmed' for r in findings),'needs_validation':sum(r['verdict']=='needs_validation' for r in findings),'rejected':sum(r['verdict']=='rejected' for r in findings),'coverage':coverage(ledger),'meaning':'Record consistency only; agent identities and claims are not authenticated'}


def inspect_apk(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>1024**3: raise ValueError('Unsupported APK file')
    with zipfile.ZipFile(path) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if len(names)>100000 or len(set(names))!=len(names) or any(n.startswith('/') or '\\' in n or ':' in n or '..' in n.split('/') for n in names): raise ValueError('Unsafe APK directory')
        if 'AndroidManifest.xml' not in names or 'classes.dex' not in names: raise ValueError('Missing Android package entries')
        if any(stat.S_ISLNK(i.external_attr>>16) for i in infos): raise ValueError('Symbolic link entry')
        abis=sorted({n.split('/')[1] for n in names if n.startswith('lib/') and n.endswith('.so') and len(n.split('/'))==3})
        dex=sorted(n for n in names if re.fullmatch(r'classes\d*\.dex',n))
        size=sum(i.file_size for i in infos)
    with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    return {'sha256':digest,'entries':len(names),'uncompressed_bytes':size,'dex':dex,'native_abis':abis,'signature':'not_verified','manifest':'not_decoded','integrity':'central_directory_only','compilation':'not_performed'}


def write_new(path,data,root):
    path=Path(path); parent=path.parent.resolve(strict=True); root=Path(root).resolve(strict=True)
    if parent==root or root in parent.parents: raise ValueError('Write reports outside the source tree')
    with (parent/path.name).open('x',encoding='utf-8') as f: json.dump(data,f,indent=2,sort_keys=True); f.write('\n')


def load(path):
    with Path(path).open(encoding='utf-8') as f: return json.load(f)


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('inventory'); a.add_argument('root'); a.add_argument('--output',required=True)
    a=sub.add_parser('compare'); a.add_argument('before'); a.add_argument('after')
    a=sub.add_parser('validate'); a.add_argument('ledger'); a.add_argument('findings'); a.add_argument('--root',required=True)
    a=sub.add_parser('inspect-apk'); a.add_argument('apk')
    args=p.parse_args()
    try:
        if args.cmd=='inventory': write_new(args.output,inventory(args.root),args.root); print('Inventory saved')
        elif args.cmd=='compare': print(json.dumps(compare(load(args.before),load(args.after)),indent=2))
        elif args.cmd=='validate': print(json.dumps(validate(load(args.ledger),load(args.findings),inventory(args.root)),indent=2))
        else: print(json.dumps(inspect_apk(args.apk),indent=2))
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile) as e: p.exit(1,f'Validation failed: {e}\n')

if __name__=='__main__': main()
