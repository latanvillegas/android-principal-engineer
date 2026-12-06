#!/usr/bin/env python3
"""Inspect modular skill inventory and produce a deterministic, advisory route."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ('FAST', 'STANDARD', 'PRODUCTION', 'ENTERPRISE')
ENVIRONMENTS = ('LOCAL', 'GITHUB ACTIONS', 'OTHER CI/CLOUD')


def manifest(root=ROOT):
    root = Path(root)
    data = json.loads((root/'references/multi-skill-manifest.json').read_text(encoding='utf-8'))
    if data['schema_version'] != 1:
        raise ValueError('Unsupported manifest schema')
    entries = data['skills']
    names = [e['name'] for e in entries]
    domains = [e['domain'] for e in entries]
    if (len(names) != 13 or len(set(names)) != 13 or len(set(domains)) != 13
            or any(not re.fullmatch(r'android-[a-z]+(?:-[a-z]+)*', n) for n in names)
            or data['orchestrator'] != 'android-principal-engineer'
            or data['orchestrator'] not in names):
        raise ValueError('Invalid skill inventory')
    for e in entries:
        for field in ('roles', 'references', 'tools'):
            for path in e[field]:
                p = root/path
                if not p.resolve().is_relative_to(root.resolve()) or not p.is_file():
                    raise ValueError(f'Missing or invalid core path: {path}')
    return data


def locate(name, root=ROOT, version=None):
    if version is None:
        version = manifest(root)['target_version']
    """Find instruction text on disk; this does not assert runtime registration."""
    root = Path(root).resolve()
    candidates = [('SOURCE', root/'skills'/name/'SKILL.md')]
    if root.name == name:
        candidates.append(('LOCAL', root/'SKILL.md'))
    candidates.extend((('SIBLING', root.parent/name/'SKILL.md'),
                       ('FALLBACK_GUIDE', root/'references/specialist-guides'/f'{name}.md')))
    for kind, path in candidates:
        if path.is_file() and not path.is_symlink():
            text = path.read_text(encoding='utf-8')
            if text.startswith('---\n') and '\n---\n' in text:
                header = text.split('\n---\n', 1)[0]
                if f'\nname: {name}\n' in header and f'\n  version: "{version}"' in header:
                    return {'instruction_source':kind, 'instruction_path':str(path)}
    return {'instruction_source':'SHARED_ROLE_REFERENCE_ONLY', 'instruction_path':None}


def route(domains, profile='PRODUCTION', environment=None, runner=None, *, changes=False, build=False, root=ROOT):
    """Route explicit task-derived domains, not user-facing selectors. No tools executed."""
    if profile not in PROFILES or (environment is not None and environment not in ENVIRONMENTS):
        raise ValueError('Unsupported profile or environment')
    if environment == 'OTHER CI/CLOUD':
        if not isinstance(runner, str) or not runner.strip() or len(runner) > 200 or any(ord(c) < 32 for c in runner):
            raise ValueError('A named authorized runner is required for OTHER CI/CLOUD')
    elif runner is not None:
        raise ValueError('Runner is only valid for OTHER CI/CLOUD')
    data = manifest(root)
    entries = {e['domain']: e for e in data['skills']}
    selected = set(domains)
    if not selected or not selected <= entries.keys():
        raise ValueError('Unknown or empty task domain selection')
    if changes:
        selected.add('testing')
    if build:
        selected.update(('testing', 'build-release'))
    order = ('orchestration', 'resource-discovery', 'architecture', 'product', 'branding', 'ui-ux', 'development', 'cross-platform', 'data-network', 'security', 'performance', 'testing', 'build-release')
    return {'status':'PLAN_ONLY', 'profile':profile, 'environment':environment, 'runner':runner,
            'skills':[dict(entries[d], **locate(entries[d]['name'], root, data['target_version'])) for d in order if d in selected], 'build_requested_or_required':bool(build),
            'build_environment_required':bool(build and environment is None),
            'note':'Advisory route only. Apply active profile, resolve an authorized environment before build execution, and respect project policy and authorization. Adjust order to real dependencies; no skill, agent, build or publication executed.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('list')
    a = sub.add_parser('route')
    a.add_argument('domains', nargs='+', choices=[e['domain'] for e in manifest()['skills']])
    a.add_argument('--profile', choices=PROFILES, default='PRODUCTION')
    a.add_argument('--environment', choices=ENVIRONMENTS)
    a.add_argument('--runner')
    a.add_argument('--changes', action='store_true')
    a.add_argument('--build', action='store_true', help='Build is already requested or required; does not authorize or execute it')
    args = p.parse_args()
    try:
        result = manifest() if args.command == 'list' else route(args.domains, args.profile, args.environment, args.runner, changes=args.changes, build=args.build)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        p.exit(2, f'Routing blocked: {exc}\n')


if __name__ == '__main__':
    main()
