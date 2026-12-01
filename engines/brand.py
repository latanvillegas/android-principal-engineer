"""Offline Android design tokens and declared brand compliance; no remote services."""
import html
from pathlib import Path
from . import design
from .common import require, write_new, json_text

PROFILES = {
    'FAST': ('essential flows and states', 'semantic colors and basic contrast', '48dp interactive targets'),
    'STANDARD': ('reusable components and design tokens', 'light/dark and adaptive layouts', 'component states and accessibility'),
    'PRODUCTION': ('approved visual identity and token compliance', 'release screenshots and visual regression where available', 'TalkBack, scaling, motion and performance evidence'),
    'ENTERPRISE': ('versioned approved design system and exception records', 'traceable brand and accessibility review', 'independent review when required and release evidence'),
}
COLOR_ROLES = ('background', 'surface', 'primary', 'error', 'success', 'warning')
MODES = ('light', 'dark')
TYPE_DEFAULT = {'title': 24, 'body': 16, 'label': 14, 'caption': 12}
SPACE_DEFAULT = {'xs': 4, 'sm': 8, 'md': 16, 'lg': 24, 'xl': 32}
SHAPE_DEFAULT = {'small': 8, 'medium': 12, 'large': 24}


def profile_name(value):
    require(isinstance(value, str) and value.upper() in PROFILES, 'Explicit operating profile required')
    return value.upper()


def text_field(value, name, limit=120):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit
            and len(value) <= limit and all(ord(c) >= 32 and c not in '\x7f\u2028\u2029' for c in value),
            'Invalid ' + name)
    return value.strip()


def fields(data, allowed):
    require(isinstance(data, dict) and set(data) <= set(allowed), 'Unknown or invalid design fields')


def dimensions(overrides, defaults, low, high):
    fields(overrides, defaults)
    result = dict(defaults, **overrides)
    require(all(type(v) is int and low <= v <= high for v in result.values()), 'Invalid integer dimension')
    return result


def manifest(spec):
    fields(spec, ('brand', 'revision', 'seed', 'themes', 'typography_sp', 'spacing_dp', 'shape_dp'))
    name = text_field(spec['brand'], 'brand')
    revision = text_field(spec['revision'], 'revision', 64)
    seed = spec['seed']
    design.rgb(seed)
    themes = design.palette(seed)['themes']
    overrides = spec.get('themes', {})
    fields(overrides, MODES)
    for mode in MODES:
        given = overrides.get(mode, {})
        fields(given, (*COLOR_ROLES, *('on_' + k for k in COLOR_ROLES)))
        for key, value in given.items():
            design.rgb(value)
            themes[mode][key] = value.upper()
        for key in COLOR_ROLES:
            if key in given and 'on_' + key not in given:
                themes[mode]['on_' + key] = design.on_color(themes[mode][key])
    return {'brand': name, 'revision': revision, 'seed': seed.upper(), 'themes': themes,
            'typography_sp': dimensions(spec.get('typography_sp', {}), TYPE_DEFAULT, 8, 96),
            'spacing_dp': dimensions(spec.get('spacing_dp', {}), SPACE_DEFAULT, 0, 128),
            'shape_dp': dimensions(spec.get('shape_dp', {}), SHAPE_DEFAULT, 0, 128)}


def contrast_report(tokens):
    return design.audit_pairs([
        {'name': mode + '.' + role, 'foreground': tokens['themes'][mode]['on_' + role],
         'background': tokens['themes'][mode][role], 'kind': 'normal-text'}
        for mode in MODES for role in COLOR_ROLES
    ])


def preview(tokens):
    # All CSS values are validated hex colors or integers. Escape the supplied brand text.
    sections = []
    for mode in MODES:
        t = tokens['themes'][mode]
        sections.append(
            '<section style="background:' + t['background'] + ';color:' + t['on_background'] + '">'
            '<h2>' + mode.title() + '</h2><article style="background:' + t['surface'] +
            ';color:' + t['on_surface'] + '"><h3>' + html.escape(tokens['brand']) +
            '</h3><p>Example content state</p><button style="background:' + t['primary'] +
            ';color:' + t['on_primary'] + '">Continue</button></article>'
            '<p style="background:' + t['error'] + ';color:' + t['on_error'] + '">Example error state</p></section>'
        )
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Brand concept preview</title><style>body{font:16px system-ui;margin:16px}'
            'main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:16px}'
            'section,article{padding:16px;border-radius:12px}button{font:inherit;min-height:48px;border:0;padding:12px;border-radius:8px}'
            'button:focus-visible{outline:3px solid currentColor;outline-offset:-5px}</style>'
            '<h1>Brand concept preview</h1><p>Concept only, not a rendered Android screen.</p><main>' +
            ''.join(sections) + '</main></html>\n')


