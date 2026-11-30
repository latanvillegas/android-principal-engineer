"""Local escaped reports, never invent missing measurements or execute remote assets."""
import html, re
from .common import require,number,identifier,write_new

def dashboard(data, path):
    require(isinstance(data,dict) and isinstance(data.get('builds'),list) and len(data['builds'])<=1000,'Expected bounded build records')
    rows=[]; minutes=0; known=0; seen=set()
    for b in data['builds']:
        i=identifier(b['id']); require(i not in seen,'Duplicate build ID'); seen.add(i)
        state=b['status']; require(state in ('success','failure','cancelled','pending','reused'),'Invalid build status')
        m=b.get('runner_minutes'); size=b.get('apk_bytes')
        if m is not None: number(m,0,100000); minutes+=m; known+=1
        if size is not None: number(size,0,1e12)
        ev=b.get('evidence_sha256'); require(isinstance(ev,str) and re.fullmatch('[0-9a-f]{64}',ev),'Evidence digest required for each record')
        vals=[i,state,'Unknown' if m is None else str(m),'Unknown' if size is None else str(size),ev]
        rows.append('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in vals)+'</tr>')
    title=html.escape(str(data.get('project','Engineering dashboard'))[:200]); count=len(rows)
    content='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Engineering report</title><style>body{font:16px system-ui;margin:24px;color:#182230;background:#f5f7fa}main{max-width:1000px;margin:auto}table{border-collapse:collapse;width:100%;background:white}th,td{text-align:left;padding:12px;border:1px solid #ccd5df;overflow-wrap:anywhere}input{font:inherit;padding:10px}section{overflow:auto}</style><main><h1>__TITLE__</h1><p>Recorded runner minutes: __MINUTES__ (known for __KNOWN__ of __COUNT__ records). Not billing. Missing values are unknown.</p><label>Filter records <input id="filter" type="search"></label><section><table><thead><tr><th>ID</th><th>Status</th><th>Minutes</th><th>APK bytes</th><th>Evidence digest</th></tr></thead><tbody>__ROWS__</tbody></table></section><p>Recorded evidence is not independently authenticated by this report.</p></main><script>const f=document.getElementById('filter');f.oninput=()=>{for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(f.value.toLowerCase());};</script></html>'''
    # Single replacement pass prevents data from becoming template placeholders.
    values={'TITLE':title,'MINUTES':str(round(minutes,2)) if known else 'Unknown','KNOWN':str(known),'COUNT':str(count),'ROWS':''.join(rows)}
    write_new(path,re.sub(r'__(TITLE|MINUTES|KNOWN|COUNT|ROWS)__',lambda m:values[m[1]],content)); return {'records':count,'known_duration_records':known,'recorded_minutes':minutes if known else None}

def architecture(data,path):
    nodes=data['nodes']; edges=data['edges']; require(isinstance(nodes,list) and isinstance(edges,list) and 0<len(nodes)<=200 and len(edges)<=1000,'Invalid graph')
    ids=set(); lines=['# Architecture diagram','','```mermaid','flowchart TD']
    for n in nodes:
        i=identifier(n['id']); require(i not in ids,'Duplicate node'); ids.add(i)
        label=n['label']; require(isinstance(label,str) and re.fullmatch(r'[A-Za-z0-9 ._:/()&+-]{1,100}',label),'Use plain safe diagram labels')
        lines.append(f'    n_{i.replace("-","_H_")} ["{label}"]')
    require(len({i.replace('-','_H_') for i in ids})==len(ids),'Graph identifier collision')
    for e in edges:
        require(isinstance(e,list) and len(e)==2 and set(e)<=ids,'Invalid edge'); a,b=e
        lines.append(f'    n_{a.replace("-","_H_")} --> n_{b.replace("-","_H_")}')
    write_new(path,'\n'.join(lines+['```',''])); return {'nodes':len(nodes),'edges':len(edges)}
