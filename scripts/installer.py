#!/usr/bin/env python3
"""Install independent Android skills from the source tree; never overwrite."""
import argparse
import shutil
import tempfile
from pathlib import Path
from multi_skill import manifest

ROOT = Path(__file__).resolve().parents[1]
NAME = 'android-principal-engineer'
ROUTES = {'codex': '.agents/skills', 'claude-code': '.claude/skills', 'copilot': '.github/skills', 'portable': 'skills'}
CORE_DIRS = ('agents', 'engines', 'policies', 'prompts', 'references', 'scripts', 'templates', 'adapters', 'docs', 'benchmarks', 'evals')
CORE_FILES = ('AGENTS.md', 'SOURCES.md', 'SECURITY.md', 'CHANGELOG.md', 'README.md')
# Static inputs of toolchain_contract.py; not active workflows in an installed skill.
TOOLCHAIN_WORKFLOWS = ('.github/workflows/live-validation.yml',
                       '.github/workflows/portable-runtime-validation.yml')
IGNORE = shutil.ignore_patterns('__pycache__', '*.pyc', '.git')


def copy_checked(src, dest):
    if src.is_symlink():
        raise ValueError(f'Symlink in source payload: {src}')
    if src.is_dir():
        for item in src.rglob('*'):
            if item.is_symlink():
                raise ValueError(f'Symlink in source payload: {item}')
        shutil.copytree(src, dest, ignore=IGNORE)
    else:
        shutil.copy2(src, dest)


def materialize(name, dest):
    """Build one self-contained package from canonical common files and a skill entry."""
    source = ROOT/'skills'/name/'SKILL.md'
    if not source.is_file():
        raise ValueError('Run installer from the complete v7 source repository, not an installed skill')
    dest.mkdir()
    copy_checked(source, dest/'SKILL.md')
    for rel in CORE_DIRS + CORE_FILES:
        copy_checked(ROOT/rel, dest/rel)
    for rel in TOOLCHAIN_WORKFLOWS:
        (dest/rel).parent.mkdir(parents=True, exist_ok=True)
        copy_checked(ROOT/rel, dest/rel)
    # Shared legacy contract stays a reference, never a second discoverable SKILL.md.
    copy_checked(ROOT/'SKILL.md', dest/'LEGACY-CONTRACT.md')
    guides = dest/'references/specialist-guides'
    guides.mkdir()
    for entry in manifest(ROOT)['skills']:
        other = entry['name']
        copy_checked(ROOT/'skills'/other/'SKILL.md', guides/f'{other}.md')
    # Avoid stale repository instructions referencing legacy SKILL.md as sole entry point.
    (dest/'AGENTS.md').write_text('# Installed Android skill\n\nUse this directory’s SKILL.md and policies/multi-skill-contract.md. Follow policies/git-branch-policy.md: dev is the sole default working branch; recommend promotion only and never change main without explicit authorization. Preserve all shared profile, environment, authorization, release and evidence controls. Read only relevant specialist references. LEGACY-CONTRACT.md is the legacy fallback, not a separate skill.\n', encoding='utf-8')
    # Retain the source's licensing and attribution files without altering their bytes.
    for path in sorted({p for pattern in ('LICENSE*', 'NOTICE*', 'COPYING*') for p in ROOT.glob(pattern)}):
        if path.is_file():
            copy_checked(path, dest/path.name)


def install_many(runtime, base, names=None, *, legacy=False):
    base = Path(base).expanduser().absolute()
    if runtime not in ROUTES or not base.is_dir():
        raise ValueError('Expected existing trusted base directory and supported runtime')
    base = base.resolve()
    parent = base
    for segment in Path(ROUTES[runtime]).parts:
        parent = parent/segment
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError(f'Unsafe installation directory: {parent}')
    if parent.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('Install outside the source repository')
    source_available = (ROOT/'skills'/NAME/'SKILL.md').is_file()
    if not source_available:
        versions = manifest(ROOT)
        header = (ROOT/'SKILL.md').read_text(encoding='utf-8').split('\n---\n', 1)[0]
        supported = (versions['released_baseline'], versions['target_version'])
        if (ROOT/'LEGACY-CONTRACT.md').exists() or names is not None or not any(f'\n  version: "{v}"' in header for v in supported):
            raise ValueError('Installer requires the complete source repository')
        # An installed monolithic copy retains the historical reinstall behavior.
        legacy = True
    if legacy and names is not None:
        raise ValueError('--legacy and --skill are mutually exclusive')
    allowed = [e['name'] for e in manifest(ROOT)['skills']]
    selected = [NAME] if legacy else list(names) if names is not None else allowed
    if not selected or len(set(selected)) != len(selected) or not set(selected) <= set(allowed):
        raise ValueError('Unknown or duplicate skill name')
    targets = [parent/name for name in selected]
    for dest in targets:
        if dest.exists() or dest.is_symlink():
            raise ValueError(f'Destination already exists: {dest}; back up and remove explicitly')
    parent.mkdir(parents=True, exist_ok=True)
    created = []
    with tempfile.TemporaryDirectory(prefix='.ape-stage-', dir=parent) as tmp:
        stage = Path(tmp)
        for name in selected:
            if legacy:
                dest = stage/name
                dest.mkdir()
                for child in ROOT.iterdir():
                    if child.name not in ('skills', '.git', '__pycache__'):
                        copy_checked(child, dest/child.name)
                (dest/'tests/test_multi_skill.py').unlink(missing_ok=True)  # module-only tests require source manifests
            else:
                materialize(name, stage/name)
        try:
            for dest in targets:
                dest.mkdir()  # exclusive reservation; never overwrite a pre-existing directory
                created.append(dest)
                for child in (stage/dest.name).iterdir():
                    shutil.move(str(child), str(dest/child.name))
        except BaseException:
            for dest in reversed(created):
                shutil.rmtree(dest)
            raise
    return targets


def install(runtime, base):
    """Keep the previous Python return type; default installation now includes all modules."""
    return install_many(runtime, base)[0]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('runtime', choices=ROUTES)
    p.add_argument('--base', type=Path, required=True)
    p.add_argument('--skill', action='append', help='Install only named skill; repeat to select several')
    p.add_argument('--legacy', action='store_true', help='Install only the legacy monolithic entry point')
    a = p.parse_args()
    try:
        for dest in install_many(a.runtime, a.base, a.skill, legacy=a.legacy):
            print(dest)
    except (ValueError, OSError) as e:
        p.exit(1, f'Install blocked: {e}\n')
