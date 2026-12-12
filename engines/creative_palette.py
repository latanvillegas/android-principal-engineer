"""Continuous perceptual palette candidates; no named-color or product-category presets."""
import math
import re
from . import design, brand, color_spaces
from .common import require, number

# Inverse OKLab transform to linear sRGB, and D65 XYZ-to-display transforms.
# References: https://www.w3.org/TR/css-color-4/#color-conversion-code
XYZ_TO_RGB = {
    'DISPLAY_P3': ((2.493496911941425,-.931383617919124,-.402710784450717),
                   (-.829488969561575,1.762664060318346,.023624685841944),
                   (.035845830243784,-.076172389268041,.956884524007687)),
    'DISPLAY_BT2020': ((1.716651187971268,-.355670783776392,-.253366281373660),
                       (-.666684351832489,1.616481236634939,.015768545813911),
                       (.017639857445311,-.042770613257809,.942103121235474)),
}
GAMUTS = ('SRGB', *XYZ_TO_RGB)
REQUIRED_ROLES = brand.COLOR_ROLES
MODES = brand.MODES


def _mul(matrix, vector):
    return [sum(a*b for a,b in zip(row,vector)) for row in matrix]


def _linear(l, c, h, space):
    a,b = c*math.cos(math.radians(h)), c*math.sin(math.radians(h))
    x = (l+.3963377774*a+.2158037573*b)**3
    y = (l-.1055613458*a-.0638541728*b)**3
    z = (l-.0894841775*a-1.2914855480*b)**3
    rgb = [4.0767416621*x-3.3077115913*y+.2309699292*z,
           -1.2684380046*x+2.6097574011*y-.3413193965*z,
           -.0041960863*x-.7034186147*y+1.7076147010*z]
    if space == 'SRGB':
        return rgb
    return _mul(XYZ_TO_RGB[space], _mul(color_spaces.RGB_XYZ['SRGB'], rgb))


def from_hex(value):
    r,g,b = [color_spaces.transfer_value('srgb', x/255, True) for x in design.rgb(value)]
    x = math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b)
    y = math.cbrt(.2119034982*r+.6806995451*g+.1073969566*b)
    z = math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b)
    l = .2104542553*x+.7936177850*y-.0040720468*z
    a = 1.9779984951*x-2.4285922050*y+.4505937099*z
    b = .0259040371*x+.7827717662*y-.8086757660*z
    c = math.hypot(a,b)
    return [min(1,max(0,l)), 0 if c<1e-7 else c, 0 if c<1e-7 else math.degrees(math.atan2(b,a))%360]


def coordinates(value):
    if isinstance(value,str):
        return from_hex(value)
    require(isinstance(value,list) and len(value)==3,'Expected #RRGGBB or [OKLCH L,C,h]')
    # Bound input to a generous engineering range, not a palette of known names.
    return [number(value[0],0,1), number(value[1],0,1), number(value[2],0,360)%360]


def map_color(value, space='SRGB'):
    require(space in GAMUTS,'No verified numerical adapter for this output gamut')
    l,c,h = coordinates(value)
    def inside(chroma):
        return all(-1e-8<=v<=1+1e-8 for v in _linear(l,chroma,h,space))
    mapped = c
    if not inside(c):
        low,high = 0.,c
        for _ in range(32):
            mid=(low+high)/2
            if inside(mid): low=mid
            else: high=mid
        mapped=low
    rgb=[color_spaces.transfer_value('srgb',min(1,max(0,v))) for v in _linear(l,mapped,h,space)]
    out={'space':space,'components':[round(v,9) for v in rgb],
         'requested_oklch':[l,c,h],'mapped_oklch':[l,mapped,h],
         'chroma_reduced':mapped<c-1e-8}
    if space=='SRGB':
        out['hex']=value.upper() if isinstance(value,str) else design.hexcolor([255*v for v in rgb])
    return out


def _text(value,name):
    return brand.text_field(value,name,limit=512)


def generate(spec, registry, api=None, channel=None):
    """Validate an authored app-specific brief, map arbitrary role colors and audit SDR contrast."""
    brand.fields(spec, ('brand','revision','purpose','audience','direction','themes','gamuts'))
    require({'brand','revision','purpose','audience','direction','themes'}<=set(spec),'Incomplete creative brief')
    brief={key:_text(spec[key],key) for key in ('purpose','audience','direction')}
    name=brand.text_field(spec['brand'],'brand')
    revision=brand.text_field(spec['revision'],'revision',64)
    modes=spec['themes']
    require(isinstance(modes,dict) and set(modes)==set(MODES),'Explicit light and dark themes required')
    requested=spec.get('gamuts',['SRGB'])
    require(isinstance(requested,list) and 1<=len(requested)<=16 and all(
        isinstance(v,str) and re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}',v) for v in requested)
        and len(set(requested))==len(requested),'Invalid gamut selection')
    ctx=registry.context(api,channel)
    options={}
    for space in requested:
        row=next((r for r in registry.spaces.values() if r['name']==space),None)
        options[space]={'adapter':'available' if space in GAMUTS else 'not_implemented',
                        'platform_status':registry.availability(row['min_api'],ctx) if row else 'unknown-space',
                        'runtime_availability':'not_verified'}
    available=[s for s in requested if s!='SRGB' and options[s]['adapter']=='available'
               and options[s]['platform_status']=='named-api-available']
    themes, details, pairs = {}, {}, []
    role_names=None
    for mode in MODES:
        roles=modes[mode]
        require(isinstance(roles,dict) and len(roles)<=48 and set(REQUIRED_ROLES)<=set(roles),
                'Explicit semantic colors required')
        require(all(re.fullmatch(r'[a-z][a-z0-9_]{0,47}',key) and not key.startswith('on_')
                    for key in roles),'Invalid role name')
        require(role_names is None or set(roles)==role_names,'Light/dark role mismatch')
        role_names=set(roles)
        tokens, records={},{}
        for role,item in roles.items():
            brand.fields(item,('color','on','reason'))
            require({'color','reason'}<=set(item),'Role color and rationale required')
            reason=_text(item['reason'],'role rationale')
            base=map_color(item['color'])
            fg=map_color(item.get('on',design.on_color(base['hex'])))
            tokens[role],tokens['on_'+role]=base['hex'],fg['hex']
            records[role]={'reason':reason,'background':base,'foreground':fg,
                           'wide_gamut_candidates':{s:{'background':map_color(item['color'],s),
                               'foreground':map_color(item.get('on',fg['hex']),s)} for s in available}}
            pairs.append({'name':mode+'.'+role,'foreground':fg['hex'],'background':base['hex'],'kind':'normal-text'})
        themes[mode],details[mode]=tokens,records
    contrast=design.audit_pairs(pairs)
    compatibility={mode:{key:themes[mode][key] for role in REQUIRED_ROLES for key in (role,'on_'+role)}
                   for mode in MODES}
    return {'status':'CANDIDATE_GENERATED' if contrast['status']=='PASS' else 'REVIEW',
            'brief':brief,'themes':themes,'role_details':details,'gamut_options':options,
            'contrast':contrast,'brand_spec':{'brand':name,'revision':revision,
                'seed':themes['light']['primary'],'themes':compatibility},
            'note':'Authored colors, not a creativity score or automatic product interpretation. Constant-lightness/hue chroma reduction is a bounded reference mapper, not the CSS normative gamut mapping algorithm. sRGB contrast only; wide-gamut candidates require independent display, contrast and runtime validation. Unsupported/preview spaces remain metadata, never silently converted.'}
