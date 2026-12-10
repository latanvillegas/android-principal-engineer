import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from engines.safe_xml import parse_xml
import zipfile
import shutil
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
G=load('generator',ROOT/'scripts/create_project.py')
V=load('release',ROOT/'templates/native-kotlin/.github/release-tools/release_apk.py')
CERT='ab'*32
APP='org.example.counter'
MANIFEST=f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{APP}" android:versionCode="1" android:versionName="1.0"><application/></manifest>'

def make_apk(path,extra=None):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('AndroidManifest.xml','fake binary manifest'); z.writestr('classes.dex','fake dex')
        if extra: z.writestr(extra,b'x')

def cert_text(cert=CERT): return f'Signer #1 certificate SHA-256 digest: {cert}\n'

class GeneratorTests(unittest.TestCase):
    def test_project(self):
        with tempfile.TemporaryDirectory() as d:
            p=G.generate(Path(d)/'app','Counter',APP)
            self.assertTrue((p/'app/src/main/java/org/example/counter/MainActivity.kt').is_file())
            self.assertTrue((p/'.github/workflows/android-release.yml').is_file())
            self.assertIn(APP,(p/'app/build.gradle.kts').read_text())
            self.assertIn(APP,(p/'.github/workflows/android-release.yml').read_text())
            self.assertFalse(any('__APP_ID__' in x.read_text() for x in p.rglob('*') if x.is_file()))
            for x in p.rglob('*.xml'): parse_xml(x.read_bytes())
    def test_existing_destination(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'existing'; p.mkdir(); (p/'keep').write_text('original')
            with self.assertRaises(FileExistsError): G.generate(p,'App',APP)
            self.assertEqual((p/'keep').read_text(),'original')
    def test_invalid_ids(self):
        for i in ('bad','com../x','com.class','com.Example','com.foo;cmd','com.1foo'):
            with self.subTest(i=i), self.assertRaises(ValueError): G.validate_id(i)
    def test_name_escape(self):
        with tempfile.TemporaryDirectory() as d:
            p=G.generate(Path(d)/'app','A & B <C> "D" 100%',APP)
            val=parse_xml((p/'app/src/main/res/values/strings.xml').read_bytes())[0].text
            self.assertIn('A & B <C>',val); self.assertIn('100%',val); self.assertIn('\\"D\\"',val)
    def test_invalid_name(self):
        for n in ('','  ','a\nb','x'*81):
            with self.assertRaises(ValueError): G.validate_name(n)
    def test_local_build_and_release_default(self):
        self.assertNotIn('GITHUB_ACTIONS',(ROOT/'templates/native-kotlin/settings.gradle.kts').read_text())
        self.assertIn('variant.enable = false',(ROOT/'templates/native-kotlin/app/build.gradle.kts').read_text())
        self.assertIn('orElse("release")',(ROOT/'templates/native-kotlin/app/build.gradle.kts').read_text())
    def test_workflow_contract(self):
        s=(ROOT/'templates/native-kotlin/.github/workflows/android-release.yml').read_text()
        self.assertIn(':app:assembleRelease',s); self.assertIn(':app:testReleaseUnitTest',s); self.assertIn(':app:lintRelease',s)
        self.assertNotIn('assembleDebug',s); self.assertNotIn('bundleRelease',s)
        self.assertEqual(s.count('uses: actions/upload-artifact@'),2)
        self.assertIn('name: internal-encrypted-transfer',s)
        self.assertIn('/release-transfer.cms',s)
        self.assertIn('/verified-apk/app-release.apk',s)
        self.assertNotIn('pull_request',s)
        self.assertLess(s.index('gradle --no-daemon'),s.index('secrets.ANDROID_KEYSTORE_BASE64'))
        for line in s.splitlines():
            if 'uses:' in line: self.assertRegex(line,r'@[0-9a-f]{40}\b')
    def test_language_policy(self):
        s=(ROOT/'SKILL.md').read_text(); self.assertIn('user-facing-language: "es"',s); self.assertIn('in Spanish',s)

class ReleaseTests(unittest.TestCase):
    def test_ci_guard(self):
        with self.assertRaises(ValueError): V.require_ci({})
        V.require_ci({'GITHUB_ACTIONS':'true','CI':'true'})
    def test_fingerprint(self):
        self.assertEqual(V.fingerprint(CERT.upper()),CERT)
        with self.assertRaises(ValueError): V.fingerprint('bad')
    def test_cert_match(self): V.verify_cert(cert_text(),CERT)
    def test_cert_mismatch(self):
        with self.assertRaises(ValueError): V.verify_cert(cert_text('cd'*32),CERT)
    def test_multiple_signers(self):
        with self.assertRaises(ValueError): V.verify_cert(cert_text()+cert_text(),CERT)
    def test_debug_certificate(self):
        with self.assertRaises(ValueError): V.verify_cert('Signer #1 certificate DN: CN=Android Debug, O=Android\n'+cert_text(),CERT)
    def test_manifest_good(self): self.assertEqual(V.verify_manifest(MANIFEST,APP),('1','1.0'))
    def test_debug_manifest(self):
        with self.assertRaises(ValueError): V.verify_manifest(MANIFEST.replace('<application/','<application android:debuggable="true"/'),APP)
    def test_test_only(self):
        with self.assertRaises(ValueError): V.verify_manifest(MANIFEST.replace('<application/','<application android:testOnly="true"/'),APP)
    def test_wrong_package(self):
        with self.assertRaises(ValueError): V.verify_manifest(MANIFEST,'other.app')
    def test_split(self):
        with self.assertRaises(ValueError): V.verify_manifest(MANIFEST.replace('<manifest ','<manifest split="config.en" '),APP)
    def test_single_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); f=p/'app-release-unsigned.apk'; make_apk(f); self.assertEqual(V.choose_apk(p),f)
            make_apk(p/'extra.apk')
            with self.assertRaises(ValueError): V.choose_apk(p)
    def test_zip_good(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.apk'; make_apk(p); V.inspect_zip(p)
    def test_zip_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.apk'; make_apk(p,'../x')
            with self.assertRaises(ValueError): V.inspect_zip(p)
    def test_native_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.apk'; make_apk(p,'lib/arm64-v8a/libx.so')
            with self.assertRaises(ValueError): V.inspect_zip(p)
    def test_staging_simulation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); inp=p/'input'; inp.mkdir(); make_apk(inp/'app-release-unsigned.apk')
            a=SimpleNamespace(input_dir=inp,output_dir=p/'out',sdk=p/'sdk',application_id=APP)
            runner=p/'runner'; runner.mkdir()
            env={'RUNNER_TEMP':str(runner),'GITHUB_ACTIONS':'true','CI':'true','EXPECTED_CERT_SHA256':CERT,'ANDROID_KEYSTORE_BASE64':'a2V5','ANDROID_KEYSTORE_PASSWORD':'pass','ANDROID_KEY_ALIAS':'alias','ANDROID_KEY_PASSWORD':'keypass'}
            def fake(*args,**kw):
                if args[1]=='-P': shutil.copyfile(args[-2],args[-1])
                if args[1]=='sign': shutil.copyfile(args[-1],args[-2])
                if args[1]=='verify': return cert_text()
                if args[1]=='manifest': return MANIFEST
                return None
            with patch.dict(os.environ,env,clear=True),patch.object(V,'run',side_effect=fake): V.release(a)
            self.assertEqual([x.name for x in a.output_dir.iterdir()],['app-release.apk'])
            self.assertEqual(len(list(p.iterdir())),3)
            self.assertEqual(list(runner.iterdir()),[])

if __name__=='__main__': unittest.main()
