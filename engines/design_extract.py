"""Bounded static inventory of Android and web design literals; never executes source."""
import os
import re
import html
from pathlib import Path
from xml.etree import ElementTree as ET
from .common import require, digest, json_text, write_new
from .brand import profile_name

SKIP = {'.git', '.gradle', '.idea', 'build', 'node_modules', 'dist', 'vendor', '.venv', '__pycache__'}
LIMIT = 512 * 1024
MAX_FILES = 1500
PATTERNS = {
    'color': re.compile(r'\b(?:val|const\s+val)\s+([A-Za-z_]\w*)\s*(?::[^=\n]+)?=\s*Color\(\s*(0x[0-9a-fA-F]{8})\s*\)'),
    'dimension': re.compile(r'\b(?:val|const\s+val)\s+([A-Za-z_]\w*)\s*(?::[^=\n]+)?=\s*(\d+(?:\.\d+)?\.(?:dp|sp))\b'),
    'css-token': re.compile(r'(--[A-Za-z0-9_-]{1,100})\s*:\s*([^;{}\n]{1,160});'),
}
SAFE_VALUE = re.compile(r"[A-Za-z0-9#@?._%(), /+\-]{1,160}")


def inventory(root, profile):
    profile = profile_name(profile)
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), 'Expected trusted source directory')
    records, files, skipped = [], [], []
    examined = 0
    def record(path, qualifier, kind, name, value):
        if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,100}|--[A-Za-z0-9_-]{1,100}', name) and SAFE_VALUE.fullmatch(value):
            require(len(records) < 20000, 'Design inventory exceeds record budget')
            records.append(dict(path=path, qualifier=qualifier, kind=kind, name=name, value=value))
    for directory, dirs, names in os.walk(root, followlinks=False):
        folder = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith('.') and not (folder/d).is_symlink())
        for name in sorted(names):
            p = folder/name
            if p.is_symlink() or not p.is_file():
                continue
            relative = p.relative_to(root).as_posix()
            is_xml = p.suffix == '.xml' and folder.name.startswith('values') and folder.parent.name == 'res'
            is_kt = p.suffix == '.kt'
            is_css = p.suffix in ('.css', '.scss')
            if not (is_xml or is_kt or is_css):
                continue
            examined += 1
            require(examined <= MAX_FILES, 'Too many design files; narrow the scope')
            if p.stat().st_size > LIMIT:
                skipped.append({'path': relative, 'reason': 'size limit'})
                continue
            try:
                raw = p.read_bytes()
                require(len(raw) <= LIMIT, 'Source grew beyond size limit')
                source = raw.decode('utf-8')
            except (UnicodeError, OSError):
                skipped.append({'path': relative, 'reason': 'unreadable UTF-8'})
                continue
            before = len(records)
            if is_xml:
                if re.search(r'<!\s*(DOCTYPE|ENTITY)', source, re.I):
                    skipped.append({'path': relative, 'reason': 'DTD/entity not allowed'})
                    continue
                try:
                    tree = ET.fromstring(source)
                except ET.ParseError:
                    skipped.append({'path': relative, 'reason': 'invalid XML'})
                    continue
                if tree.tag != 'resources':
                    continue
                for el in tree:
                    kind = el.tag
                    if kind in ('color', 'dimen', 'style'):
                        key = el.get('name', '')
                        if kind == 'style':
                            for child in el.findall('item'):
                                record(relative, folder.name, 'style-item', key+'.'+child.get('name','').replace(':','.'), (child.text or '').strip())
                        else:
                            record(relative, folder.name, kind, key, (el.text or '').strip())
            else:
                for kind, pattern in PATTERNS.items():
                    if (is_kt and kind == 'css-token') or (is_css and kind != 'css-token'):
                        continue
                    for match in pattern.finditer(source):
                        record(relative, 'source-literal', kind, *match.groups())
            if len(records) > before:
                files.append({'path': relative, 'sha256': digest(raw)})
    return {'status': 'INVENTORY_ONLY', 'profile': profile, 'records': records, 'files': files,
            'skipped': skipped, 'examined': examined,
            'note': 'Static literal candidates only; no resource resolution, inheritance, runtime themes, component hierarchy or design approval inferred.'}


def export(root, destination, profile):
    data = inventory(root, profile)
    d = Path(destination)
    require(not d.resolve().is_relative_to(Path(root).resolve()), 'Evidence directory must be outside inspected source')
    d.mkdir()
    write_new(d/'design-inventory.json', json_text(data))
    def cell(value):
        return html.escape(str(value), quote=True).replace('|', '&#124;').replace(chr(96),'&#96;').replace('\n',' ').replace('\r',' ')
    lines = ['# DESIGN.md - observed design literals', '',
             'Profile: '+data['profile'], '', data['note'], '',
             '| Source | Qualifier | Kind | Token | Literal |', '|---|---|---|---|---|']
    for r in data['records']:
        lines.append('| '+' | '.join(cell(r[k]) for k in ('path','qualifier','kind','name','value'))+' |')
    lines += ['', '## Unverified', 'Actual typography, component behavior, responsive layouts, brand intent and contrast in rendered UI require review. See design-inventory.json for file hashes and skipped inputs.', '']
    write_new(d/'DESIGN.md', '\n'.join(lines))
    return {'status':'INVENTORY_ONLY','profile':data['profile'],'records':len(data['records']),'skipped':len(data['skipped'])}
