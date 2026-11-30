"""Shared offline validation and safe output helpers."""
import json, hashlib, math, re
from pathlib import Path

def require(ok, message):
    if not ok: raise ValueError(message)

def read_json(path):
    path=Path(path)
    require(path.is_file() and path.stat().st_size <= 8*1024*1024, 'Invalid or oversized JSON input')
    return json.loads(path.read_text(encoding='utf-8'))

def write_new(path, data):
    path=Path(path)
    with path.open('x', encoding='utf-8') as f: f.write(data)

def json_text(data):
    return json.dumps(data, ensure_ascii=True, indent=2, allow_nan=False)+'\n'

def digest(data): return hashlib.sha256(data).hexdigest()

def number(value, low=0, high=1e12):
    require(type(value) in (int,float) and math.isfinite(value) and low<=value<=high,'Invalid numeric value')
    return value

def identifier(s):
    require(isinstance(s,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}',s),'Invalid identifier')
    return s
