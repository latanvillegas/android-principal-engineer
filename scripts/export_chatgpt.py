#!/usr/bin/env python3
"""Export one ChatGPT Agent Skill with all Android specialist guides and shared core."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import tempfile
import zipfile

import installer
from multi_skill import manifest

ROOT = installer.ROOT
NAME = installer.NAME
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024

def export(output):
    output = Path(output).expanduser().absolute()
    if output.suffix != '.zip' or not output.parent.is_dir() or output.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('Choose a fresh ZIP outside the source tree')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    data = manifest(ROOT)
    version = data['target_version']
    entries = {}
    total = 0
    with tempfile.TemporaryDirectory(prefix='ape-chatgpt-') as tmp:
        skill = Path(tmp)/NAME
        installer.materialize(NAME, skill)
        guide_dir = skill/'references/specialist-guides'
        expected = {e['name'] + '.md' for e in data['skills']}
        if {p.name for p in guide_dir.glob('*.md')} != expected:
            raise ValueError('Incomplete specialist guide inventory')
        profiles = list((skill/'agents').glob('*.md'))
        if len(profiles) != 25:
            raise ValueError('Incomplete specialist profile inventory')
        entry = skill/'SKILL.md'
        original = entry.read_text(encoding='utf-8')
        if f'\n  version: "{version}"' not in original:
            raise ValueError('Inconsistent source metadata')
        # Explain hosted-runtime constraints explicitly without dropping the shared contract.
        entry.write_text(original + '\n## ChatGPT hosted runtime\n'
                         'This ZIP registers one Agent Skill, not thirteen separately installed skills. '
                         'Use the bundled specialist guides and role profiles when relevant, not imaginary installed tools. '
                         'Read references/specialist-guides/NAME.md for the selected domain. '
                         'Only execute scripts with actual available authorized tools and an appropriate environment. '
                         'No local Android SDK, shell, MCP server, network access, or independent subagent is implied. '
                         'If a capability is unavailable, use an authorized alternative or report the blocker; never claim unperformed execution.\n',
                         encoding='utf-8')
        for p in sorted(skill.rglob('*')):
            if p.is_symlink():
                raise ValueError('Symlink in package')
            if p.is_dir():
                continue
            if not p.is_file() or not p.resolve().is_relative_to(skill.resolve()):
                raise ValueError('Unsafe package file')
            rel = PurePosixPath(NAME, p.relative_to(skill).as_posix())
            if any(part in ('', '.', '..', '__pycache__', '.git') for part in rel.parts) or p.suffix == '.pyc':
                raise ValueError('Unexpected package path')
            if p.stat().st_size > MAX_FILE:
                raise ValueError('Package file exceeds size budget')
            raw = p.read_bytes()
            total += len(raw)
            if total > MAX_TOTAL:
                raise ValueError('Package exceeds uncompressed size budget')
            entries[str(rel)] = raw
    if [n for n in entries if PurePosixPath(n).name.casefold() == 'skill.md'] != [NAME+'/SKILL.md']:
        raise ValueError('Expected exactly one discoverable SKILL.md')
    created = False
    try:
        with output.open('xb') as handle:
            created = True
            with zipfile.ZipFile(handle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
                for name, raw in sorted(entries.items()):
                    info = zipfile.ZipInfo(name,(1980,1,1,0,0,0))
                    info.create_system = 3
                    info.external_attr = (stat.S_IFREG | 0o644) << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info,raw)
        with zipfile.ZipFile(output) as z:
            if z.testzip() is not None or z.namelist() != sorted(entries):
                raise ValueError('Archive verification failed')
            for name, raw in entries.items():
                if z.read(name) != raw:
                    raise ValueError('Archive content mismatch')
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
    except BaseException:
        if created:
            output.unlink(missing_ok=True)
        raise
    return {'status':'PACKAGED','output':str(output),'source_version':version,
            'registered_skills':1,'specialist_guides':len(expected),'profiles':len(profiles),
            'files':len(entries),'sha256':digest,
            'note':'Archive structure verified; ChatGPT upload and hosted capabilities require separate verification.'}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(export(args.output),indent=2))
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as exc:
        parser.exit(1,f'Export blocked: {exc}\n')

if __name__ == '__main__':
    main()
