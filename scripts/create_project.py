#!/usr/bin/env python3
"""Generate a new release-first project; generation itself does not compile or access the network."""
import argparse
from pathlib import Path
import re
import shutil
import tempfile
import sys
from html import escape

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
KEYWORDS = set("abstract assert boolean break byte case catch char class const continue default do double else enum extends final finally float for goto if implements import instanceof int interface long native new package private protected public return short static strictfp super switch synchronized this throw throws transient try void volatile while true false null as fun in is object typealias val var when by constructor delegate dynamic field file get init param property receiver set setparam where".split())

def validate_id(value):
    parts = value.split('.')
    if len(parts) < 2 or any(not re.fullmatch(r'[a-z][a-z0-9_]*', x) or x in KEYWORDS for x in parts):
        raise ValueError('Application ID must contain at least two lowercase, non-keyword identifier segments')
    return value

def validate_name(value):
    if not value or len(value) > 80 or not value.strip() or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF or c in '\ufffe\uffff' for c in value):
        raise ValueError('Application name must be 1–80 printable characters')
    return value

def generate(output, name, appid, ui="native", *, design_brief=None):
    if ui not in ("native", "compose"): raise ValueError("Unsupported starter UI")
    validate_id(appid); validate_name(name)
    output = Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if not output.parent.is_dir():
        raise ValueError('Output parent must already exist')
    template = ROOT / 'templates/native-kotlin'
    # Android resource strings need escaping in addition to XML escaping.
    android_name = escape(name.replace('\\', '\\\\').replace('"', '\\"').replace("'", "\\'"), quote=False)
    # The quoted resource preserves whitespace and treats @/? as literal text.
    android_name = '"' + android_name + '"'
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / 'project'
        for src in sorted(template.rglob('*')):
            if not src.is_file() or "__pycache__" in src.parts or src.suffix == ".pyc":
                continue
            rel = str(src.relative_to(template)).replace('__PACKAGE_PATH__', appid.replace('.', '/'))
            dest = stage / rel; dest.parent.mkdir(parents=True, exist_ok=True)
            data = src.read_text(encoding='utf-8').replace('__APP_ID__', appid).replace('__APP_NAME_XML__', android_name)
            dest.write_text(data, encoding='utf-8')
        if ui == 'compose':
            overlay = ROOT / 'templates/jetpack-compose'
            for src in sorted(overlay.rglob('*')):
                if not src.is_file() or "__pycache__" in src.parts or src.suffix == ".pyc": continue
                rel = str(src.relative_to(overlay)).replace('__PACKAGE_PATH__', appid.replace('.', '/'))
                dest = stage / rel; dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(src.read_text(encoding='utf-8').replace('__APP_ID__', appid), encoding='utf-8')
        if design_brief is not None:
            from engines import creative_project
            creative_project.materialize(stage, appid, ui, design_brief)
        # Reserve the destination without overwriting an existing directory.
        output.mkdir()
        try:
            for child in stage.iterdir():
                shutil.move(str(child), str(output / child.name))
        except BaseException:
            shutil.rmtree(output)
            raise
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True); p.add_argument('--app-name', required=True); p.add_argument('--application-id', required=True)
    p.add_argument('--ui', choices=('native','compose'), default='native')
    p.add_argument('--design-brief', type=Path, help='Authored creative palette, launcher and layout JSON for a fresh project')
    a=p.parse_args()
    try:
        spec=None
        if a.design_brief is not None:
            from engines.common import read_json
            spec=read_json(a.design_brief)
            if not isinstance(spec,dict): raise ValueError('Expected design brief object')
        print(generate(a.output,a.app_name,a.application_id,a.ui,design_brief=spec))
    except (ValueError,OSError) as e: p.exit(2, f'Error: {e}\n')
if __name__ == '__main__': main()
