#!/usr/bin/env python3
"""Drive the generated release APK through real ADB UI events on a disposable emulator."""
import argparse
import re
import subprocess
import time
from pathlib import Path
import xml.etree.ElementTree as ET

PACKAGE = 'org.example.ape.portable.smoke'
ACTIVITY = PACKAGE + '/.MainActivity'
SERIAL = 'emulator-5554'


def adb(*args, timeout=30):
    return subprocess.check_output(['adb', '-s', SERIAL, *args], timeout=timeout, text=True, stderr=subprocess.STDOUT).strip()


def wait_for_boot():
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        try:
            if adb('shell', 'getprop', 'sys.boot_completed', timeout=5) == '1':
                print('EMULATOR_BOOTED', adb('shell', 'getprop', 'ro.build.version.sdk'), flush=True)
                return
        except (subprocess.SubprocessError, OSError):
            pass
        time.sleep(3)
    raise RuntimeError('Real emulator did not complete boot within 240 seconds')


def ui():
    adb('shell', 'uiautomator', 'dump', '/sdcard/ape-window.xml', timeout=35)
    xml = adb('shell', 'cat', '/sdcard/ape-window.xml')
    root = ET.fromstring(xml)
    return [n for n in root.iter('node') if n.get('package') == PACKAGE]


def labels():
    return {v for n in ui() for v in (n.get('text'), n.get('content-desc')) if v}


def expect_count(value):
    expected = {f'Count: {value}', f'Contador: {value}'}
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        if expected & labels():
            print('UI_COUNT_VERIFIED', value, flush=True)
            return
        time.sleep(1)
    raise RuntimeError('Expected visible counter value not found: '+str(value))


def tap(names):
    for n in ui():
        if any((n.get(k) or '').casefold() in {name.casefold() for name in names} for k in ('text','content-desc')):
            m = re.fullmatch(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', n.get('bounds',''))
            if not m:
                continue
            x,y,x2,y2 = map(int,m.groups())
            if x2>x and y2>y:
                adb('shell','input','tap',str((x+x2)//2),str((y+y2)//2))
                return
    raise RuntimeError('Expected real UI control not found: '+repr(names))


def launch():
    out=adb('shell','am','start','-W','-n',ACTIVITY,timeout=45)
    if 'Status: ok' not in out:
        raise RuntimeError('Activity launch failed: '+out)
    print(out,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('apk',type=Path)
    args=p.parse_args()
    if not args.apk.is_file() or args.apk.is_symlink():
        raise ValueError('Expected verified release APK')
    wait_for_boot()
    adb('shell','input','keyevent','82')
    adb('logcat','-c')
    result=adb('install',str(args.apk.resolve()),timeout=90)
    if 'Success' not in result:
        raise RuntimeError('Real adb installation failed: '+result)
    print('RELEASE_INSTALLED',flush=True)
    launch()
    expect_count(0)
    tap({'Increment','Aumentar'})
    expect_count(1)
    # Confirm disk persistence after process termination, not just recomposition.
    adb('shell','am','force-stop',PACKAGE)
    launch()
    expect_count(1)
    tap({'Reset','Reiniciar'})
    expect_count(0)
    if not adb('shell','pidof',PACKAGE):
        raise RuntimeError('Application process not running')
    crashes=adb('logcat','-b','crash','-d')
    if PACKAGE in crashes:
        raise RuntimeError('App crash in real logcat: '+crashes[-4000:])
    print('REAL_RUNTIME_SMOKE_PASSED install launch tap persist reset; release APK only',flush=True)


if __name__=='__main__':
    main()
