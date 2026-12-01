"""Explicit visual presets, token references and editable SVG wireframe handoff."""
import html
from pathlib import Path
from .brand import manifest, profile_name, text_field
from .common import require, identifier, write_new, json_text

PRESETS = ('industrial-monochrome',)
# Original candidate, not a copied commercial identity. No external fonts or logos.
def preset(name, brand, revision, profile):
    profile_name(profile)
    require(name in PRESETS,'Unknown optional preset')
    return {'brand':text_field(brand,'brand'),'revision':text_field(revision,'revision',64),
            'seed':'#464646','themes':{
            'light':{'background':'#F5F5F2','surface':'#FFFFFF','primary':'#252525','on_primary':'#FFFFFF'},
            'dark':{'background':'#111111','surface':'#202020','primary':'#EAEAEA','on_primary':'#111111'}},
            'typography_sp':{'title':28,'body':16,'label':14,'caption':12},
            'spacing_dp':{'xs':4,'sm':8,'md':16,'lg':24,'xl':32},
            'shape_dp':{'small':4,'medium':8,'large':16}}


def hierarchy(spec, components, profile):
    profile=profile_name(profile)
    tokens=manifest(spec)
    require(isinstance(components,dict) and len(components)<=100,'Invalid component token map')
    groups=('themes','typography_sp','spacing_dp','shape_dp')
    def lookup(ref):
        require(isinstance(ref,str) and len(ref)<=100,'Invalid token reference')
        parts=ref.split('.')
        require(parts[0] in groups and len(parts)==(3 if parts[0]=='themes' else 2),'Use a semantic token reference')
        value=tokens
        for p in parts:
            require(isinstance(value,dict) and p in value,'Unknown token reference')
            value=value[p]
        require(type(value) in (int,str),'Expected scalar token')
        return value
    resolved={}
    for component, props in components.items():
        identifier(component)
        require(isinstance(props,dict) and 1<=len(props)<=40,'Invalid component properties')
        resolved[component]={}
        for key,ref in props.items():
            identifier(key)
            resolved[component][key]={'reference':ref,'value':lookup(ref)}
    return {'status':'CANDIDATE','profile':profile,'brand':tokens['brand'],'revision':tokens['revision'],
            'primitive':{'seed':tokens['seed']},'semantic':{g:tokens[g] for g in groups},'components':resolved,
            'note':'Declared token hierarchy, not a compiled Compose/XML or Tailwind component library.'}


def prototype(data, destination, profile):
    profile=profile_name(profile)
    require(isinstance(data,dict),'Expected wireframe object')
    title=text_field(data['title'],'title',100)
    width,height=data['width'],data['height']
    require(type(width) is int and type(height) is int and 200<=width<=1600 and 200<=height<=2400,'Invalid canvas dimensions')
    elements=data['elements']
    require(isinstance(elements,list) and 1<=len(elements)<=100,'Invalid element count')
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<title>'+html.escape(title)+'</title>',f'<rect width="{width}" height="{height}" fill="#ffffff"/>']
    ids=set()
    for element in elements:
        i=identifier(element['id']); require(i not in ids,'Duplicate element ID'); ids.add(i)
        kind=element['kind']; require(kind in ('button','field','card','text','navigation'),'Unsupported wireframe primitive')
        x,y,w,h=(element[k] for k in ('x','y','width','height'))
        require(all(type(v) is int for v in (x,y,w,h)) and 0<=x<width and 0<=y<height and w>0 and h>0 and x+w<=width and y+h<=height,'Element outside canvas')
        label=text_field(element['label'],'label',80)
        require(len(label)*8+16<=w and h>=24,'Label may not fit wireframe element')
        fill='#e2e8f0' if kind=='button' else '#f8fafc'
        lines.append(f'<g id="{i}">')
        if kind!='text':
            lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#64748b"/>')
        lines.append(f'<text x="{x+8}" y="{y+18}" font-family="sans-serif" font-size="14" fill="#172033">{html.escape(label)}</text></g>')
    lines.append('</svg>')
    d=Path(destination); require(d.suffix=='.svg','Expected SVG output')
    write_new(d,'\n'.join(lines)+'\n')
    return {'status':'CONCEPT_GENERATED','profile':profile,'elements':len(elements),
            'note':'Editable SVG primitives for design handoff, not native Penpot components, functioning UI, accessibility or runtime evidence.'}
