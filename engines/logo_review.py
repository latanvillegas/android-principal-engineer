"""Bounded, read-only SVG structure inspection; not a renderer or sanitizer."""
import math
import re
from pathlib import Path
from xml.parsers import expat
from .brand import profile_name
from .common import require, digest

SVG = 'http://www.w3.org/2000/svg'
MAX_BYTES = 1024 * 1024
MAX_ELEMENTS = 2000
MAX_DEPTH = 32
GEOMETRY = {'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon'}
ELEMENTS = GEOMETRY | {'svg', 'g', 'title', 'desc'}
ATTRIBUTES = set('viewBox width height x y x1 y1 x2 y2 cx cy r rx ry d points transform fill stroke stroke-width stroke-linecap stroke-linejoin stroke-miterlimit fill-rule clip-rule fill-opacity stroke-opacity opacity preserveAspectRatio id version'.split())
COLOR = re.compile(r'#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?|none|black|white|transparent', re.I)


def audit(path, profile):
    profile = profile_name(profile)
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.suffix.lower() == '.svg', 'Expected a regular SVG file')
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES + 1)
    require(0 < len(raw) <= MAX_BYTES, 'Invalid SVG byte size')
    parser = expat.ParserCreate(namespace_separator=' ')
    depth = count = geometry = 0
    colors, issues = set(), set()
    viewbox = None

    def forbidden(*args):
        raise ValueError('DTD, entity declarations and processing instructions are forbidden')

    def start(name, attrs):
        nonlocal depth, count, geometry, viewbox
        depth += 1
        count += 1
        require(depth <= MAX_DEPTH and count <= MAX_ELEMENTS, 'SVG complexity budget exceeded')
        ns, _, local = name.rpartition(' ')
        if count == 1:
            require(ns == SVG and local == 'svg', 'Expected an SVG namespace root')
            try:
                values = [float(x) for x in re.split(r'[\s,]+', attrs.get('viewBox', '').strip())]
                if len(values) == 4 and all(math.isfinite(x) and abs(x) <= 1e7 for x in values) and values[2] > 0 and values[3] > 0:
                    viewbox = values
            except ValueError:
                pass
            if viewbox is None:
                issues.add('Missing or invalid bounded viewBox')
        if ns != SVG or local not in ELEMENTS or (local == 'svg' and count != 1):
            issues.add('Unsupported element: ' + local[:100])
        if ns == SVG and local in GEOMETRY:
            geometry += 1
        for key, value in attrs.items():
            if key not in ATTRIBUTES:
                issues.add('Unsupported attribute: ' + key.rsplit(' ', 1)[-1][:100])
            if re.search(r'url\s*\(|(?:https?|file|data|javascript):|^\s*//', value, re.I):
                issues.add('Possible reference or active content')
            if key in ('fill', 'stroke'):
                value = value.strip()
                if COLOR.fullmatch(value):
                    colors.add(value.lower())
                else:
                    issues.add('Unsupported paint value')

    def end(name):
        nonlocal depth
        depth -= 1

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = forbidden
    parser.EntityDeclHandler = forbidden
    parser.ExternalEntityRefHandler = forbidden
    parser.ProcessingInstructionHandler = forbidden
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as error:
        raise ValueError('Malformed SVG XML') from error
    if geometry == 0:
        issues.add('No supported vector geometry elements')
    return {'status': 'REVIEW' if issues else 'STATIC_CHECKED', 'profile': profile,
            'sha256': digest(raw), 'bytes': len(raw), 'view_box': viewbox,
            'elements': count, 'geometry_elements': geometry, 'literal_paints': sorted(colors),
            'issues': sorted(issues), 'note': 'Limited structural inspection only; no rendering, sanitization, geometry validation, trademark or Android compatibility approval.'}
