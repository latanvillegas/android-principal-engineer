import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('compat_engine',ROOT/'scripts/engine.py')
E=importlib.util.module_from_spec(spec); spec.loader.exec_module(E)

class CompatibilityPatch(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def put(self,path,text):
        p=self.root/path; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(text); return p

    def declarations(self):
        return {(r['key'],r['value']) for r in E.configuration(self.root)['declarations']}

    def test_modern_catalog_and_dsl(self):
        self.put('gradle/libs.versions.toml','[versions]\nandroidPlugin = "9.1.1"\nkotlin = "2.2.10"\n[plugins]\nandroid = { id = "com.android.application", version.ref = "androidPlugin" }\n')
        self.put('app/build.gradle.kts','compileSdk { version = release(36) { minorApiLevel = 1 } }\nversionCode = 20001\nversionName = "0.0.1"\nsourceCompatibility = JavaVersion.VERSION_11')
        self.put('gradle/wrapper/gradle-wrapper.properties','distributionUrl=https\\://services.gradle.org/distributions/gradle-9.3.1-bin.zip')
        self.put('.github/workflows/android-release.yml',"java-version: '21'\n")
        self.assertTrue({('agp','9.1.1'),('kotlin','2.2.10'),('compileSdk','36.1'),('versionCode','20001'),('versionName','0.0.1'),('java_target','11'),('ci_jdk','21'),('gradle','9.3.1')}<=self.declarations())

    def test_legacy_and_nested_android(self):
        self.put('android/build.gradle','classpath "com.android.tools.build:gradle:7.4.2"')
        self.put('android/app/build.gradle','compileSdkVersion 33\nminSdk 23\ntargetSdk 33')
        self.put('build.gradle.kts','id("com.android.application") version "8.13.2"')
        self.assertTrue({('agp','7.4.2'),('agp','8.13.2'),('compileSdk','33'),('minSdk','23')}<=self.declarations())

    def test_conflicts_and_no_secret_values(self):
        self.put('.github/workflows/android-release.yml','push:\npull_request:\nworkflow_dispatch:\nrun: ./gradlew :app:testDebugUnitTest :app:lintDebug :app:bundleRelease\npath: TodUno-release.aab\nKEYSTORE_BASE64: secret_value\n')
        out=E.configuration(self.root)
        self.assertEqual(out['status'],'REVIEW_REQUIRED')
        self.assertEqual(set(out['policy_review_markers']),{'debug_tasks','bundle_tasks','aab_paths','automatic_events'})
        self.assertNotIn('secret_value',json.dumps(out))

    def test_no_approval_for_standard_workflow(self):
        self.put('.github/workflows/android-release.yml','workflow_dispatch:\nexpected_commit: x\ninternal-encrypted-transfer\n')
        out=E.configuration(self.root)
        self.assertEqual(out['status'],'REVIEW_REQUIRED'); self.assertEqual(out['policy_review_markers'],[])

    def test_symlink_and_invalid_catalog(self):
        self.put('gradle/libs.versions.toml','not TOML [')
        p=self.put('secret','versionCode = 99999')
        (self.root/'build.gradle').symlink_to(p)
        out=E.configuration(self.root)
        self.assertIn('build.gradle',out['skipped']); self.assertIn('gradle/libs.versions.toml',out['skipped'])
        self.assertNotIn('99999',json.dumps(out))

    def test_default_contract_and_opt_in(self):
        self.put('settings.gradle.kts','')
        old=E.detect(self.root); self.assertEqual(set(old),{'technologies','note'})
        cmd=[sys.executable,str(ROOT/'scripts/engine.py'),'detect',str(self.root)]
        self.assertEqual(json.loads(subprocess.check_output(cmd)),old)
        self.assertIn('configuration',json.loads(subprocess.check_output(cmd+['--details'])))

    def test_build_tools_reject_path(self):
        apk=self.put('app-release.apk','not an APK')
        with self.assertRaisesRegex(ValueError,'Build Tools'):
            E.verify_existing(apk,self.root,'a.b','a'*64,'../unsafe')

    def test_build_tools_selected_without_execution(self):
        apk=self.put('app-release.apk','fixture')
        class Fake:
            def inspect_zip(self,p): pass
            def run(self,*args,**kwargs): calls.append(str(args[0])); return ''
            def verify_cert(self,*args): pass
            def verify_manifest(self,*args): return '1','1.0.0'
        calls=[]; fake=Fake()
        with patch.object(E.importlib.util,'module_from_spec',return_value=fake), patch('importlib.machinery.SourceFileLoader.exec_module'):
            out=E.verify_existing(apk,self.root,'a.b','a'*64,'36.0.0')
        self.assertEqual(out['status'],'APK_CHECKS_PASSED')
        self.assertTrue(calls[0].endswith('build-tools/36.0.0/zipalign'))
        self.assertTrue(calls[1].endswith('build-tools/36.0.0/apksigner'))
