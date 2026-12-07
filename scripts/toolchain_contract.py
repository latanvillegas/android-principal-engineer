#!/usr/bin/env python3
"""Fail closed if checked-in, self-contained starter pins drift from the canonical manifest."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def verify(root=ROOT):
    root = Path(root)
    pins = json.loads((root/'references/starter-toolchain.json').read_text(encoding='utf-8'))
    expected = {'schema','gradle','kotlin','agp','jdk','compile_sdk','target_sdk','min_sdk','build_tools','compose_bom','activity_compose','junit','gradle_wrapper_sha256','gradle_bin_sha256'}
    if set(pins) != expected or pins['schema'] != 1:
        raise ValueError('Invalid starter toolchain manifest')
    for key in ('gradle','kotlin','agp','build_tools','compose_bom','activity_compose','junit'):
        if not isinstance(pins[key], str) or not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', pins[key]):
            raise ValueError('Non-stable starter pin: '+key)
    for key in ('jdk','compile_sdk','target_sdk','min_sdk'):
        if type(pins[key]) is not int or pins[key] < 1:
            raise ValueError('Invalid numeric starter pin: '+key)
    for key in ('gradle_wrapper_sha256','gradle_bin_sha256'):
        if not re.fullmatch(r'[0-9a-f]{64}',pins[key]):
            raise ValueError('Invalid checksum: '+key)
    def text(path):
        return (root/path).read_text(encoding='utf-8')
    def matches(path, pattern, expected_values):
        if re.findall(pattern,text(path),re.MULTILINE) != expected_values:
            raise ValueError('Starter toolchain drift: '+path+' '+pattern)
    for ui in ('native-kotlin','jetpack-compose'):
        base='templates/'+ui+'/'
        path=base+'build.gradle.kts'
        matches(path,r'kotlin-gradle-plugin:([^"]+)"',[pins['kotlin']])
        matches(path,r'id\("com\.android\.application"\) version "([^"]+)"',[pins['agp']])
        if ui=='jetpack-compose':
            matches(path,r'id\("org\.jetbrains\.kotlin\.plugin\.compose"\) version "([^"]+)"',[pins['kotlin']])
        app=base+'app/build.gradle.kts'
        for name,key in (('compileSdk','compile_sdk'),('targetSdk','target_sdk'),('minSdk','min_sdk')):
            matches(app,r'\b'+name+r'\s*=\s*(\d+)',[str(pins[key])])
        matches(app,r'buildToolsVersion\s*=\s*"([^"]+)"',[pins['build_tools']])
        matches(app,r'JavaVersion\.VERSION_(\d+)',[str(pins['jdk'])]*2)
        matches(app,r'junit:junit:([^"]+)"',[pins['junit']])
        if ui=='jetpack-compose':
            matches(app,r'androidx\.compose:compose-bom:([^"]+)"',[pins['compose_bom']])
            matches(app,r'androidx\.activity:activity-compose:([^"]+)"',[pins['activity_compose']])
    native='templates/native-kotlin/'
    matches(native+'build_android.py',r"^GRADLE_VERSION = '([^']+)'",[pins['gradle']])
    for name in ('android-branch-test.yml','android-build.yml','android-release.yml'):
        path=native+'.github/workflows/'+name
        matches(path,r"gradle-version: '([^']+)'",[pins['gradle']])
    matches('.github/workflows/live-validation.yml',r"gradle-version: '([^']+)'",[pins['gradle']]*2)
    matches('.github/workflows/portable-runtime-validation.yml',r"gradle-version: '([^']+)'",[pins['gradle']])
    wrapper='scripts/check_wrapper.py'
    if text(wrapper)!=text(native+'.github/release-tools/check_wrapper.py'):
        raise ValueError('Wrapper verifier copies differ')
    expected_pin=repr(pins['gradle'])+': ('+repr(pins['gradle_wrapper_sha256'])+', '+repr(pins['gradle_bin_sha256'])+')'
    if expected_pin not in text(wrapper):
        raise ValueError('Current wrapper hashes missing')
    return pins

if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
