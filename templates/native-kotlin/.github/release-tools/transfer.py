#!/usr/bin/env python3
"""Encrypted handoff between isolated build and signing identities; never execute the payload."""
import argparse, hashlib, os, re, subprocess, tempfile
from pathlib import Path
MAX=1024**3

def digest(path):
    if path.is_symlink() or not path.is_file() or not 0<path.stat().st_size<=MAX+65536:
        raise ValueError('Invalid transfer file')
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def call(*args):
    subprocess.run(['openssl',*map(str,args)],check=True,timeout=120,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def encrypt(source, cert, dest):
    sha=digest(source)
    if dest.exists() or dest.is_symlink(): raise ValueError('Transfer destination exists')
    call('cms','-encrypt','-binary','-aes-256-gcm','-in',source,'-outform','DER','-out',dest,cert)
    return sha

def decrypt(source, cert, private_key, dest, expected):
    digest(source)
    if not re.fullmatch('[a-f0-9]{64}',expected) or dest.exists() or dest.is_symlink(): raise ValueError('Invalid transfer identity or destination')
    with tempfile.TemporaryDirectory(dir=dest.parent) as t:
        p=Path(t)/'decoded'
        call('cms','-decrypt','-binary','-inform','DER','-in',source,'-recip',cert,'-inkey',private_key,'-out',p)
        if digest(p)!=expected: raise ValueError('Transfer digest mismatch')
        os.replace(p,dest)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mode',choices=('encrypt','decrypt')); p.add_argument('source',type=Path); p.add_argument('cert',type=Path); p.add_argument('dest',type=Path); p.add_argument('--sha256'); p.add_argument('--portable', action='store_true', help='Explicit trusted non-GitHub isolated handoff'); a=p.parse_args()
    try:
        if not a.portable and (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('CI')!='true'): raise ValueError('Explicit portable mode required outside GitHub Actions')
        if a.mode=='encrypt': print(encrypt(a.source,a.cert,a.dest))
        else:
            key=os.environ.pop('TRANSPORT_PRIVATE_KEY','')
            if not key: raise ValueError('Missing transport private key')
            with tempfile.TemporaryDirectory() as t:
                k=Path(t)/'key.pem'; fd=os.open(k,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,'w') as f: f.write(key)
                decrypt(a.source,a.cert,k,a.dest,a.sha256 or '')
    except (ValueError,OSError,subprocess.SubprocessError): p.exit(1,'Encrypted transfer failed; inspect configuration without exposing secrets.\n')
if __name__=='__main__': main()
