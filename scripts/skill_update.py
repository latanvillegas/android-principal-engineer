#!/usr/bin/env python3
"""Explicit offline update of installed modular skills with retained backups."""
import argparse
import json
import re
import tempfile
from pathlib import Path

import installer
from multi_skill import manifest

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-draft)?')


def version_key(value):
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError('Unsupported skill version')
    return (*map(int, match.groups()[:3]), 0 if match.group(4) else 1)


def checked_dir(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError(f'Unsafe directory: {path}')
    return path


def read_identity(path, name):
    checked_dir(path)
    for rel in ('SKILL.md', 'LEGACY-CONTRACT.md', 'references/multi-skill-manifest.json'):
        item = path/rel
        if item.is_symlink() or not item.is_file() or not item.resolve().is_relative_to(path.resolve()):
            raise ValueError(f'Not a recognized modular installation: {path}')
    header = (path/'SKILL.md').read_text(encoding='utf-8').split('\n---\n', 1)[0]
    versions = re.findall(r'^  version: "([^"]+)"$', header, re.MULTILINE)
    if not header.startswith('---\n') or re.findall(r'^name: ([^\n]+)$', header, re.MULTILINE) != [name] or len(versions) != 1:
        raise ValueError(f'Skill identity mismatch: {path}')
    data = manifest(path)
    if versions[0] != data['target_version'] or name not in {e['name'] for e in data['skills']}:
        raise ValueError(f'Installed manifest version mismatch: {path}')
    version_key(versions[0])
    return versions[0]


def move_new(source, target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(f'Destination already exists: {target}')
    source.rename(target)


def update(runtime, base, *, root=ROOT, repair_candidate=False):
    """Update only recognized installed modules. Leave missing and unrelated skills alone."""
    root = Path(root).resolve()
    base = Path(base).expanduser().absolute()
    if runtime not in installer.ROUTES or not base.is_dir() or base.is_symlink():
        raise ValueError('Expected existing trusted base and supported runtime')
    base = base.resolve()
    parent = base
    for segment in Path(installer.ROUTES[runtime]).parts:
        parent = checked_dir(parent/segment)
    if parent.resolve().is_relative_to(root) or not parent.is_dir():
        raise ValueError('Expected existing installation outside the source checkout')
    data = manifest(root)
    target_version = data['target_version']
    if repair_candidate and version_key(target_version) <= version_key(data['released_baseline']):
        raise ValueError('Same-version repair is restricted to unreleased candidates')
    names = [e['name'] for e in data['skills']]
    for name in names:
        source = root/'skills'/name/'SKILL.md'
        if not source.is_file() or source.is_symlink():
            raise ValueError('Use the complete reviewed source checkout')
    lock = checked_dir(base/f'.ape-update-lock-{runtime}')
    lock.mkdir()  # exclusive; stale lock requires manual investigation
    try:
        selected = {}
        for name in names:
            dest = checked_dir(parent/name)
            if not dest.exists():
                continue
            current = read_identity(dest, name)
            if version_key(current) > version_key(target_version) or (current == target_version and not repair_candidate):
                raise ValueError(f'Refusing same-version update or downgrade: {name} ({current})')
            selected[name] = current
        if not selected:
            raise ValueError('No recognized installed modules; use installer.py for a fresh installation')
        backups = checked_dir(base/'.ape-backups')
        backups.mkdir(exist_ok=True)
        if backups.resolve().is_relative_to(parent.resolve()) or backups.resolve().is_relative_to(root):
            raise ValueError('Backups must be outside the discovery and source directories')
        backup = Path(tempfile.mkdtemp(prefix=f'{runtime}-', dir=backups))
        previous = backup/'previous'
        staged = backup/'staged'
        failed = backup/'failed-new'
        for directory in (previous, staged, failed):
            directory.mkdir()
        plan = {'runtime': runtime, 'destination': str(parent), 'target_version': target_version,
                'previous_versions': selected, 'repair_candidate': repair_candidate, 'status': 'PREPARING'}
        journal = backup/'update.json'
        def record(status):
            plan['status'] = status
            temp = backup/'update.tmp'
            temp.write_text(json.dumps(plan, indent=2)+'\n', encoding='utf-8')
            temp.replace(journal)
        record('PREPARING')
        # Materialize all modules before moving any installed file.
        for name in selected:
            installer.materialize(name, staged/name)
            if read_identity(staged/name, name) != target_version:
                raise ValueError(f'Staged version mismatch: {name}')
        record('SWAPPING')
        moved = []
        installed = []
        try:
            for name, old_version in selected.items():
                dest = parent/name
                if read_identity(dest, name) != old_version:
                    raise ValueError(f'Installation changed during preparation: {name}')
                move_new(dest, previous/name)
                moved.append(name)
                move_new(staged/name, dest)
                installed.append(name)
            record('UPDATED')
        except BaseException:
            try:
                for name in reversed(installed):
                    move_new(parent/name, failed/name)
                for name in reversed(moved):
                    move_new(previous/name, parent/name)
                record('ROLLED_BACK')
            except BaseException as recovery_error:
                record('RECOVERY_REQUIRED')
                raise RuntimeError(f'Automatic rollback incomplete; preserve {backup}') from recovery_error
            raise
        return {'status': 'UPDATED', 'version': target_version, 'updated': list(selected),
                'backup': str(backup), 'note': 'Prior directories and local edits retained; restart/reload the agent and verify discovery. No external downloads or runtime activation.'}
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime', choices=installer.ROUTES)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--repair-candidate', action='store_true',
                        help='Explicitly replace an unreleased same-version candidate, preserving backups')
    args = parser.parse_args()
    try:
        print(json.dumps(update(args.runtime, args.base, repair_candidate=args.repair_candidate), indent=2))
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.exit(1, f'Update blocked: {error}\n')

if __name__ == '__main__':
    main()
