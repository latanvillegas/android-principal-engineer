import sys
import tempfile
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import create_project

class BranchFastTests(unittest.TestCase):
    def test_generated_workflows_are_separate(self):
        with tempfile.TemporaryDirectory() as d:
            for ui in ('native','compose'):
                project=create_project.generate(Path(d)/ui,'Branch Test','org.example.branch',ui)
                workflows=project/'.github/workflows'
                source=(workflows/'android-branch-test.yml').read_text()
                workflow=yaml.safe_load(source)
                self.assertEqual(set(workflow[True]),{'workflow_dispatch'})
                self.assertEqual(workflow['permissions'],{'contents':'read'})
                choice=workflow[True]['workflow_dispatch']['inputs']['format']
                self.assertEqual(choice['type'],'choice')
                self.assertTrue(choice['required'])
                self.assertEqual(choice['default'],'release')
                self.assertEqual(choice['options'],['release','debug'])
                job=workflow['jobs']['build']
                self.assertEqual(job['if'],"github.ref_type == 'branch' && github.ref_name != 'main' && (github.ref_name == 'dev' || github.ref_name != github.event.repository.default_branch)")
                self.assertNotIn('environment',job)
                self.assertNotIn('secrets.',source)
                self.assertNotIn('pull_request_target',source)
                self.assertIn('bash build_branch_apk.sh',source)
                upload=job['steps'][-1]['with']
                self.assertEqual(upload['name'],'app-branch-test-apk')
                self.assertIn('app/build/outputs/apk/release/app-release.apk',upload['path'])
                self.assertIn('app/build/outputs/apk/debug/app-debug.apk',upload['path'])
                self.assertEqual(upload['compression-level'],0)
                script=(project/'build_branch_apk.sh').read_text()
                self.assertIn('release) task=assembleRelease',script)
                self.assertIn('debug) task=assembleDebug',script)
                self.assertIn('-PapeBranchFast=true',script)
                self.assertIn('Select release (default) or debug explicitly before compiling.',script)
                gradle=(project/'app/build.gradle.kts').read_text()
                self.assertIn('isDebuggable = false',gradle)
                self.assertIn('isMinifyEnabled = !branchFast',gradle)
                self.assertIn('isShrinkResources = !branchFast',gradle)
                self.assertIn('checkReleaseBuilds = !branchFast',gradle)
                self.assertIn('if (branchFast) signingConfig = signingConfigs.getByName("debug")',gradle)
                self.assertIn('orElse(false)',gradle)
                for forbidden in ('testReleaseUnitTest','lintRelease','release-only.init.gradle','apksigner','ANDROID_KEYSTORE'):
                    self.assertNotIn(forbidden,script)
                    self.assertNotIn(forbidden,source)
                for name in ('android-build.yml','android-release.yml'):
                    release=(workflows/name).read_text()
                    self.assertIn("github.ref == 'refs/heads/main' && github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",release)
                    self.assertNotIn('build_branch_apk.sh',release)

    def test_policy_scope_and_real_build(self):
        for rel in ('SKILL.md','policies/multi-skill-contract.md','policies/release-contract.md'):
            text=(ROOT/rel).read_text()
            self.assertIn('BRANCH_FAST',text)
            self.assertIn('Main and the default branch retain all existing release policies',text)
            self.assertIn('no production keys or secrets',text)
            self.assertIn('never substitute a mock APK',text)
            self.assertIn('¿Qué APK quieres compilar en esta rama: Release (predeterminada) o Debug?',text)
            self.assertIn('Wait for the answer',text)
            self.assertIn('Never infer Debug',text)

    def test_compose_uses_direct_pinned_compiler_resolution(self):
        import re
        with tempfile.TemporaryDirectory() as d:
            native = create_project.generate(Path(d)/'native','Native','org.example.nativeapp','native')
            compose = create_project.generate(Path(d)/'compose','Compose','org.example.composeapp','compose')
            native_settings = (native/'settings.gradle.kts').read_text()
            compose_settings = (compose/'settings.gradle.kts').read_text()
            root = (compose/'build.gradle.kts').read_text()
            app = (compose/'app/build.gradle.kts').read_text()
            self.assertEqual(native_settings, (ROOT/'templates/native-kotlin/settings.gradle.kts').read_text())
            self.assertNotIn('compose-compiler-gradle-plugin', native_settings)
            self.assertIn('requested.id.id == "org.jetbrains.kotlin.plugin.compose"', compose_settings)
            self.assertIn('requested.version?.let', compose_settings)
            self.assertIn('useModule("org.jetbrains.kotlin:compose-compiler-gradle-plugin:$version")', compose_settings)
            self.assertIn('RepositoriesMode.FAIL_ON_PROJECT_REPOS', compose_settings)
            self.assertIn('include(":app")', compose_settings)
            self.assertIn('repositories { google(); mavenCentral(); gradlePluginPortal() }', compose_settings)
            kotlin = re.search(r'kotlin-gradle-plugin:([0-9.]+)"', root).group(1)
            compiler = re.search(r'id\("org\.jetbrains\.kotlin\.plugin\.compose"\) version "([0-9.]+)"', root).group(1)
            self.assertEqual(compiler, kotlin)
            self.assertIn('id("org.jetbrains.kotlin.plugin.compose")', app)
            self.assertIn('buildFeatures { compose = true }', app)

    def test_starter_toolchain_pins_and_authenticated_dev_scope(self):
        import runpy
        root_gradle = []
        for ui in ('native-kotlin','jetpack-compose'):
            root_gradle.append((ROOT/'templates'/ui/'build.gradle.kts').read_text())
        for source in root_gradle:
            self.assertIn('kotlin-gradle-plugin:2.5.0',source)
            self.assertIn('id("com.android.application") version "9.4.1"',source)
        self.assertIn('id("org.jetbrains.kotlin.plugin.compose") version "2.5.0"',root_gradle[1])
        native = ROOT/'templates/native-kotlin'
        self.assertIn("GRADLE_VERSION = '9.8.1'",(native/'build_android.py').read_text())
        for file in ('android-branch-test.yml','android-build.yml','android-release.yml'):
            self.assertIn("gradle-version: '9.8.1'",(native/'.github/workflows'/file).read_text())
        wrapper = (ROOT/'scripts/check_wrapper.py').read_text()
        self.assertEqual(wrapper,(native/'.github/release-tools/check_wrapper.py').read_text())
        self.assertIn('3b8a25775a69158b5ad2b1d17a80a88dc7b40a352a73eb27d06c612a7ce68e98',wrapper)
        self.assertIn('dce76f55f8e251a3a1f130eb120f30b3d271de2b76c9b0729d316b5a1b6dc01f',wrapper)
        workflow = yaml.load((ROOT/'.github/workflows/live-validation.yml').read_text(),Loader=yaml.BaseLoader)
        self.assertEqual(workflow['permissions'],{'contents':'read'})
        jobs = workflow['jobs']
        trusted = jobs['live-resource-api']
        anonymous = jobs['anonymous-live-resource-api']
        self.assertEqual(trusted['environment'],'gitea-readonly-validation')
        self.assertIn("github.repository == 'latanvillegas/android-principal-engineer'",trusted['if'])
        self.assertIn("github.ref == 'refs/heads/dev'",trusted['if'])
        self.assertIn("github.event_name != 'pull_request'",trusted['if'])
        step = next(s for s in trusted['steps'] if 'APE_GITEA_READONLY_TOKEN' in s.get('env',{}))
        self.assertIn('--authenticated-gitea',step['run'])
        self.assertIn('--authenticated-github',step['run'])
        self.assertNotIn('environment',anonymous)
        self.assertNotIn('secrets.',str(anonymous))
        self.assertNotIn('APE_GITEA_READONLY_TOKEN',str(anonymous))
        self.assertIn("github.event_name == 'pull_request'",anonymous['if'])
