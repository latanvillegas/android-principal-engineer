"""Bounded, offline Android color and logo evidence. Never executes APK/source code."""
import colorsys
import hashlib
import io
import math
import os
import re
import stat
import struct
import warnings
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath

from .common import require, digest, number
from .safe_xml import parse_xml
from . import color_binary, color_spaces, color_registry, creative_palette
from .common import read_json

ANDROID = '{http://schemas.android.com/apk/res/android}'
MAX_TEXT = 512 * 1024
MAX_IMAGE = 16 * 1024 * 1024
MAX_PIXELS = 4_194_304
MAX_TOTAL = 96 * 1024 * 1024
MAX_FILES = 3000
MAX_RECORDS = 20000
RASTER = {'.png', '.webp', '.jpg', '.jpeg'}
SKIP = {'.git', '.gradle', '.idea', 'build', 'node_modules', 'vendor', '__pycache__', '.venv'}
HEX = re.compile(r'#[0-9a-fA-F]{3,8}')
REF = re.compile(r'@(?:(?P<pkg>[\w.]+):)?(?P<type>color|drawable|mipmap|style)/(?P<name>[\w.]+)')
ATTR = re.compile(r'\?(?:(?P<pkg>[\w.]+):)?(?:attr/)?(?P<name>[\w.]+)')
SMALI = re.compile(r'^\s*(const(?:/4|/16|/high16|-wide(?:/16|/32|/high16)?)?)\s+[vp]\d+\s*,\s*(-?0x[\da-fA-F]+|-?\d+)[lL]?\s*(?:#.*)?$')
COMPOSE = re.compile(r'\bColor\s*\(\s*(0x[0-9a-fA-F]{8})(?:[uU][lL]?|[lL])?\s*\)')
DYNAMIC = re.compile(r'\b(dynamicLightColorScheme|dynamicDarkColorScheme|WallpaperColors|Palette\.from|Hct\.from|ColorScheme\.fromSeed)\b')
COLOR_ATTRIBUTES = {'color', 'fillColor', 'strokeColor', 'tint', 'textColor', 'textColorHint', 'background', 'backgroundTint', 'foregroundTint', 'startColor', 'centerColor', 'endColor', 'shadowColor', 'drawableTint', 'iconTint', 'rippleColor'}


def normalize(value):
    """Android XML, not CSS: alpha precedes RGB."""
    require(isinstance(value, str) and HEX.fullmatch(value) and len(value) in (4, 5, 7, 9), 'Invalid Android color')
    h = value[1:].upper()
    if len(h) in (3, 4):
        h = ''.join(c * 2 for c in h)
    if len(h) == 6:
        h = 'FF' + h
    return '#' + h


def classify(value):
    if not isinstance(value, str):
        return None
    value = value.strip()
    if HEX.fullmatch(value) and len(value) in (4, 5, 7, 9):
        return {'kind': 'literal', 'value': value, 'argb': normalize(value)}
    m = REF.fullmatch(value)
    if m:
        return {'kind': 'system-resource' if m['pkg'] == 'android' else 'resource-reference', 'value': value}
    m = ATTR.fullmatch(value)
    if m:
        return {'kind': 'system-attribute' if m['pkg'] == 'android' else 'theme-attribute', 'value': value}
    if value in ('@null', '@empty'):
        return {'kind': 'null-reference', 'value': value}
    return None


def smali_candidate(op, value):
    wide = op.startswith('const-wide')
    bits = 64 if wide else 32
    n = int(value, 16 if value.lstrip('-').lower().startswith('0x') else 10)
    if not -(1 << (bits - 1)) <= n < (1 << bits):
        return None
    n &= (1 << bits) - 1
    result = {'kind': 'untyped-smali-constant', 'value': value, 'opcode': op, 'bits': bits, 'hex': f'0x{n:0{bits // 4}X}'}
    # Not every integer is a color; 64-bit packing is not ARGB32.
    if not wide:
        result['candidate_argb'] = f'#{n:08X}'
    return result


