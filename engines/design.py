"""Deterministic color tokens, contrast checks, and Android graphic resources."""
import colorsys, html, json, re
from pathlib import Path
from .common import require, write_new, json_text, number

def rgb(value):
    require(isinstance(value,str) and re.fullmatch(r'#[0-9A-Fa-f]{6}',value),'Expected #RRGGBB')
    return tuple(int(value[i:i+2],16) for i in (1,3,5))
def hexcolor(values): return '#'+''.join(f'{round(v):02X}' for v in values)
def luminance(c):
    def linear(v):
        v=v/255
        return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return sum(w*linear(v) for w,v in zip((.2126,.7152,.0722),rgb(c)))
def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b))); return (y+.05)/(x+.05)
def on_color(c): return max(('#000000','#FFFFFF'),key=lambda t:contrast(c,t))
def palette(seed):
    base=rgb(seed); h,l,s=colorsys.rgb_to_hls(*(x/255 for x in base))
    levels={50:.97,100:.93,200:.85,300:.75,400:.63,500:.52,600:.43,700:.34,800:.26,900:.18,950:.11}
    shades={str(k):hexcolor(tuple(v*255 for v in colorsys.hls_to_rgb(h,v,s))) for k,v in levels.items()}
    out={'seed':seed.upper(),'shades':shades,'themes':{}}
    for mode,bg,surface,primary,error,success,warning in [('light','#FFFFFF','#F5F5F5',shades['700'],'#B00020','#176B36','#855200'),('dark','#121212','#202124',shades['300'],'#FFB4AB','#90D5A4','#FFD080')]:
        t={'background':bg,'surface':surface,'primary':primary,'error':error,'success':success,'warning':warning}
        for key in tuple(t): t['on_'+key]=on_color(t[key])
        out['themes'][mode]=t
    out['note']='Contrast-aware seed-derived tokens, not a Material HCT implementation or full accessibility certification.'
    return out

def audit_pairs(pairs):
    require(isinstance(pairs,list) and pairs,'Expected nonempty contrast pair list')
    records=[]
    for p in pairs:
        ratio=contrast(p['foreground'],p['background']); kind=p.get('kind','normal-text')
        require(kind in ('normal-text','large-text','non-text'),'Unknown contrast role')
        threshold=4.5 if kind=='normal-text' else 3.0
        records.append({'name':str(p.get('name','')),'ratio':round(ratio,4),'minimum':threshold,'pass':ratio>=threshold})
    return {'status':'PASS' if all(x['pass'] for x in records) else 'FAIL','pairs':records,'note':'WCAG contrast ratios for opaque colors; does not assess actual rendered size, focus or semantics.'}

def export(seed, destination):
    data=palette(seed); d=Path(destination); d.mkdir()
    write_new(d/'tokens.json',json_text(data))
    for mode,t in data['themes'].items():
        folder=d/'res'/('values' if mode=='light' else 'values-night'); folder.mkdir(parents=True)
        write_new(folder/'design_colors.xml','<resources>\n'+''.join(f'    <color name="design_{k}">{v}</color>\n' for k,v in t.items())+'</resources>\n')
    # Package-neutral Kotlin color definitions, intentionally not a full Compose theme.
    lines=['import androidx.compose.ui.graphics.Color','','object DesignTokens {']
    for mode,t in data['themes'].items():
        lines.append('    object '+mode.title()+' {')
        for k,v in t.items(): lines.append(f'        val {k} = Color(0xFF{v[1:]})')
        lines.append('    }')
    write_new(d/'DesignTokens.kt','\n'.join(lines+['}','']))
    return data

def icon(seed, destination):
    """Create a generic geometric sample mark; actual brand artwork requires product review."""
    from PIL import Image, ImageDraw
    base=rgb(seed); fg=rgb(on_color(seed)); d=Path(destination); d.mkdir()
    # Legacy and store PNGs: same original geometric shape, no text or external artwork.
    for density,size in [('mdpi',48),('hdpi',72),('xhdpi',96),('xxhdpi',144),('xxxhdpi',192),('store',512)]:
        target=d/('store' if density=='store' else 'res/mipmap-'+density); target.mkdir(parents=True)
        img=Image.new('RGB',(size*4,size*4),base); draw=ImageDraw.Draw(img); s=size*4
        draw.polygon([(s*.5,s*.25),(s*.75,s*.5),(s*.5,s*.75),(s*.25,s*.5)],fill=fg)
        img.resize((size,size),Image.Resampling.LANCZOS).save(target/('icon.png' if density=='store' else 'ic_launcher.png'))
    res=d/'res'; drawable=res/'drawable'; drawable.mkdir(); values=res/'values'; values.mkdir()
    write_new(values/'icon_colors.xml',f'<resources><color name="icon_background">{seed}</color></resources>\n')
    for name,color in [('icon_foreground',on_color(seed)),('icon_monochrome','#FFFFFF')]:
        write_new(drawable/(name+'.xml'),f'<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108"><path android:fillColor="{color}" android:pathData="M54,30 L78,54 L54,78 L30,54 Z"/></vector>\n')
    for qualifier in ('mipmap-anydpi-v26','mipmap-anydpi-v33'):
        p=res/qualifier; p.mkdir(); mono='<monochrome android:drawable="@drawable/icon_monochrome"/>' if qualifier.endswith('33') else ''
        write_new(p/'ic_launcher.xml',f'<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><background android:drawable="@color/icon_background"/><foreground android:drawable="@drawable/icon_foreground"/>{mono}</adaptive-icon>\n')
    return {'status':'SAMPLE_GENERATED','note':'Generic geometric mark; replace or approve branding before publication. Store-specific requirements remain separate.'}

def playground(seed, destination):
    p=palette(seed); data=json.dumps(p['themes']); # only validated hex colors and fixed keys
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Design playground</title><style>body{font:16px system-ui;margin:0;padding:24px;background:var(--background);color:var(--on_background)}main{max-width:480px;margin:auto}section{background:var(--surface);color:var(--on_surface);padding:24px;border-radius:20px;margin:16px 0}button,select{font:inherit;padding:12px;border-radius:12px;min-height:48px}button{background:var(--primary);color:var(--on_primary);border:0}button:focus-visible,select:focus-visible{outline:3px solid var(--on_background);outline-offset:3px}#card{transition:transform 180ms ease-out}@media(prefers-reduced-motion:reduce){#card{transition:none}}</style><main><h1>Design playground</h1><label>Theme <select id="theme"><option>light</option><option>dark</option></select></label> <label>State <select id="state"><option>content</option><option>loading</option><option>empty</option><option>error</option></select></label><section id="card"><h2>Example screen</h2><p id="message" aria-live="polite">Content state</p><button id="action">Continue</button></section><p>Conceptual HTML preview only — not a rendered Android screen.</p></main><script>const themes=__DATA__;const theme=document.getElementById('theme'),state=document.getElementById('state'),msg=document.getElementById('message'),action=document.getElementById('action');function update(){for(const [k,v] of Object.entries(themes[theme.value]))document.body.style.setProperty('--'+k,v);msg.textContent=state.value+' state';action.disabled=state.value==='loading';}theme.onchange=state.onchange=update;action.onclick=()=>{state.value='content';update();};update();</script></html>'''
    write_new(destination,page.replace('__DATA__',data))
    return {'status':'PREVIEW_GENERATED','note':'Offline HTML, not Android rendering or a screenshot.'}
