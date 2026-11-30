#!/usr/bin/env python3
"""Install one complete skill without overwriting an existing version."""
import argparse, shutil, tempfile, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NAME='android-principal-engineer'

def install(runtime,base):
    base=Path(base).expanduser().absolute()
    routes={'codex':'.agents/skills','claude-code':'.claude/skills','copilot':'.github/skills','portable':'skills'}
    if runtime not in routes or not base.is_dir(): raise ValueError('Expected existing trusted base directory and supported runtime')
    parent=base/routes[runtime]; parent.mkdir(parents=True,exist_ok=True); dest=parent/NAME
    if dest.exists() or dest.is_symlink(): raise ValueError('Destination already exists; back up and remove the older version explicitly')
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        stage=Path(tmp)/NAME
        shutil.copytree(ROOT,stage,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
        dest.mkdir()
        try:
            for child in stage.iterdir(): shutil.move(str(child),str(dest/child.name))
        except BaseException:
            shutil.rmtree(dest); raise
    return dest
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('runtime',choices=('codex','claude-code','copilot','portable')); p.add_argument('--base',type=Path,required=True); a=p.parse_args()
    try: print(install(a.runtime,a.base))
    except (ValueError,OSError) as e: p.exit(1,f'Install blocked: {e}\n')