def export(spec, destination, profile):
    profile = profile_name(profile)
    tokens = manifest(spec)
    contrast = contrast_report(tokens)
    d = Path(destination)
    d.mkdir()
    write_new(d/'brand-tokens.json', json_text(tokens))
    for mode, theme in tokens['themes'].items():
        folder = d/'res'/('values' if mode == 'light' else 'values-night')
        folder.mkdir(parents=True)
        write_new(folder/'brand_colors.xml', '<resources>\n' +
                  ''.join(f'    <color name="brand_{key}">{value}</color>\n' for key, value in theme.items()) +
                  '</resources>\n')
    dims = []
    for group, unit, prefix in (('typography_sp', 'sp', 'type'), ('spacing_dp', 'dp', 'space'), ('shape_dp', 'dp', 'radius')):
        dims.extend(f'    <dimen name="brand_{prefix}_{key}">{value}{unit}</dimen>\n'
                    for key, value in tokens[group].items())
    write_new(d/'res/values/brand_dimensions.xml', '<resources>\n' + ''.join(dims) + '</resources>\n')
    lines = ['import androidx.compose.ui.graphics.Color', 'import androidx.compose.ui.unit.dp',
             'import androidx.compose.ui.unit.sp', '', 'object BrandTokens {']
    for mode, theme in tokens['themes'].items():
        lines.append('    object ' + mode.title() + ' {')
        lines.extend(f'        val {key} = Color(0xFF{value[1:]})' for key, value in theme.items())
        lines.append('    }')
    for group, unit, name in (('typography_sp', 'sp', 'Typography'), ('spacing_dp', 'dp', 'Spacing'), ('shape_dp', 'dp', 'Shape')):
        lines.append('    object ' + name + ' {')
        lines.extend(f'        val {key} = {value}.{unit}' for key, value in tokens[group].items())
        lines.append('    }')
    write_new(d/'BrandTokens.kt', '\n'.join(lines + ['}', '']))
    write_new(d/'preview.html', preview(tokens))
    report = {'status': contrast['status'], 'profile': profile, 'contrast': contrast,
              'review_checklist': list(PROFILES[profile]),
              'note': 'Generated candidates only. HSL seed defaults are not Material HCT; no approval, actual UI, font, logo or accessibility verification is implied.'}
    write_new(d/'design-review.json', json_text(report))
    return report


def audit(approved, observed, profile):
    profile = profile_name(profile)
    expected = manifest(approved)
    require(isinstance(observed, dict), 'Expected an observed token manifest')
    differences = []
    # Compare declared evidence as supplied; do not fill missing observed values with defaults.
    def compare(a, b, path):
        if isinstance(a, dict):
            if not isinstance(b, dict):
                differences.append({'field': path, 'issue': 'missing or invalid object'})
                return
            for key in sorted(set(a) | set(b)):
                name = path + '.' + key if path else key
                if key not in a or key not in b:
                    differences.append({'field': name, 'issue': 'unexpected' if key not in a else 'missing'})
                else:
                    compare(a[key], b[key], name)
        elif type(a) is not type(b) or a != b:
            differences.append({'field': path, 'issue': 'value mismatch'})
    compare(expected, observed, '')
    contrast = contrast_report(expected)
    return {'status': 'FAIL' if differences or contrast['status'] != 'PASS' else 'PASS',
            'profile': profile, 'differences': differences, 'approved_contrast': contrast,
            'review_checklist': list(PROFILES[profile]),
            'note': 'Checks declared token values against the supplied baseline, not source extraction, actual rendered UI, fonts, logo, authorization or accessibility certification.'}