def typed_color(value, representation, api=None, channel=None, *, registry=None):
    """Decode only explicitly typed Android ColorInt/ColorLong, not arbitrary Smali."""
    if representation=='xml':
        return {'representation':representation,**color_metrics(value)}
    require(representation in ('argb32','colorlong') and isinstance(value,str)
            and re.fullmatch(r'-?(?:0[xX][0-9a-fA-F]{1,16}|[0-9]{1,20})',value), 'Invalid typed color')
    bits=32 if representation=='argb32' else 64
    n=int(value,16 if value.lstrip('-').lower().startswith('0x') else 10)
    require(-(1<<(bits-1))<=n<(1<<bits),'Typed color out of range')
    n &= (1<<bits)-1
    if bits==32:
        return {'representation':representation,**color_metrics(f'#{n:08X}')}
    space=n&63
    if space==0:
        require(n&0xffffffff==0,'Invalid packed sRGB color long')
        return {'representation':representation,'color_space_id':0,'color_space':color_spaces.describe(0,api,channel,registry=registry),**color_metrics(f'#{n>>32:08X}')}
    components=[struct.unpack('>e',((n>>shift)&0xffff).to_bytes(2,'big'))[0] for shift in (48,32,16)]
    require(all(math.isfinite(c) for c in components),'Nonfinite packed color components')
    return {'representation':representation,'color_space_id':space,'color_space':color_spaces.describe(space,api,channel,registry=registry),'components':components,
            'alpha':round(((n>>6)&1023)/1023,6),
            'note':'Packed component evidence only; color-space ID and component ranges require Android ColorSpace validation. Not converted to sRGB.'}


def _read(path, limit):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit, 'Invalid or oversized input')
    with path.open('rb') as f:
        raw = f.read(limit + 1)
    require(0 < len(raw) <= limit, 'Input byte budget exceeded')
    return raw


def _sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _local(tag):
    return tag.rsplit('}', 1)[-1]


def _linear(x):
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4


def _chroma(rgb):
    r, g, b = (_linear(x / 255) for x in rgb)
    l = math.cbrt(.4122214708*r + .5363325363*g + .0514459929*b)
    m = math.cbrt(.2119034982*r + .6806995451*g + .1073969566*b)
    s = math.cbrt(.0883024619*r + .2817188376*g + .6299787005*b)
    a = 1.9779984951*l - 2.4285922050*m + .4505937099*s
    b = .0259040371*l + .7827717662*m - .8086757660*s
    return math.hypot(a, b)


def color_metrics(argb):
    h = normalize(argb)
    a, r, g, b = (int(h[i:i+2], 16) for i in (1, 3, 5, 7))
    hue, light, sat = colorsys.rgb_to_hls(r/255, g/255, b/255)
    _, hsv, v = colorsys.rgb_to_hsv(r/255, g/255, b/255)
    return {'argb': h, 'alpha': round(a/255, 6), 'hue_degrees': round(hue*360, 4) if sat else None,
            'hsl_saturation': round(sat, 6), 'hsl_lightness': round(light, 6),
            'hsv_saturation': round(hsv, 6), 'hsv_value': round(v, 6), 'oklch_chroma': round(_chroma((r,g,b)), 6)}


def _raster(raw):
    from PIL import Image, ImageCms, ImageOps
    require(0 < len(raw) <= MAX_IMAGE, 'Image byte budget exceeded')
    with warnings.catch_warnings():
        warnings.simplefilter('error', Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw)) as img:
            require(img.format in ('PNG', 'WEBP', 'JPEG') and img.width*img.height <= MAX_PIXELS and getattr(img, 'n_frames', 1) == 1, 'Unsupported image format, dimensions or frames')
            # Refuse precision-losing conversion of non-8-bit input. PNG IHDR bit depth is byte 24.
            require(img.mode not in ('I', 'I;16', 'I;16B', 'I;16L', 'F') and not (img.format == 'PNG' and raw[24] > 8), 'High bit depth requires separate color-managed review')
            info = img.info.copy()
            require(not any(k.lower() in ('cicp', 'hdr', 'gainmap') for k in info), 'HDR/cICP requires separate review')
            oriented = ImageOps.exif_transpose(img)
            rgba = oriented.convert('RGBA')
            profile = info.get('icc_profile')
            space = 'assumed-srgb'
            if profile:
                require(len(profile) <= 1024*1024, 'ICC profile budget exceeded')
                try:
                    source = ImageCms.getOpenProfile(io.BytesIO(profile))
                    base = oriented if oriented.mode in ('RGB', 'CMYK', 'L') else rgba.convert('RGB')
                    rgb = ImageCms.profileToProfile(base, source, ImageCms.createProfile('sRGB'), outputMode='RGB')
                    rgb.putalpha(rgba.getchannel('A'))
                    rgba = rgb
                except (ImageCms.PyCMSError, OSError, ValueError) as exc:
                    raise ValueError('Invalid or unsupported ICC profile') from exc
                space = 'icc-converted-to-srgb'
            elif img.mode == 'CMYK':
                raise ValueError('Unprofiled CMYK cannot be treated as sRGB')
            elif 'srgb' in info:
                space = 'declared-srgb'
            elif 'gamma' in info or 'chromaticity' in info:
                raise ValueError('Unresolved PNG gamma/chromaticity; explicit ICC or sRGB required')
            return rgba, {'format': img.format, 'color_management': space, 'icc_sha256': digest(profile) if profile else None}


