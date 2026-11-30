#!/usr/bin/env python3
"""Offline distribution preflight. No signing, building, network or publishing."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(obj, key):
    value = obj.get(key)
    require(isinstance(value, str) and bool(value.strip()), f'Missing {key}')
    return value.strip()


def hex_value(obj, key, length):
    value = text(obj, key).lower()
    require(re.fullmatch(f'[0-9a-f]{{{length}}}', value), f'Invalid {key}')
    return value


def https(obj, key):
    value = text(obj, key)
    parsed = urlsplit(value)
    require(parsed.scheme == 'https' and bool(parsed.hostname) and not parsed.username and not parsed.password, f'Invalid {key} HTTPS URL')
    return value


def png_header(root, name):
    require(isinstance(name, str) and bool(name), 'Invalid image path')
    rel = Path(name)
    require(not rel.is_absolute() and '..' not in rel.parts, 'Image must be inside listing directory')
    path = root / rel
    require(path.resolve().is_relative_to(root.resolve()) and path.is_file(), 'Missing or unsafe image')
    require(path.stat().st_size<=32*1024*1024, 'Image exceeds internal size limit')
    try:
        from PIL import Image
        with Image.open(path) as image:
            require(image.format=='PNG', 'Expected PNG image')
            width,height=image.size
            require(0<width<=8192 and 0<height<=8192 and width*height<=32_000_000,'Invalid PNG dimensions')
            image.verify()
        with Image.open(path) as image: image.load()
    except ImportError as e: raise ValueError('Install Pillow in the local tooling environment for image verification') from e
    except (OSError,SyntaxError) as e: raise ValueError('Invalid PNG data') from e
    return width, height


def validate(listing, evidence, apk, root):
    require(isinstance(listing, dict) and isinstance(evidence, dict), 'Expected JSON objects')
    require(apk.name == 'app-release.apk' and apk.is_file() and not apk.is_symlink(), 'Expected verified app-release.apk')
    package = text(evidence, 'application_id')
    require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+', package), 'Invalid application ID')
    require(text(listing,'application_id') == package, 'Application ID mismatch')
    digest = hex_value(evidence, 'sha256', 64)
    cert = hex_value(evidence, 'certificate_sha256', 64)
    hex_value(evidence, 'commit', 40)
    run_url = https(evidence, 'run_url')
    require(re.fullmatch(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/actions/runs/[0-9]+', run_url), 'Expected GitHub Actions run URL')
    code = evidence.get('version_code')
    require(type(code) is int and code > 0, 'Invalid version code')
    text(evidence,'version_name')
    require(type(evidence.get('size_bytes')) is int and evidence['size_bytes'] == apk.stat().st_size, 'APK size mismatch')
    with apk.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    require(actual == digest, 'APK hash mismatch')
    for key in ('name','summary','description','release_notes','support'):
        text(listing,key)
    for key in ('website','privacy_policy'):
        https(listing,key)
    for key in ('distribution_rights_reviewed','privacy_reviewed','content_rating_reviewed','device_test_reviewed','developer_verification_reviewed'):
        require(listing.get(key) is True, f'Pending human review: {key}')
    require('previous_release' in listing, 'Declare first release or supply previous release evidence')
    previous=listing['previous_release']
    if previous is not None:
        require(isinstance(previous,dict),'Invalid previous release')
        require(text(previous,'application_id') == package,'Previous application ID mismatch')
        require(hex_value(previous,'certificate_sha256',64) == cert,'Previous signer mismatch; review any authorized rotation separately')
        require(type(previous.get('version_code')) is int and 0 < previous['version_code'] < code,'Version code must increase')
    icon=png_header(root,listing.get('icon'))
    require(icon == (512,512),'Internal listing baseline requires 512x512 PNG icon')
    screens=listing.get('screenshots')
    require(isinstance(screens,list) and len(screens)>0,'At least one real screenshot is required by the internal baseline')
    for name in screens: png_header(root,name)
    return {'status':'LOCAL_PREFLIGHT_PASSED','application_id':package,'version_code':code,'sha256':digest,'run_url':run_url,'limitations':['Evidence and review declarations are supplied by the operator; authenticate them against the successful CI run.','PNG decoded and structurally checked; review image contents and store-specific requirements.','No store approval, publication, signature re-verification or device testing is performed by this tool.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--listing',type=Path,required=True); parser.add_argument('--evidence',type=Path,required=True); parser.add_argument('--apk',type=Path,required=True)
    args=parser.parse_args()
    try:
        result=validate(json.loads(args.listing.read_text()),json.loads(args.evidence.read_text()),args.apk,args.listing.parent)
        print(json.dumps(result,indent=2))
    except (ValueError,OSError,TypeError) as e:
        parser.exit(1,f'Preflight failed: {e}\n')

if __name__=='__main__': main()
