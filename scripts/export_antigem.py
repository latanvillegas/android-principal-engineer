#!/usr/bin/env python3
"""Export a skills-only AntiGem plugin using its documented Markdown layout."""
import argparse
import json
from pathlib import Path
import stat
import zipfile
from multi_skill import manifest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ID = 'android-principal-engineer'
MAX_FILE = 512 * 1024
MAX_TOTAL = 64 * 1024 * 1024


def export(output, root=ROOT):
    root = Path(root).resolve()
    output = Path(output).expanduser().absolute()
    if output.suffix != '.zip' or not output.parent.is_dir() or output.resolve().is_relative_to(root):
        raise ValueError('Choose a fresh ZIP outside the complete source tree')
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    data = manifest(root)
    version = data['target_version']
    # AntiGem version is displayed as metadata; draft identifier is kept in the guides.
    plugin_version = version.removesuffix('-draft')
    entries = {}
    total = 0
    def put(path, raw):
        nonlocal total
        if not isinstance(raw, bytes) or len(raw) > MAX_FILE or path in entries:
            raise ValueError(f'Invalid or oversized plugin entry: {path}')
        total += len(raw)
        if total > MAX_TOTAL:
            raise ValueError('Plugin exceeds uncompressed size budget')
        entries[path] = raw

    def read(relative):
        path = root/relative
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError(f'Unsafe plugin source: {relative}')
        if path.stat().st_size > MAX_FILE:
            raise ValueError(f'Plugin source exceeds text limit: {relative}')
        text = path.read_text(encoding='utf-8')
        return text.encode('utf-8')

    put('manifest.json', (json.dumps({
        'manifest_version': 3, 'id': PLUGIN_ID, 'name': 'Android Principal Engineer',
        'version': plugin_version, 'description': '13 Android engineering skills; no worker or additional permissions.'
    }, indent=2)+'\n').encode())
    # Root licensing notices are data only, not discoverable skills or runtime code.
    for relative in ('LICENSE', 'NOTICE'):
        put(relative, read(relative))
    shared = []
    for directory in ('policies', 'references', 'agents'):
        for path in sorted((root/directory).rglob('*.md')):
            shared.append(path.relative_to(root).as_posix())
    for entry in data['skills']:
        name = entry['name']
        module = f'skills/{name}/SKILL.md'
        canonical = read(module)
        desc = entry['description']
        guide = (
            '---\nname: '+name+'\ndescription: '+json.dumps(desc, ensure_ascii=False)+'\n---\n'
            '# '+name+'\n\n'
            'Source snapshot: '+version+'. Start immediately with PRODUCTION by default; no build environment selector for non-build tasks.\n\n'
            'This is the native AntiGem Markdown adapter. Read the canonical module using the plugin get_skill_file tool with name '+name+' and file module.md. '
            'Read policies/multi-skill-contract.md first using the same tool; the detail directory contains the shared Markdown policies, references and roles. '
            'When canonical instructions refer to CORE, resolve Markdown via get_skill_file using its relative path. '
            'Do not treat this plugin as a Python checkout: scripts, templates and JSON are not executed or embedded here. '
            'Use the existing authorized terminal and complete reviewed repository for CLI commands and project generation. '
            'Never download or install tooling just to satisfy a guide; continue with available capabilities or report the blocker. '
            'No worker, automatic shell execution, network permissions, additional MCP action or build authorization is granted by this plugin.\n'
        )
        put(f'skills/{name}.md', guide.encode())
        put(f'skills/{name}/module.md', canonical)
        for rel in shared:
            put(f'skills/{name}/{rel}', read(rel))
    created = False
    try:
        with output.open('xb') as handle:
            created = True
            with zipfile.ZipFile(handle, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for path, raw in sorted(entries.items()):
                    info = zipfile.ZipInfo(path, (1980,1,1,0,0,0))
                    info.create_system = 3
                    info.external_attr = (stat.S_IFREG | 0o644) << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, raw)
        with zipfile.ZipFile(output) as z:
            if z.testzip() is not None or set(z.namelist()) != set(entries):
                raise ValueError('AntiGem archive verification failed')
    except BaseException:
        if created:
            output.unlink(missing_ok=True)
        raise
    return {'status':'PACKAGED', 'output':str(output), 'source_version':version,
            'skills':len(data['skills']), 'files':len(entries),
            'note':'Verified archive structure only. Import in AntiGem and verify get_skills/get_skill/get_skill_file separately.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(export(args.output), indent=2))
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(1, f'Export blocked: {error}\n')

if __name__ == '__main__':
    main()