def _image_metrics(img, threshold):
    # Uniform bounded grid sampling; alpha weights prevent invisible RGB pollution.
    stride = max(1, math.ceil(math.sqrt(img.width*img.height/65536)))
    pixels = img.load()
    bins = defaultdict(lambda: [0, 0, 0, 0])
    weight = hsl = hsv = chroma = high = 0.0
    sampled = visible = 0
    for y in range(0, img.height, stride):
        for x in range(0, img.width, stride):
            r,g,b,a = pixels[x,y]
            sampled += 1
            if not a:
                continue
            visible += 1
            w = a/255
            _, _, s = colorsys.rgb_to_hls(r/255,g/255,b/255)
            _, v, _ = colorsys.rgb_to_hsv(r/255,g/255,b/255)
            weight += w; hsl += s*w; hsv += v*w; chroma += _chroma((r,g,b))*w
            high += w if s >= threshold else 0
            cell = bins[(r>>3,g>>3,b>>3)]
            cell[0] += w; cell[1] += r*w; cell[2] += g*w; cell[3] += b*w
    dominant = []
    for cell in sorted(bins.values(), key=lambda c: (-c[0], c[1], c[2], c[3]))[:8]:
        color = '#FF' + ''.join(f'{round(x/cell[0]):02X}' for x in cell[1:])
        dominant.append({'argb': color, 'alpha_weight_fraction': round(cell[0]/weight,6)})
    return {'width': img.width, 'height': img.height, 'sampled_pixels': sampled, 'visible_samples': visible,
            'sample_stride': stride, 'alpha_coverage': round(weight/sampled,6),
            'mean_hsl_saturation': round(hsl/weight,6) if weight else None,
            'mean_hsv_saturation': round(hsv/weight,6) if weight else None,
            'mean_oklch_chroma': round(chroma/weight,6) if weight else None,
            'high_saturation_threshold': threshold, 'high_saturation_fraction': round(high/weight,6) if weight else None,
            'dominant_colors': dominant}


def _safe_raster(raw):
    from PIL import Image
    try:
        return _raster(raw)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, SyntaxError, IndexError) as exc:
        raise ValueError('Invalid or excessive image data') from exc


def raster_report(raw, threshold=.75):
    threshold = number(threshold,0,1)
    img, meta = _safe_raster(raw)
    return {'sha256': digest(raw), **meta, **_image_metrics(img, threshold)}


def logo(path, threshold=.75):
    threshold = number(threshold,0,1)
    path = Path(path)
    raw = _read(path, MAX_IMAGE)
    if path.suffix.lower() == '.svg':
        root = parse_xml(raw, max_bytes=MAX_TEXT)
        require(root.tag == '{http://www.w3.org/2000/svg}svg', 'Expected SVG root')
        paints = []
        for el in root.iter():
            for key in ('fill','stroke','stop-color','flood-color'):
                v = el.get(key,'')
                # CSS/SVG eight-digit hex is RRGGBBAA, unlike Android XML.
                if HEX.fullmatch(v) and len(v) in (4,5,7,9):
                    if len(v) in (5,9):
                        n = 1 if len(v)==5 else 2
                        v = '#'+v[-n:]+v[1:-n]
                    paints.append({'attribute': key, **color_metrics(v)})
                require(len(paints)<=MAX_RECORDS,'Paint record budget exceeded')
        return {'status':'INVENTORY_ONLY','sha256':digest(raw),'literal_paints':paints,
                'note':'SVG literal paints only; CSS, opacity, gradients, references and rendered area are not resolved. Use existing logo-audit for structural review.'}
    return {'status':'INVENTORY_ONLY', **raster_report(raw,threshold)}


