#!/usr/bin/env python3
"""Sign the sole release APK and stage it only after all verification gates."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signing_security as security

ANDROID = '{http://schemas.android.com/apk/res/android}'


def require_ci(env):
    if env.get('GITHUB_ACTIONS') != 'true' or env.get('CI') != 'true':
        raise ValueError('Release signing is allowed only in GitHub Actions')


def fingerprint(value):
    if not re.fullmatch(r'[0-9a-fA-F]{64}', value):
        raise ValueError('Expected certificate fingerprint must be 64 hexadecimal characters')
    return value.lower()


def choose_apk(directory):
    files = sorted(directory.rglob('*.apk'))
    if len(files) != 1 or files[0].is_symlink() or files[0].name != 'app-release-unsigned.apk':
        raise ValueError('Expected exactly one unsigned release APK from the starter app')
    return files[0]


def check_elf(data, abi):
    """Check ELF identity and PT_LOAD layout; does not establish runtime compatibility."""
    expected = {'arm64-v8a': (2,183), 'armeabi-v7a': (1,40), 'x86': (1,3), 'x86_64': (2,62)}
    if abi not in expected or len(data)<16 or data[:4]!=b'\x7fELF' or data[5:7]!=b'\x01\x01' or data[4]!=expected[abi][0]:
        raise ValueError('Invalid or unsupported Android ELF identity')
    wide=data[4]==2
    fmt='<'+('HHIQQQIHHHHHH' if wide else 'HHIIIIIHHHHHH')
    phfmt='<'+('IIQQQQQQ' if wide else 'IIIIIIII')
    if len(data)<16+struct.calcsize(fmt): raise ValueError('Truncated ELF header')
    h=struct.unpack_from(fmt,data,16)
    if h[0]!=3 or h[1]!=expected[abi][1] or h[2]!=1: raise ValueError('ELF type, ABI or version mismatch')
    off,entry,count=h[4],h[8],h[9]; size=struct.calcsize(phfmt)
    if off<16+struct.calcsize(fmt) or entry!=size or not 0<count<65535 or off+entry*count>len(data): raise ValueError('Invalid ELF program headers')
    loads=0
    page=16384 if wide else 4096
    for i in range(count):
        x=struct.unpack_from(phfmt,data,off+i*entry)
        if x[0]!=1: continue
        foff,vaddr,filesz,memsz,align=(x[2],x[3],x[5],x[6],x[7]) if wide else (x[1],x[2],x[4],x[5],x[7])
        if align<page or align&(align-1) or (foff-vaddr)%align or filesz>memsz or foff+filesz>len(data): raise ValueError('Incompatible ELF LOAD segment')
        loads+=1
    if not loads: raise ValueError('ELF has no LOAD segments')
    return {'machine':h[1],'load_segments':loads,'minimum_alignment':page}


def inspect_zip(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or 'AndroidManifest.xml' not in names or 'classes.dex' not in names:
            raise ValueError('Invalid APK contents')
        if any(n.startswith('/') or '\\' in n or '..' in n.split('/') for n in names):
            raise ValueError('Unsafe APK entry')
        for info in z.infolist():
            if info.filename.lower().endswith('.so'):
                match=re.fullmatch(r'lib/([^/]+)/[^/]+\.so',info.filename)
                if not match or info.file_size>128*1024*1024: raise ValueError('Invalid or oversized native library entry')
                check_elf(z.read(info),match.group(1))
        if z.testzip() is not None:
            raise ValueError('Corrupt APK entry')


def verify_manifest(xml, appid):
    root = ET.fromstring(xml)
    app = root.find('application')
    if root.tag != 'manifest' or root.get('package') != appid or app is None or root.get('split') or root.get(ANDROID+'isFeatureSplit') not in (None,'false','0'):
        raise ValueError('Unexpected APK identity or split manifest')
    for flag in ('debuggable','testOnly'):
        if app.get(ANDROID+flag) not in (None,'false','0'):
            raise ValueError(f'Forbidden manifest flag: {flag}')
    if root.get(ANDROID+'versionCode') is None or root.get(ANDROID+'versionName') is None:
        raise ValueError('Missing version metadata')
    return root.get(ANDROID+'versionCode'), root.get(ANDROID+'versionName')


def verify_cert(output, expected):
    if re.search(r'^Signer #\d+ certificate DN:.*CN=Android Debug(?:,|$)', output, re.M | re.I):
        raise ValueError('Debug signing certificate is forbidden')
    digests = re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})\s*$', output, re.M)
    if len(digests) != 1 or fingerprint(digests[0]) != fingerprint(expected):
        raise ValueError('Unexpected signing certificate or signer count')


def run(*args, capture=False, env=None, quiet=False):
    result = subprocess.run([str(x) for x in args], check=True, text=True, stdout=subprocess.DEVNULL if quiet else subprocess.PIPE if capture else None, stderr=subprocess.DEVNULL if quiet else None, env=env, timeout=180)
    return result.stdout


def executable(path):
    if path.is_file() or os.name != 'nt':
        return path
    for suffix in ('.exe', '.bat'):
        candidate = path.with_suffix(suffix)
        if candidate.is_file():
            return candidate
    return path


def release(a):
    if not getattr(a, 'local', False):
        require_ci(os.environ)
    expected = fingerprint(os.environ.get('EXPECTED_CERT_SHA256',''))
    required = ('ANDROID_KEYSTORE_BASE64','ANDROID_KEYSTORE_PASSWORD','ANDROID_KEY_ALIAS','ANDROID_KEY_PASSWORD')
    if any(not os.environ.get(k) for k in required):
        raise ValueError('Missing release signing secrets')
    source = choose_apk(a.input_dir)
    inspect_zip(source)
    build_tools = getattr(a, 'build_tools', '36.0.0')
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', build_tools):
        raise ValueError('Explicit stable Build Tools version required')
    tools = a.sdk / 'build-tools' / build_tools
    align, signer = executable(tools/'zipalign'), executable(tools/'apksigner')
    analyzer = executable(a.sdk/'cmdline-tools/latest/bin/apkanalyzer')
    if a.output_dir.exists() or a.output_dir.is_symlink():
        raise ValueError('Output directory must not exist')
    clean_env = security.clean_env(os.environ)
    sign_env = dict(clean_env, ANDROID_KEYSTORE_PASSWORD=os.environ['ANDROID_KEYSTORE_PASSWORD'], ANDROID_KEY_PASSWORD=os.environ['ANDROID_KEY_PASSWORD'])
    with security.private_temp() as temp:
        key = temp/'signing-key'; aligned = temp/'aligned.apk'; signed = temp/'app-release.apk'
        security.write_private(key, base64.b64decode(os.environ['ANDROID_KEYSTORE_BASE64'], validate=True))
        run(align,'-P','16','-f','4',source,aligned,env=clean_env)
        run(signer,'sign','--ks',key,'--ks-key-alias',os.environ['ANDROID_KEY_ALIAS'],'--ks-pass','env:ANDROID_KEYSTORE_PASSWORD','--key-pass','env:ANDROID_KEY_PASSWORD','--out',signed,aligned,env=sign_env,quiet=True)
        key.unlink()
        run(align,'-c','-P','16','4',signed,env=clean_env)
        verify_cert(run(signer,'verify','--verbose','--print-certs',signed,capture=True,env=clean_env),expected)
        code, version = verify_manifest(run(analyzer,'manifest','print',signed,capture=True,env=clean_env),a.application_id)
        if not code.isdecimal() or int(code) <= 0:
            raise ValueError('Invalid APK version code')
        inspect_zip(signed)
        digest = hashlib.sha256(signed.read_bytes()).hexdigest()
        a.output_dir.mkdir()
        shutil.copyfile(signed,a.output_dir/'app-release.apk')
        summary = f'Package: {a.application_id}\nVersion: {version} ({code})\nSHA-256: {digest}\nSize: {signed.stat().st_size} bytes\nSigner: {expected}\nCommit: {os.environ.get("GITHUB_SHA", "unknown")}\n'
        print(summary)
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as out:
                out.write('## Verified release APK\n\n```text\n'+summary+'```\n')
                evidence = {'application_id':a.application_id,'version_code':int(code),'version_name':version,'sha256':digest,'size_bytes':signed.stat().st_size,'certificate_sha256':expected,'commit':os.environ.get('GITHUB_SHA','unknown'),'run_url':f"{os.environ.get('GITHUB_SERVER_URL','https://github.com')}/{os.environ.get('GITHUB_REPOSITORY','')}/actions/runs/{os.environ.get('GITHUB_RUN_ID','')}"}
                out.write('## Distribution evidence (copy JSON after successful run)\n\n```json\n'+json.dumps(evidence,indent=2)+'\n```\n')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-dir', type=Path, required=True); p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--sdk', type=Path, required=True); p.add_argument('--application-id', required=True)
    p.add_argument('--local', action='store_true', help='Explicit trusted local signing')
    p.add_argument('--build-tools', default='36.0.0')
    try: release(p.parse_args())
    except (ValueError,OSError,subprocess.SubprocessError,ET.ParseError,zipfile.BadZipFile) as e:
        # Do not echo subprocess arguments, credential values or untrusted output.
        if isinstance(e, subprocess.SubprocessError): p.exit(1,'Release command failed; inspect the trusted CI log.\n')
        p.exit(1,f'Release verification failed: {type(e).__name__}; inspect trusted configuration.\n')

if __name__ == '__main__': main()
