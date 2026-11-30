"""Bounded read-only SQLite schema and query-plan inspection on authorized copies."""
import sqlite3
from pathlib import Path
from contextlib import closing
from .common import require

def connect(path):
    p=Path(path).resolve(); require(p.is_file(),'Database copy required')
    c=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=2)
    c.execute('PRAGMA query_only=ON'); c.execute('PRAGMA trusted_schema=OFF')
    remaining=[2000]
    def progress():
        remaining[0]-=1; return int(remaining[0]<=0)
    c.set_progress_handler(progress,1000)
    return c

def plan(path,query,params):
    require(isinstance(query,str) and len(query)<=20000 and isinstance(params,list),'Invalid query or parameters')
    # No writes, ATTACH, PRAGMA, functions or extensions. Query plans never execute the SELECT.
    require(query.lstrip().upper().startswith(('SELECT ','SELECT\n','WITH ','WITH\n')),'SELECT/CTE required')
    with closing(connect(path)) as c:
        # Deny functions to avoid evaluating arbitrary extensions or side effects.
        allowed={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_RECURSIVE}
        safe_functions={'count','sum','avg','min','max','coalesce','ifnull','lower','upper','length','abs','round','substr','like','glob','nullif','total','trim','date','strftime'}
        def authorize(action,a,b,db,source):
            return sqlite3.SQLITE_OK if action in allowed or (action==sqlite3.SQLITE_FUNCTION and (b or '').lower() in safe_functions) else sqlite3.SQLITE_DENY
        c.set_authorizer(authorize)
        records=c.execute('EXPLAIN QUERY PLAN '+query,params).fetchmany(1001); require(len(records)<=1000,'Plan exceeds limit')
    return {'plan':[{'id':x[0],'parent':x[1],'detail':x[3]} for x in records], 'scan_hints':[x[3] for x in records if 'SCAN ' in x[3]],'note':'Full scans may be appropriate; no index recommendation is automatically applied. Query not executed.'}

def snapshot(path):
    with closing(connect(path)) as c:
        rows=c.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchmany(10001); require(len(rows)<=10000,'Schema exceeds limit')
        version=c.execute('PRAGMA user_version').fetchone()[0]
        integrity=c.execute('PRAGMA quick_check(20)').fetchmany(21)
        fk=c.execute('PRAGMA foreign_key_check').fetchmany(21)
    return {'version':version,'objects':[{'type':r[0],'name':r[1],'table':r[2],'sql':r[3]} for r in rows],'integrity_ok':integrity==[('ok',)],'foreign_key_errors_at_least':len(fk)}

def compare(before,after):
    b={(x['type'],x['name']):x for x in before['objects']}; a={(x['type'],x['name']):x for x in after['objects']}
    removed=sorted(set(b)-set(a)); changed=sorted(k for k in set(b)&set(a) if b[k]!=a[k]); added=sorted(set(a)-set(b))
    flags=[]
    if after['version']<before['version']: flags.append('Version decreased')
    if (removed or changed or added) and after['version']<=before['version']: flags.append('Schema changed without version increase')
    if removed: flags.append('Objects removed; verify explicit migration intent')
    if changed: flags.append('Objects changed; verify data preservation')
    if not after['integrity_ok'] or after['foreign_key_errors_at_least']: flags.append('Integrity or foreign-key issue')
    return {'status':'REVIEW' if flags else 'PASS_SCHEMA_CHECK','removed':removed,'changed':changed,'added':added,'flags':flags,'note':'Schema comparison only; run real Room migrations and verify row-level data on authorized release fixtures in CI.'}