def saturate_logo(source, output, factor=None, threshold=.75, *, target=None, paints=()):
    """New PNG candidate; selected opaque paints in target mode, never edit an input."""
    from PIL import ImageCms
    require((factor is None) != (target is None), 'Choose factor or target saturation')
    require(isinstance(paints, (tuple,list)) and len(paints)<=64, 'Invalid paint selection')
    selected = {}
    if target is None:
        factor = number(factor,0,3)
        require(not paints, 'Paint selection requires target saturation')
    else:
        target = number(target,0,1)
        require(paints, 'Target saturation requires explicit source paints')
        for paint in paints:
            require(isinstance(paint,str) and re.fullmatch(r'#[0-9A-Fa-f]{6}',paint), 'Expected source #RRGGBB paint')
            rgb = tuple(int(paint[i:i+2],16) for i in (1,3,5))
            require(max(rgb)!=min(rgb) and rgb not in selected, 'Neutral or duplicate source paint')
            selected[rgb] = 0
    threshold = number(threshold,0,1)
    source, output = Path(source), Path(output)
    require(not any(p.is_symlink() for p in output.parents),'Symlink output parent forbidden')
    require(output.suffix.lower()=='.png' and not output.exists() and not output.is_symlink(), 'New PNG output required')
    raw = _read(source,MAX_IMAGE)
    img, meta = _safe_raster(raw)
    before = _image_metrics(img,threshold)
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r,g,b,a = px[x,y]
            if target is not None:
                if a != 255 or (r,g,b) not in selected:
                    continue
                selected[(r,g,b)] += 1
            elif not a:
                continue
            h,l,s = colorsys.rgb_to_hls(r/255,g/255,b/255)
            saturation = target if target is not None else min(1,s*factor)
            px[x,y] = (*[round(v*255) for v in colorsys.hls_to_rgb(h,l,saturation)],a)
    require(all(selected.values()), 'Selected opaque source paint absent')
    stream=io.BytesIO()
    img.save(stream,format='PNG',icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
    data=stream.getvalue()
    require(len(data)<=MAX_IMAGE,'Output byte budget exceeded')
    after=raster_report(data,threshold)
    require(_sha(source)==digest(raw),'Source changed during inspection')
    with output.open('xb') as f:
        f.write(data)
    return {'status':'CANDIDATE_GENERATED','source_sha256':digest(raw),'source_color_management':meta['color_management'],
            **({'factor':factor} if target is None else {'target_saturation':target,
               'selected_opaque_paints':[{'source_rgb':'#'+''.join(f'{v:02X}' for v in rgb),
                                          'matched_pixels':count} for rgb,count in selected.items()]}),
            'before':before,'after':after,'note':'HSL hue/lightness approximately preserved after 8-bit quantization; alpha preserved. New candidate, not brand approval.'}


class Inventory:
    """A single resource namespace; qualifier selection is exact/default, not Android runtime."""
    def __init__(self, qualifier='values', theme=None):
        require(re.fullmatch(r'values(?:-[A-Za-z0-9+_-]+)?', qualifier) is not None, 'Invalid values qualifier')
        self.qualifier, self.theme = qualifier, theme
        self.records, self.skipped, self.files, self.icons, self.color_modes = [], [], [], [], []
        self.colors, self.styles = defaultdict(list), defaultdict(list)

    def add(self, path, field, value, qualifier='', **extra):
        record = classify(value)
        if record:
            self.append({'path': path, 'field': field, 'qualifier': qualifier, **record, **extra})

    def append(self, record):
        require(len(self.records)<MAX_RECORDS,'Color record budget exceeded')
        self.records.append(record)

    def xml(self, path, raw):
        root = parse_xml(raw, max_bytes=MAX_TEXT)
        parts = PurePosixPath(path).parts
        folder = parts[-2] if len(parts)>1 else ''
        q = folder if folder.startswith('values') else ('values-'+folder.split('-',1)[1] if '-' in folder and len(parts)>2 and parts[-3]=='res' else '')
        if root.tag == 'resources' and folder.startswith('values'):
            for el in root:
                kind = el.tag
                name = el.get('name','')
                if not name:
                    continue
                if kind=='color' or (kind=='item' and el.get('type')=='color'):
                    v = (el.text or '').strip()
                    self.colors[(q,name)].append(v)
                    self.add(path,'color/'+name,v,q)
                if kind=='style':
                    items = defaultdict(list)
                    for item in el.findall('item'):
                        key = item.get('name','')
                        v = (item.text or '').strip()
                        items[key].append(v)
                        self.add(path,'style/'+name+'/'+key,v,q,style=name)
                        if re.fullmatch(color_spaces.FEATURES['window-blur'], key.split(':')[-1]):
                            self.append({'path':path,'field':'style/'+name+'/'+key,'qualifier':q,
                                         'kind':'modern-color-feature-candidate','feature':'window-blur','value':v})
                    parent = el.get('parent')
                    self.styles[(q,name)].append((parent,items))
        for el in root.iter():
            for key,v in el.attrib.items():
                attr = _local(key)
                if re.fullmatch(color_spaces.FEATURES['window-blur'], attr):
                    self.append({'path':path,'field':_local(el.tag)+'/@'+attr,'qualifier':q,
                                 'kind':'modern-color-feature-candidate','feature':'window-blur','value':v})
                if attr in COLOR_ATTRIBUTES or (classify(v) and (v.startswith('@color/') or v.startswith('@android:color/'))):
                    states = {_local(k): x for k,x in el.attrib.items() if _local(k).startswith('state_')}
                    modifiers = {_local(k): x for k,x in el.attrib.items() if _local(k) in ('alpha','lStar','fillAlpha','strokeAlpha')}
                    self.add(path,_local(el.tag)+'/@'+attr,v,q,**({'states':states} if states else {}),**({'modifiers':modifiers} if modifiers else {}))
                if key == ANDROID+'colorMode':
                    self.color_modes.append({'path':path,'element':_local(el.tag),'declared':v})
                if root.tag=='manifest' and key in (ANDROID+'icon',ANDROID+'roundIcon'):
                    self.icons.append({'path':path,'element':_local(el.tag),'role':attr,'reference':v})
                if root.tag=='adaptive-icon' and key==ANDROID+'drawable':
                    self.icons.append({'path':path,'element':_local(el.tag),'role':_local(el.tag),'reference':v})
        if root.tag=='selector' and folder.startswith('color'):
            self.colors[('values' if folder=='color' else 'values'+folder[5:],PurePosixPath(path).stem)].append(None)

    def source(self, path, raw):
        text=raw.decode('utf-8')
        for line_no,line in enumerate(text.splitlines(),1):
            for feature,pattern in color_spaces.FEATURES.items():
                match=re.search(pattern,line)
                if match:
                    self.append({'path':path,'line':line_no,'kind':'modern-color-feature-candidate','feature':feature,'value':match.group()})
            if path.endswith('.smali'):
                m=SMALI.fullmatch(line)
                if m:
                    # Full-width numeric constants are candidates, small ordinary integers are omitted.
                    v=m[2]
                    if len(v.lstrip('-').removeprefix('0x'))>=6 or v.startswith('-'):
                        rec=smali_candidate(m[1],v)
                        if rec:
                            self.append({'path':path,'line':line_no,**rec})
            else:
                for m in COMPOSE.finditer(line):
                    self.append({'path':path,'line':line_no,'kind':'compose-literal-candidate','value':m[1],'argb':'#'+m[1][2:].upper()})
                for m in DYNAMIC.finditer(line):
                    self.append({'path':path,'line':line_no,'kind':'dynamic-color-candidate','value':m[1]})

    def select(self, table, name):
        values=table.get((self.qualifier,name),[]) or table.get(('values',name),[])
        if len(values)>1:
            return 'ambiguous',None
        if not values:
            return 'missing',None
        return 'found',values[0]

    def resolve(self, value, theme=None, visited=()):
        if len(visited)>=32 or (value,theme) in visited:
            return {'status':'cycle-or-depth-limit'}
        chain=visited+((value,theme),)
        info=classify(value)
        if not info:
            return {'status':'unsupported-value'}
        if info['kind']=='literal':
            return {'status':'resolved-static','argb':info['argb']}
        if info['kind'] in ('system-resource','system-attribute'):
            return {'status':'requires-framework-or-runtime'}
        m=REF.fullmatch(value)
        if m:
            if m['pkg'] or m['type']!='color':
                return {'status':'requires-external-resource-or-drawable'}
            status, v=self.select(self.colors,m['name'])
            if status!='found':
                return {'status':status}
            if v is None:
                return {'status':'state-dependent'}
            return self.resolve(v,theme,chain)
        m=ATTR.fullmatch(value)
        if not m or m['pkg'] or not theme:
            return {'status':'requires-theme-or-runtime'}
        attr=m['name']
        original=theme
        seen=set()
        for _ in range(32):
            if theme in seen:
                return {'status':'theme-inheritance-cycle'}
            seen.add(theme)
            status,style=self.select(self.styles,theme)
            if status!='found':
                return {'status':'theme-'+status}
            parent,items=style
            if attr in items:
                if len(items[attr])!=1:
                    return {'status':'ambiguous'}
                return self.resolve(items[attr][0],original,chain)
            if parent is None:
                parent=theme.rpartition('.')[0]
            if not parent:
                break
            if parent.startswith('@style/'):
                parent=parent[7:]
            if not re.fullmatch(r'[\w.]+',parent):
                return {'status':'requires-external-theme'}
            theme=parent
        return {'status':'theme-attribute-unresolved'}

    def report(self):
        for record in self.records:
            if record['kind'] in ('literal','resource-reference','theme-attribute','system-resource','system-attribute'):
                # Resolve only the selected configuration; do not use it to resolve another qualifier.
                if record.get('qualifier') not in ('','values',self.qualifier):
                    record['resolution']={'status':'other-configuration'}
                elif record['kind']=='literal':
                    record['resolution']={'status':'resolved-static','argb':record['argb']}
                else:
                    record['resolution']=self.resolve(record['value'],record.get('style') or self.theme)
            if 'argb' in record:
                record['metrics']=color_metrics(record['argb'])
        return {'status':'INVENTORY_ONLY','qualifier':self.qualifier,'theme':self.theme,'records':self.records,'files':self.files,
                'skipped':self.skipped,'icon_references':self.icons,'declared_color_modes':self.color_modes,
                'note':'Literal and resolved colors are base paints, not effective colors after modifiers or blending. Exact qualifier/default lookup only in one resource namespace; no full Android resource precedence, framework, runtime theme, merged modules or rendered icon composition. Smali/Compose/dynamic hits are lexical candidates.'}


def inventory(root, qualifier='values', theme=None, threshold=.75):
    root=Path(root)
    threshold=number(threshold,0,1)
    require(root.is_dir() and not root.is_symlink(),'Expected regular source directory')
    inv=Inventory(qualifier,theme)
    total=examined=visited=0
    for folder,dirs,names in os.walk(root,followlinks=False):
        base=Path(folder)
        dirs[:]=sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not (base/d).is_symlink())
        visited+=len(dirs)+len(names)
        require(visited<=100000,'Directory traversal budget exceeded')
        for name in sorted(names):
            p=base/name
            if p.is_symlink() or not p.is_file():
                continue
            path=p.relative_to(root).as_posix()
            parts=PurePosixPath(path).parts
            resource_xml=p.suffix=='.xml' and 'res' in parts[:-1]
            manifest=name=='AndroidManifest.xml'
            source=p.suffix in ('.kt','.java','.smali')
            if not (resource_xml or manifest or source):
                continue
            examined+=1
            require(examined<=MAX_FILES,'File budget exceeded')
            try:
                raw=_read(p,MAX_TEXT)
                total+=len(raw)
                require(total<=MAX_TOTAL,'Total input budget exceeded')
                if resource_xml or manifest:
                    inv.xml(path,raw)
                else:
                    inv.source(path,raw)
                inv.files.append({'path':path,'sha256':digest(raw)})
            except (UnicodeError,OSError,ValueError) as exc:
                if 'budget exceeded' in str(exc) and ('Total' in str(exc) or 'record' in str(exc)):
                    raise
                inv.skipped.append({'path':path,'reason':str(exc)[:200]})
    result=inv.report()
    # Resolve filenames from manifest and adaptive icon layers, including nonstandard names.
    refs={(m['type'],m['name']) for item in inv.icons if (m:=REF.fullmatch(item['reference'])) and not m['pkg'] and m['type'] in ('mipmap','drawable')}
    images=[]
    image_count=0
    for folder,dirs,names in os.walk(root,followlinks=False):
        base=Path(folder)
        dirs[:]=sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not (base/d).is_symlink())
        category=base.name.split('-')[0]
        if base.parent.name!='res' or category not in ('mipmap','drawable'):
            continue
        for name in sorted(names):
            p=base/name
            if p.suffix.lower() not in RASTER or p.is_symlink() or not p.is_file():
                continue
            named=(category,p.stem) in refs
            if not named and category!='mipmap' and not re.search(r'icon|launcher|logo',p.stem,re.I):
                continue
            image_count+=1
            require(image_count<=128,'Icon candidate budget exceeded')
            try:
                raw=_read(p,MAX_IMAGE)
                total+=len(raw)
                require(total<=MAX_TOTAL,'Total input budget exceeded')
                images.append({'path':p.relative_to(root).as_posix(),'selection':'declared-reference' if named else 'filename-candidate',**raster_report(raw,threshold)})
            except (OSError,ValueError) as exc:
                if 'Total input budget exceeded' in str(exc):
                    raise
                inv.skipped.append({'path':p.relative_to(root).as_posix(),'reason':str(exc)[:200]})
    result['raster_icon_candidates']=images
    return result


