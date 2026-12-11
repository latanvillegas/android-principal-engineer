"""Platform color-space catalogue and explicit numerical transfer functions.
Android IDs are not interchangeable with Compose IDs. No display simulation.
"""
import math
from .common import require, number

from . import color_registry


def describe(space, api=None, channel=None, *, registry=None):
    registry = registry if registry is not None else color_registry.load()
    ctx = registry.context(api, channel)
    if type(space) is int:
        if space not in registry.spaces:
            return {'id': space, 'status': 'unknown-platform-id', 'effective_channel': ctx['effective_channel'], 'runtime_availability': 'not_verified'}
        row = registry.spaces[space]
    else:
        row = next((r for r in registry.spaces.values() if r['name'] == space), None)
        require(row is not None, 'Unknown Android color space')
    return {**row, 'status': registry.availability(row['min_api'], ctx),
            'effective_channel': ctx['effective_channel'], 'runtime_availability': 'not_verified'}


def catalog(api=None, channel=None, *, registry=None):
    registry = registry if registry is not None else color_registry.load()
    return {'status':'INVENTORY_ONLY', **registry.context(api, channel),
            'spaces':[describe(i, api, channel, registry=registry) for i in sorted(registry.spaces)],
            'note':'Android platform Named IDs, not Compose IDs. Registry presence is not device gamut, HDR or flag availability.'}


def transfer_value(name, x, inverse=False):
    """Independent reference transfer math; PQ normalized to 10000 cd/m², HLG scene-relative.
    Not Android's display normalization, OOTF, tone mapping, or color-space matrix.
    """
    x=number(x,0,1)
    if name=='srgb':
        return (x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) if inverse else (12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)
    if name=='linear': return x
    if name=='pq':
        m1,m2,c1,c2,c3=2610/16384,2523/32,3424/4096,2413/128,2392/128
        if inverse:
            p=x**(1/m2); return (max(p-c1,0)/(c2-c3*p))**(1/m1)
        p=x**m1; return ((c1+c2*p)/(1+c3*p))**m2
    if name=='hlg':
        a=.17883277; b=1-4*a; c=.5-a*math.log(4*a)
        if inverse: return x*x/3 if x<=.5 else (math.exp((x-c)/a)+b)/12
        return math.sqrt(3*x) if x<=1/12 else a*math.log(12*x-b)+c
    raise ValueError('Unsupported standalone transfer; no inferred conversion')


def transfer_report(name,x,inverse=False):
    y=transfer_value(name,x,inverse)
    return {'status':'INVENTORY_ONLY','transfer':name,'direction':'encoded-to-linear' if inverse else 'linear-to-encoded','input':x,'output':y,'normalization':'PQ 10000 cd/m²' if name=='pq' else 'HLG scene relative, no OOTF' if name=='hlg' else 'relative SDR','note':'Reference scalar transfer only; no gamut conversion, HDR rendering or display tone mapping.'}

# Lexical detections, deliberately distinct from runtime support.
FEATURES={
 'material-hct':r'\b(?:Hct|HCT|Cam16|TonalPalette|MaterialColorUtilities)\b',
 'material-dynamic':r'\b(?:dynamicLightColorScheme|dynamicDarkColorScheme|DynamicColors|WallpaperColors)\b',
 'material-expressive':r'\b(?:MaterialExpressiveTheme|Material3Expressive|expressiveLightColorScheme|expressiveDarkColorScheme)\b',
 'hdr-headroom':r'\b(?:setDesiredHdrHeadroom|getDesiredHdrHeadroom|setHdrHeadroom)\b',
 'gainmap':r'\b(?:Gainmap|GainMap|hasGainmap|setGainmap|getGainmap)\b',
 'shader':r'\b(?:RuntimeShader|AGSL)\b',
 'window-blur':r'\b(?:setBackgroundBlurRadius|setBlurBehindRadius|FLAG_BLUR_BEHIND|windowBackgroundBlurRadius|windowBlurBehindEnabled|windowBlurBehindRadius)\b',
 'window-blur-runtime':r'\b(?:isCrossWindowBlurEnabled|addCrossWindowBlurEnabledListener|removeCrossWindowBlurEnabledListener)\b',
 'content-render-effect':r'\b(?:createBlurEffect|setRenderEffect|createRuntimeShaderEffect)\b',
 'compose-content-blur':r'\bModifier\s*\.\s*blur\b',
 'minor-sdk-check':r'\b(?:SDK_INT_FULL|VERSION_CODES_FULL)\b',
 'backdrop-render-effect':r'\bsetBackdropRenderEffect\b',
 'surface-blur-regions':r'\b(?:setBlurRegions|BlurRegion)\b',
 'color-space':r'\b(?:ColorSpace|ColorSpaces|ColorLong|ColorInt)\b',
 'hdr':r'\b(?:BT2020_HLG|BT2020_PQ|HDR10|HDR10_PLUS|DOLBY_VISION|HLG|DISPLAY_BT2020|COLOR_MODE_HDR)\b',
}

# D65 linear RGB to XYZ (relative Y=1); reference matrices from standard primaries.
RGB_XYZ={
 'SRGB':((.4123907993,.3575843394,.1804807884),(.2126390059,.7151686788,.0721923154),(.0193308187,.1191947798,.9505321522)),
 'DISPLAY_P3':((.4865709486,.2656676932,.1982172852),(.2289745641,.6917385218,.0792869141),(0,.0451133819,1.0439443689)),
 'BT2020':((.6369580483,.1446169036,.1688809752),(.2627002120,.6779980715,.0593017165),(0,.0280726930,1.0609850577)),
}
XYZ_SRGB=((3.2409699419,-1.5373831776,-.4986107603),(-.9692436363,1.8759675015,.0415550574),(.0556300797,-.2039769589,1.0569715142))
CONVERTIBLE=('SRGB','LINEAR_SRGB','DISPLAY_P3','DISPLAY_BT2020')


def _mul(matrix,vector):
    return [sum(a*b for a,b in zip(row,vector)) for row in matrix]


def convert_to_srgb(space,components):
    """SDR normalized RGB only; return unclipped target linear values and gamut evidence."""
    require(space in CONVERTIBLE and len(components)==3,'Unsupported conversion or component count')
    rgb=[number(x,0,1) for x in components]
    linear=rgb if space=='LINEAR_SRGB' else [transfer_value('srgb',x,True) for x in rgb]
    primary='BT2020' if space=='DISPLAY_BT2020' else 'SRGB' if space=='LINEAR_SRGB' else space
    xyz=_mul(RGB_XYZ[primary],linear)
    result=_mul(XYZ_SRGB,xyz)
    inside=all(-1e-8<=x<=1+1e-8 for x in result)
    out={'status':'INVENTORY_ONLY','source_space':space,'input':rgb,'xyz_d65':xyz,'linear_srgb_unclipped':result,'in_srgb_gamut':inside,
         'note':'No clipping or gamut mapping. Normalized SDR only; not Android Connector equivalence or HDR tone mapping.'}
    if inside: out['srgb']=[transfer_value('srgb',min(1,max(0,x))) for x in result]
    return out
