"""Editable diagram sources from declared graphs; no network or implicit renderer."""
from pathlib import Path
import re
from .common import require, identifier, json_text, write_new

KINDS = ('flowchart','sequence','state','class','er')
FORMATS = ('mermaid','plantuml','excalidraw')
CARDINALITIES = {'one': ('||','||','1'), 'zero-one': ('|o','o|','0..1'),
                 'many': ('}|','|{','1..*'), 'zero-many': ('}o','o{','0..*')}


def validate(data):
    require(isinstance(data,dict), 'Graph object required')
    kind = data.get('kind','flowchart')
    require(kind in KINDS, 'Unsupported diagram kind')
    nodes, edges = data['nodes'], data['edges']
    require(isinstance(nodes,list) and 1 <= len(nodes) <= 80 and isinstance(edges,list) and len(edges) <= 240, 'Graph budget exceeded')
    labels = {}
    for node in nodes:
        key = identifier(node['id'])
        label = node['label']
        require(key not in labels and isinstance(label,str) and re.fullmatch(r'[A-Za-z0-9 ._:/()+-]{1,80}', label), 'Unique node and safe label required')
        labels[key] = label
    connections = []
    for edge in edges:
        require(isinstance(edge,list) and (len(edge)==5 if kind=='er' else len(edge) in (2,3)), 'ER edge requires IDs, label and explicit cardinalities; other edges require IDs and optional label')
        a,b = edge[:2]
        require(a in labels and b in labels, 'Unknown node')
        title = edge[2] if len(edge)>=3 else ''
        require(isinstance(title,str) and re.fullmatch(r'[A-Za-z0-9 ._:/()+-]{0,80}',title), 'Invalid edge label')
        card = edge[3:] if kind=='er' else []
        require(all(x in CARDINALITIES for x in card), 'Invalid cardinality')
        connections.append((a,b,title,card))
    return kind, labels, connections


def sources(data, fmt):
    kind, nodes, edges = validate(data)
    aliases = {key:'N'+str(i) for i,key in enumerate(nodes)}
    require(fmt in FORMATS, 'Unsupported diagram format')
    if fmt == 'mermaid':
        if kind == 'flowchart':
            lines = ['flowchart TD'] + [f'    {aliases[k]}["{v}"]' for k,v in nodes.items()]
            lines += [f'    {aliases[a]} -->'+(f'|{t}|' if t else '')+f' {aliases[b]}' for a,b,t,_ in edges]
        elif kind == 'sequence':
            lines = ['sequenceDiagram'] + [f'    participant {aliases[k]} as {v}' for k,v in nodes.items()]
            lines += [f'    {aliases[a]}->>{aliases[b]}: {t or "message"}' for a,b,t,_ in edges]
        elif kind == 'state':
            lines = ['stateDiagram-v2'] + [f'    state "{v}" as {aliases[k]}' for k,v in nodes.items()]
            lines += [f'    {aliases[a]} --> {aliases[b]}'+(f': {t}' if t else '') for a,b,t,_ in edges]
        elif kind == 'class':
            lines = ['classDiagram'] + [f'    class {aliases[k]}["{v}"]' for k,v in nodes.items()]
            lines += [f'    {aliases[a]} --> {aliases[b]}'+(f' : {t}' if t else '') for a,b,t,_ in edges]
        else:
            lines = ['erDiagram'] + [f'    {aliases[k]}["{v}"]' for k,v in nodes.items()]
            lines += [f'    {aliases[a]} {CARDINALITIES[c[0]][0]}--{CARDINALITIES[c[1]][1]} {aliases[b]} : "{t or "relates"}"' for a,b,t,c in edges]
        return '\n'.join(lines)+'\n'
    if fmt == 'plantuml':
        lines = ['@startuml']
        entity = {'flowchart':'rectangle','sequence':'participant','state':'state','class':'class','er':'entity'}[kind]
        lines += [f'{entity} "{v}" as {aliases[k]}' for k,v in nodes.items()]
        for a,b,t,c in edges:
            line = f'{aliases[a]} "{CARDINALITIES[c[0]][2]}" -- "{CARDINALITIES[c[1]][2]}" {aliases[b]}' if c else f'{aliases[a]} -> {aliases[b]}'
            lines.append(line+(f' : {t}' if t else ''))
        return '\n'.join(lines+['@enduml',''])
    require(kind == 'flowchart', 'Excalidraw export currently supports structural flowcharts')
    elements, positions = [], {}
    def el(id, typ, x,y,w,h, **extra):
        return dict(id=id,type=typ,x=x,y=y,width=w,height=h,angle=0,strokeColor='#1e293b',
                    backgroundColor='transparent',fillStyle='solid',strokeWidth=2,strokeStyle='solid',
                    roughness=0,opacity=100,groupIds=[],frameId=None,index=None,roundness=None,
                    seed=len(elements)+1,version=1,versionNonce=len(elements)+1,isDeleted=False,
                    boundElements=[],updated=1,link=None,locked=False,**extra)
    def label(id,text,x,y):
        return el(id,'text',x,y,max(20,len(text)*9),22,text=text,originalText=text,fontSize=16,
                  fontFamily=1,textAlign='left',verticalAlign='top',containerId=None,lineHeight=1.25,autoResize=True)
    for i,(k,v) in enumerate(nodes.items()):
        x,y=(i%3)*320,(i//3)*180
        positions[k]=(x,y)
        elements.append(el('box'+str(i),'rectangle',x,y,280,80))
        for j in range(0,len(v),30):
            elements.append(label('text'+str(i)+'_'+str(j),v[j:j+30],x+10,y+8+(j//30)*22))
    for i,(a,b,t,_) in enumerate(edges):
        x,y=positions[a]; xx,yy=positions[b]
        require(a!=b, 'Excalidraw self loops require manual layout')
        dx,dy=xx-x,yy-y
        if abs(dx)>=abs(dy):
            x+=280 if dx>0 else 0; y+=40; xx+=0 if dx>0 else 280; yy+=40
        else:
            x+=140; y+=80 if dy>0 else 0; xx+=140; yy+=0 if dy>0 else 80
        dx,dy=xx-x,yy-y
        elements.append(el('arrow'+str(i),'arrow',x,y,abs(dx),abs(dy),points=[[0,0],[dx,dy]],
                           lastCommittedPoint=None,startBinding=None,endBinding=None,startArrowhead=None,endArrowhead='arrow',elbowed=False))
        if t: elements.append(label('edge'+str(i),t,x+dx/2,y+dy/2))
    return json_text({'type':'excalidraw','version':2,'source':'https://excalidraw.com','elements':elements,'appState':{'viewBackgroundColor':'#ffffff'},'files':{}})


def export(data, destination, fmt):
    expected = {'mermaid':'.mmd','plantuml':'.puml','excalidraw':'.excalidraw'}
    require(fmt in expected and Path(destination).suffix==expected[fmt], 'Output extension must match diagram format')
    write_new(destination, sources(data,fmt))
    return {'status':'SOURCE_GENERATED','format':fmt,'note':'Editable source only. Rendering and layout must be verified in the chosen viewer; no renderer or network used.'}