def apk(path, threshold=.75, decoded_root=None, qualifier='values', theme=None):
    """Read compiled resource and raster evidence without APK execution or disk extraction."""
    path=Path(path)
    threshold=number(threshold,0,1)
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=1024**3,'Unsupported APK input')
    before=_sha(path)
    images,skipped=[],[]
    total=0
    omitted=0
    binary={}; binary_errors=[]; binary_xml={}; declared=set(); binary_xml_omitted=0
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        names=[i.filename for i in infos]
        require(len(names)<=100000 and len(set(names))==len(names) and 'AndroidManifest.xml' in names,'Invalid APK directory')
        require(all(not (n.startswith('/') or '\\' in n or ':' in n or '..' in n.split('/')) for n in names),'Unsafe APK path')
        require(not any(stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1 for i in infos),'Unsupported symlink or encrypted ZIP member')
        def read_binary(item):
            nonlocal total
            require(0<item.file_size<=color_binary.MAX_BINARY and total+item.file_size<=MAX_TOTAL,'Binary input budget exceeded')
            total+=item.file_size
            with z.open(item) as f:
                raw=f.read(color_binary.MAX_BINARY+1)
            require(len(raw)==item.file_size,'ZIP entry size mismatch')
            return raw
        for member,parser,key in (('resources.arsc',color_binary.table,'table'),('AndroidManifest.xml',color_binary.xml,'manifest')):
            if member not in names:
                binary_errors.append({'path':member,'reason':'missing member'})
                continue
            try:
                parsed=parser(read_binary(z.getinfo(member)))
                if key=='manifest':
                    require(parsed['nodes'][0]['tag']=='manifest','Expected Android manifest root')
                binary[key]=parsed
            except (ValueError,OSError,RuntimeError,NotImplementedError,zipfile.BadZipFile) as exc:
                binary_errors.append({'path':member,'reason':str(exc)[:200]})
        if 'table' in binary and 'manifest' in binary:
            binary['launcher']=color_binary.launcher_paths(binary['table'],binary['manifest'])
            declared=set(binary['launcher']['paths'])
        # Compiled resource XML may have obfuscated file names. Inspect typed paints,
        # selector states, gradients and adaptive icon declarations without rendering.
        xml_nodes=0
        for item in sorted(infos,key=lambda i:(i.filename not in declared,i.filename)):
            if not (item.filename.startswith('res/') and item.filename.endswith('.xml')):
                continue
            if len(binary_xml)>=128 or xml_nodes>=20000 or total+item.file_size>MAX_TOTAL:
                binary_xml_omitted+=1
                continue
            try:
                report=color_binary.xml(read_binary(item))
                xml_nodes+=len(report['nodes'])+sum(len(n['attributes']) for n in report['nodes'])
                require(xml_nodes<=20000,'Aggregate XML node/attribute budget exceeded')
                binary_xml[item.filename]=report
            except (ValueError,OSError,RuntimeError,NotImplementedError,zipfile.BadZipFile) as exc:
                if len(binary_errors)<256:
                    binary_errors.append({'path':item.filename,'reason':str(exc)[:200]})
                else:
                    binary_xml_omitted+=1
        if 'table' in binary and 'manifest' in binary:
            binary['launcher']=color_binary.launcher_paths(binary['table'],binary['manifest'],binary_xml)
            declared=set(binary['launcher']['paths'])
        for item in sorted(infos,key=lambda i:i.filename):
            p=PurePosixPath(item.filename)
            if len(p.parts)<2 or p.parts[0]!='res' or p.suffix.lower() not in RASTER:
                continue
            # Include obfuscated res paths; no assumption that a drawable is a launcher icon.
            if len(images)+len(skipped)>=256 or total+item.file_size>MAX_TOTAL:
                omitted+=1
                continue
            try:
                require(0<item.file_size<=MAX_IMAGE,'Image byte budget exceeded')
                require(total+item.file_size<=MAX_TOTAL,'Total input budget exceeded')
                total+=item.file_size
                with z.open(item) as f:
                    raw=f.read(MAX_IMAGE+1)
                require(len(raw)==item.file_size,'ZIP entry size mismatch')
                images.append({'path':item.filename,'selection':'manifest-referenced-resource' if item.filename in declared else 'unverified-raster-resource',**raster_report(raw,threshold)})
            except (OSError,ValueError,RuntimeError,NotImplementedError,zipfile.BadZipFile) as exc:
                if 'Total input budget exceeded' in str(exc):
                    raise
                skipped.append({'path':item.filename,'reason':str(exc)[:200]})
    require(_sha(path)==before,'APK changed during inspection')
    out={'status':'INVENTORY_ONLY','apk_sha256':before,'signature':'not_verified','resource_table':binary.get('table',{}).get('status','not_decoded'),
         'manifest':binary.get('manifest',{}).get('status','not_decoded'),'raster_candidates':images,'skipped':skipped,'omitted_budget_candidates':omitted,
         'compiled_evidence':binary,'compiled_xml':binary_xml,'binary_errors':binary_errors,'omitted_binary_xml':binary_xml_omitted,
         'note':'Static compiled evidence only. Manifest-referenced assets are declarations, not proof of effective launcher appearance. No APK execution, signing, rebuilding or modification.'}
    if omitted or skipped or binary_errors or binary_xml_omitted or any(v.get('status')=='PARTIAL' for v in (*binary.values(),*binary_xml.values())):
        out['status']='INCOMPLETE'
    if decoded_root is not None:
        out['decoded_evidence']=inventory(decoded_root,qualifier,theme,threshold)
        out['decoded_correspondence']='caller-supplied; not cryptographically verified against APK'
    return out


