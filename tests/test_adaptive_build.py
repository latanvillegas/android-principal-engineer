import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import create_project


class AdaptiveBuildTests(unittest.TestCase):
    def load(self, path):
        spec = importlib.util.spec_from_file_location('adaptive_builder', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_generated_native_and_compose(self):
        for ui in ('native', 'compose'):
            with self.subTest(ui=ui), tempfile.TemporaryDirectory() as d:
                project = create_project.generate(Path(d)/'app', 'Test', 'org.example.test', ui)
                builder = self.load(project/'build_android.py')
                self.assertEqual(builder.APP_ID, 'org.example.test')
                self.assertEqual(builder.GRADLE_VERSION, json.loads((ROOT/'references/starter-toolchain.json').read_text())['gradle'])
                self.assertEqual(builder.TASKS['release'][-1], ':app:assembleRelease')
                self.assertNotIn(':app:assembleDebug', builder.TASKS['release'])
                self.assertNotIn(':app:bundleRelease', builder.TASKS['release'])
                self.assertEqual(builder.TASKS['debug'], (':app:assembleDebug',))
                self.assertEqual(builder.TASKS['aab'][-1], ':app:bundleRelease')
                self.assertIn('orElse("release")', (project/'build.gradle.kts').read_text())
                self.assertNotIn('GITHUB_ACTIONS', (project/'settings.gradle.kts').read_text())
                self.assertNotIn('org.jetbrains.kotlin.android', (project/'app/build.gradle.kts').read_text())
                for kind, task in (('release', ':app:assembleRelease'), ('debug', ':app:assembleDebug'),
                                   ('aab', ':app:bundleRelease')):
                    with patch.object(builder, 'gradle_command', return_value=['gradle']), patch.object(builder, 'run') as run:
                        builder.compile_selected(kind, project)
                        args = run.call_args.args[0]
                        self.assertIn('-PapeArtifact=' + kind, args)
                        self.assertIn(task, args)
                        self.assertNotIn('--profile', args)
                        self.assertIn('--no-scan', args)
                        self.assertEqual(set(args) & {':app:assembleRelease', ':app:assembleDebug', ':app:bundleRelease'}, {task})

    def test_explicit_profile_opt_out(self):
        with tempfile.TemporaryDirectory() as d:
            project = create_project.generate(Path(d)/'app', 'Test', 'org.example.test')
            builder = self.load(project/'build_android.py')
            with patch.object(builder, 'gradle_command', return_value=['gradle']), patch.object(builder, 'run') as run:
                builder.compile_selected('release', project, profile=False)
                self.assertNotIn('--profile', run.call_args.args[0])
                self.assertIn('--no-scan', run.call_args.args[0])

    def test_standard_ci_release_default_and_enterprise_isolation(self):
        project = ROOT/'templates/native-kotlin'
        standard = (project/'.github/workflows/android-build.yml').read_text()
        enterprise = (project/'.github/workflows/android-release.yml').read_text()
        self.assertIn('default: release', standard)
        self.assertIn('--phase build', standard)
        self.assertIn('--phase package', standard)
        self.assertIn("if: inputs.format == 'debug'", standard)
        self.assertNotIn('ANDROID_TRANSPORT_PRIVATE_KEY', standard)
        self.assertIn('ANDROID_TRANSPORT_PRIVATE_KEY', enterprise)
        self.assertNotIn('assembleDebug', enterprise)
        self.assertNotIn('bundleRelease', enterprise)

    def test_signing_secrets_removed_from_gradle_environment(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            project = create_project.generate(Path(d)/'app', 'Test', 'org.example.test')
            builder = self.load(project/'build_android.py')
            with patch.dict(os.environ, {name: 'example' for name in builder.SIGNING_VARS}):
                self.assertTrue(all(name not in builder.clean_env() for name in builder.SIGNING_VARS))
            with patch.dict(os.environ, {'TRANSPORT_PRIVATE_KEY':'fixture','ORG_GRADLE_PROJECT_signingPassword':'fixture','ANDROID_HOME':'sdk'}):
                self.assertNotIn('TRANSPORT_PRIVATE_KEY', builder.clean_env())
                self.assertNotIn('ORG_GRADLE_PROJECT_signingPassword', builder.clean_env())
                self.assertEqual(builder.clean_env()['ANDROID_HOME'], 'sdk')

    def test_existing_key_is_not_replaced(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            project = create_project.generate(Path(d)/'app', 'Test', 'org.example.test')
            builder = self.load(project/'build_android.py')
            with patch.dict(os.environ, {'ANDROID_KEYSTORE_BASE64': 'configured'}, clear=True):
                with patch.object(builder, 'create_new_key') as create:
                    with self.assertRaises(ValueError):
                        builder.signing_inputs(new_key=True)
                    create.assert_not_called()


class ReleaseUnitTestConfiguration(unittest.TestCase):
    def test_agp9_release_unit_tests_enabled(self):
        root=Path(__file__).resolve().parents[1]
        for template in ('native-kotlin','jetpack-compose'):
            self.assertIn('android.onlyEnableUnitTestForTheTestedBuildType=false', (root/'templates'/template/'gradle.properties').read_text())

    def test_release_metadata_not_debug_variant(self):
        for template in ('native-kotlin','jetpack-compose'):
            guard=(ROOT/'templates'/template/'build.gradle.kts').read_text()
            self.assertIn('setOf("stripreleasedebugsymbols", "mergereleasenativedebugmetadata")',guard)
            self.assertIn('!releaseMetadata',guard)
        guard=(ROOT/'templates/native-kotlin/.github/release-tools/release-only.init.gradle').read_text()
        self.assertIn("['stripreleasedebugsymbols','mergereleasenativedebugmetadata']",guard)