COMMANDS=('color-value','color-audit','logo-color-audit','apk-color-audit','logo-saturation','color-spaces','color-transfer','color-convert','color-capabilities','creative-palette')


def register(subparsers, profiles):
    for command in COMMANDS:
        p=subparsers.add_parser(command)
        p.add_argument('--profile',type=str.upper,choices=tuple(profiles),required=True)
        p.add_argument('--api',type=color_registry.parse_api,help='Target API major or major.minor; defaults to latest reviewed stable major')
        p.add_argument('--channel',type=str.lower,choices=color_registry.CHANNELS,help='Optional conservative build-channel override')
        if command in ('color-spaces','color-capabilities'):
            continue
        if command=='creative-palette':
            p.add_argument('input',type=Path)
            continue
        if command=='color-convert':
            p.add_argument('space',choices=color_spaces.CONVERTIBLE)
            p.add_argument('components',type=float,nargs=3)
            continue
        if command=='color-transfer':
            p.add_argument('transfer',choices=('srgb','linear','pq','hlg'))
            p.add_argument('value',type=float)
            p.add_argument('--inverse',action='store_true')
            continue
        p.add_argument('input',type=str if command=='color-value' else Path)
        if command=='color-value':
            p.add_argument('--representation',choices=('xml','argb32','colorlong'),required=True)
            continue
        p.add_argument('--threshold',type=float,default=.75)
        if command in ('color-audit','apk-color-audit'):
            p.add_argument('--qualifier',default='values')
            p.add_argument('--theme')
        if command=='apk-color-audit':
            p.add_argument('--decoded-root',type=Path)
        if command=='logo-saturation':
            p.add_argument('output',type=Path)
            mode=p.add_mutually_exclusive_group(required=True)
            mode.add_argument('--factor',type=float)
            mode.add_argument('--target-saturation',type=float)
            p.add_argument('--paint',action='append',default=[],help='Exact opaque normalized sRGB #RRGGBB source paint; repeat in target mode')


def run(args):
    registry=color_registry.load()
    context=registry.context(args.api,args.channel)
    if args.cmd=='color-capabilities':
        out=registry.report(args.api,args.channel)
    elif args.cmd=='creative-palette':
        out=creative_palette.generate(read_json(args.input),registry,args.api,args.channel)
    elif args.cmd=='color-spaces':
        out=color_spaces.catalog(args.api,args.channel,registry=registry)
    elif args.cmd=='color-convert':
        out=color_spaces.convert_to_srgb(args.space,args.components)
    elif args.cmd=='color-transfer':
        out=color_spaces.transfer_report(args.transfer,args.value,args.inverse)
    elif args.cmd=='color-value':
        out={'status':'INVENTORY_ONLY',**typed_color(args.input,args.representation,args.api,args.channel,registry=registry)}
    elif args.cmd=='color-audit':
        out=inventory(args.input,args.qualifier,args.theme,args.threshold)
    elif args.cmd=='apk-color-audit':
        out=apk(args.input,args.threshold,args.decoded_root,args.qualifier,args.theme)
    elif args.cmd=='logo-color-audit':
        out=logo(args.input,args.threshold)
    elif args.cmd=='logo-saturation':
        out=saturate_logo(args.input,args.output,args.factor,args.threshold,target=args.target_saturation,paints=args.paint)
    else:
        raise ValueError('Unknown color command')
    return {'profile':args.profile,'platform_context':context,**out}
