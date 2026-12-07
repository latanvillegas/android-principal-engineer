import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import multi_skill as M
import installer as I


class ModularSkillTests(unittest.TestCase):
    def test_manifest_and_role_ownership(self):
        data = M.manifest()
        entries = data['skills']
        self.assertEqual(len(entries), 13)
        self.assertEqual(len(list((ROOT/'skills').glob('*/SKILL.md'))), 13)
        self.assertEqual(sorted(role for e in entries for role in e['roles']),
                         sorted(str(p.relative_to(ROOT)) for p in (ROOT/'agents').glob('*.md')))
        self.assertEqual(sum(len(e['roles']) for e in entries), 25)
        for entry in entries:
            p = ROOT/'skills'/entry['name']/'SKILL.md'
            head = yaml.safe_load(p.read_text().split('---', 2)[1])
            self.assertEqual(head['name'], p.parent.name)
            self.assertEqual(head['description'], entry['description'])
            self.assertLessEqual(len(head['description']), 1024)
            self.assertEqual(head['metadata']['version'], data['target_version'])
            self.assertIn('policies/multi-skill-contract.md', p.read_text())
            self.assertIn('No automatic build', p.read_text())

    def test_release_candidate_version_metadata(self):
        data = M.manifest()
        root_metadata = yaml.safe_load((ROOT/'SKILL.md').read_text().split('---', 2)[1])['metadata']
        self.assertRegex(data['target_version'], r'^\d+\.\d+\.\d+
        self.assertEqual(root_metadata['version'], data['target_version'])
        self.assertGreater(tuple(map(int, data['target_version'].split('.'))), tuple(map(int, data['released_baseline'].split('.'))))
        self.assertIn(f"badge/version-{data['target_version']}-", (ROOT/'README.md').read_text())

    def test_shared_contract_preserves_autonomy_and_safety(self):
        legacy = (ROOT/'SKILL.md').read_text()
        common = (ROOT/'policies/multi-skill-contract.md').read_text()
        for text in ('Start immediately with profile PRODUCTION by default.',
                     'Never build, package, download, install, configure, create, boot or launch an Android emulator',
                     'Default: compile only release and deliver exactly one signed verified universal `app-release.apk`',
                     'previously authorized', 'Never rebuild solely for cleanup.',
                     'Never bypass a target project\'s mandatory controls.'):
            self.assertIn(text, legacy)
            self.assertIn(text, common)
        for ref in ('profile-selection.md', 'build-environment-selection.md', 'release-contract.md', 'versioning.md'):
            self.assertIn(ref, common)

    def test_real_implementation_default_across_shared_contracts(self):
        for relative in ('SKILL.md', 'policies/multi-skill-contract.md',
                         'policies/release-contract.md', 'references/verification-policy.md'):
            with self.subTest(path=relative):
                text = (ROOT/relative).read_text()
                for phrase in ('Default to REAL_IMPLEMENTATION in every profile and runtime.',
                               'only when the user explicitly requests it for the current task',
                               'never substitutes for the requested implementation or production APK',
                               'do not silently replace missing functionality with a simulation'):
                    self.assertIn(phrase, text)

    def test_route_static_and_changes(self):
        result = M.route(['ui-ux', 'branding'], 'STANDARD', 'LOCAL')
        self.assertEqual(result['status'], 'PLAN_ONLY')
        self.assertEqual([s['domain'] for s in result['skills']], ['branding', 'ui-ux'])
        self.assertFalse(result['build_requested_or_required'])
        self.assertTrue(all(s['instruction_source'] == 'SOURCE' for s in result['skills']))
        result = M.route(['development'], 'FAST', 'LOCAL', changes=True)
        self.assertEqual([s['domain'] for s in result['skills']], ['development', 'testing'])

    def test_route_without_selectors(self):
        result = M.route(['development'], changes=True)
        self.assertEqual(result['profile'], 'PRODUCTION')
        self.assertIsNone(result['environment'])
        self.assertFalse(result['build_environment_required'])
        self.assertEqual([s['domain'] for s in result['skills']], ['development', 'testing'])
        pending = M.route(['development'], build=True)
        self.assertTrue(pending['build_environment_required'])
        self.assertEqual(pending['status'], 'PLAN_ONLY')
        ready = M.route(['development'], environment='LOCAL', build=True)
        self.assertFalse(ready['build_environment_required'])
        self.assertEqual(M.route(['ui-ux'], 'FAST')['profile'], 'FAST')
        with self.assertRaises(ValueError):
            M.route(['development'], runner='unauthorized')

    def test_all_specialists_allow_non_build_work(self):
        for path in (ROOT/'skills').glob('*/SKILL.md'):
            content = path.read_text()
            self.assertIn('Start immediately with PRODUCTION by default', content)
            self.assertIn('Do not block non-build work on selectors', content)
            self.assertNotIn('Obtain both explicit conversation selections', content)

    def test_external_discovery_route_and_installed_skill(self):
        result = M.route(['development', 'resource-discovery'], changes=True)
        self.assertEqual([s['domain'] for s in result['skills']],
                         ['resource-discovery', 'development', 'testing'])
        self.assertFalse(result['build_environment_required'])
        plain = M.route(['development'], changes=True)
        self.assertNotIn('resource-discovery', [s['domain'] for s in plain['skills']])
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('portable', d, ['android-resource-discovery'])
            self.assertTrue((dest/'engines/external_discovery.py').is_file())
            self.assertEqual(M.route(['resource-discovery'], root=dest)['skills'][0]['instruction_source'], 'LOCAL')
            result = subprocess.run([sys.executable, str(dest/'scripts/skill_engine.py'), 'resource-sources'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            sources = json.loads(result.stdout)['sources']
            self.assertEqual(len(sources), 32)
            ids = {source['id'] for source in sources}
            self.assertEqual(len(ids), 32)
            self.assertNotIn('codeberg', ids)
            self.assertTrue({'github','gitlab','gitea','gitee','forgejo'} <= ids)

    def test_route_build_and_all_profiles(self):
        for profile in M.PROFILES:
            for environment in M.ENVIRONMENTS:
                runner = 'Reviewed internal runner' if environment == 'OTHER CI/CLOUD' else None
                result = M.route(['development', 'security'], profile, environment, runner, build=True)
                self.assertEqual(result['profile'], profile)
                self.assertEqual(result['environment'], environment)
                self.assertEqual(result['runner'], runner)
                self.assertEqual([s['domain'] for s in result['skills']], ['development', 'security', 'testing', 'build-release'])

    def test_reject_invalid_route(self):
        for args in (([], 'FAST', 'LOCAL'), (['bad'], 'FAST', 'LOCAL'),
                     (['ui-ux'], 'AUTO', 'LOCAL'), (['ui-ux'], 'FAST', 'AUTO'),
                     (['ui-ux'], 'FAST', 'OTHER CI/CLOUD'), (['ui-ux'], 'FAST', 'LOCAL', 'wrong')):
            with self.subTest(args=args), self.assertRaises(ValueError):
                M.route(*args)

    def test_default_install_all_exactly_one_manifest_per_package(self):
        with tempfile.TemporaryDirectory() as d:
            dests = I.install_many('portable', d)
            self.assertEqual(len(dests), 13)
            for dest in dests:
                self.assertEqual(list(dest.rglob('SKILL.md')), [dest/'SKILL.md'])
                self.assertEqual((dest/'policies/release-contract.md').read_bytes(), (ROOT/'policies/release-contract.md').read_bytes())
                self.assertEqual((dest/'policies/multi-skill-contract.md').read_bytes(), (ROOT/'policies/multi-skill-contract.md').read_bytes())
                self.assertEqual(len(list((dest/'references/specialist-guides').glob('*.md'))), 13)
                M.manifest(dest)
            orchestrator = dests[0]
            result = M.route(['ui-ux'], 'STANDARD', 'LOCAL', root=orchestrator)
            self.assertEqual(result['skills'][0]['instruction_source'], 'SIBLING')

    def test_selective_install_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('codex', d, ['android-branding'])
            self.assertEqual(dest, Path(d)/'.agents/skills/android-branding')
            result = M.route(['architecture', 'branding'], 'STANDARD', 'LOCAL', root=dest)
            self.assertEqual([s['instruction_source'] for s in result['skills']], ['FALLBACK_GUIDE', 'LOCAL'])
            svg = Path(d)/'logo.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><circle cx="24" cy="24" r="16" fill="#123456"/></svg>')
            process = subprocess.run([sys.executable, str(dest/'scripts/quality_engine.py'), 'logo-audit', str(svg), '--profile', 'STANDARD'], capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(json.loads(process.stdout)['status'], 'STATIC_CHECKED')
            self.assertEqual(len(list(dest.parent.iterdir())), 1)

    def test_installed_generator(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('claude-code', d, ['android-development'])
            script = dest/'scripts/create_project.py'
            spec = importlib.util.spec_from_file_location('installed_generator', script)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            project = module.generate(Path(d)/'project', 'Example', 'org.example.modular')
            self.assertTrue((project/'app/src/main/java/org/example/modular/MainActivity.kt').is_file())
            self.assertTrue((project/'.github/workflows/android-release.yml').is_file())

    def test_preflight_collision_does_not_partially_install(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('copilot', d, ['android-ui-ux'])
            before = (dest/'SKILL.md').read_bytes()
            with self.assertRaises(ValueError):
                I.install_many('copilot', d)
            self.assertEqual((dest/'SKILL.md').read_bytes(), before)
            self.assertEqual(list(dest.parent.iterdir()), [dest])

    def test_install_rollback_on_failure(self):
        with tempfile.TemporaryDirectory() as d:
            original = I.shutil.move
            def fail_on_second(source, dest):
                if 'android-architecture' in dest:
                    raise OSError('injected failure')
                return original(source, dest)
            with patch.object(I.shutil, 'move', side_effect=fail_on_second), self.assertRaises(OSError):
                I.install_many('portable', d, ['android-principal-engineer', 'android-architecture'])
            self.assertEqual(list((Path(d)/'skills').iterdir()), [])

    def test_reject_unsafe_target_and_selection(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            (Path(d)/'.agents').symlink_to(other, target_is_directory=True)
            with self.assertRaises(ValueError):
                I.install_many('codex', d)
            self.assertEqual(list(Path(other).iterdir()), [])
            for names in (['../outside'], [], ['android-ui-ux', 'android-ui-ux']):
                with self.assertRaises(ValueError):
                    I.install_many('portable', d, names)

    def test_legacy_mode(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('portable', d, legacy=True)
            self.assertEqual((dest/'SKILL.md').read_bytes(), (ROOT/'SKILL.md').read_bytes())
            self.assertEqual(list(dest.rglob('SKILL.md')), [dest/'SKILL.md'])
            self.assertTrue((dest/'tests/test_skill.py').is_file())
            self.assertFalse((dest/'tests/test_multi_skill.py').exists())
            with tempfile.TemporaryDirectory() as second:
                result = subprocess.run([sys.executable, str(dest/'scripts/installer.py'), 'portable', '--base', second], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(len(list((Path(second)/'skills').iterdir())), 1)


if __name__ == '__main__':
    unittest.main()
)
        self.assertEqual(root_metadata['version'], data['target_version'])
        self.assertEqual(data['released_baseline'], '7.1.1')
        self.assertIn('badge/version-8.0.0-', (ROOT/'README.md').read_text())

    def test_shared_contract_preserves_autonomy_and_safety(self):
        legacy = (ROOT/'SKILL.md').read_text()
        common = (ROOT/'policies/multi-skill-contract.md').read_text()
        for text in ('Start immediately with profile PRODUCTION by default.',
                     'Never build, package, download, install, configure, create, boot or launch an Android emulator',
                     'Default: compile only release and deliver exactly one signed verified universal `app-release.apk`',
                     'previously authorized', 'Never rebuild solely for cleanup.',
                     'Never bypass a target project\'s mandatory controls.'):
            self.assertIn(text, legacy)
            self.assertIn(text, common)
        for ref in ('profile-selection.md', 'build-environment-selection.md', 'release-contract.md', 'versioning.md'):
            self.assertIn(ref, common)

    def test_real_implementation_default_across_shared_contracts(self):
        for relative in ('SKILL.md', 'policies/multi-skill-contract.md',
                         'policies/release-contract.md', 'references/verification-policy.md'):
            with self.subTest(path=relative):
                text = (ROOT/relative).read_text()
                for phrase in ('Default to REAL_IMPLEMENTATION in every profile and runtime.',
                               'only when the user explicitly requests it for the current task',
                               'never substitutes for the requested implementation or production APK',
                               'do not silently replace missing functionality with a simulation'):
                    self.assertIn(phrase, text)

    def test_route_static_and_changes(self):
        result = M.route(['ui-ux', 'branding'], 'STANDARD', 'LOCAL')
        self.assertEqual(result['status'], 'PLAN_ONLY')
        self.assertEqual([s['domain'] for s in result['skills']], ['branding', 'ui-ux'])
        self.assertFalse(result['build_requested_or_required'])
        self.assertTrue(all(s['instruction_source'] == 'SOURCE' for s in result['skills']))
        result = M.route(['development'], 'FAST', 'LOCAL', changes=True)
        self.assertEqual([s['domain'] for s in result['skills']], ['development', 'testing'])

    def test_route_without_selectors(self):
        result = M.route(['development'], changes=True)
        self.assertEqual(result['profile'], 'PRODUCTION')
        self.assertIsNone(result['environment'])
        self.assertFalse(result['build_environment_required'])
        self.assertEqual([s['domain'] for s in result['skills']], ['development', 'testing'])
        pending = M.route(['development'], build=True)
        self.assertTrue(pending['build_environment_required'])
        self.assertEqual(pending['status'], 'PLAN_ONLY')
        ready = M.route(['development'], environment='LOCAL', build=True)
        self.assertFalse(ready['build_environment_required'])
        self.assertEqual(M.route(['ui-ux'], 'FAST')['profile'], 'FAST')
        with self.assertRaises(ValueError):
            M.route(['development'], runner='unauthorized')

    def test_all_specialists_allow_non_build_work(self):
        for path in (ROOT/'skills').glob('*/SKILL.md'):
            content = path.read_text()
            self.assertIn('Start immediately with PRODUCTION by default', content)
            self.assertIn('Do not block non-build work on selectors', content)
            self.assertNotIn('Obtain both explicit conversation selections', content)

    def test_external_discovery_route_and_installed_skill(self):
        result = M.route(['development', 'resource-discovery'], changes=True)
        self.assertEqual([s['domain'] for s in result['skills']],
                         ['resource-discovery', 'development', 'testing'])
        self.assertFalse(result['build_environment_required'])
        plain = M.route(['development'], changes=True)
        self.assertNotIn('resource-discovery', [s['domain'] for s in plain['skills']])
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('portable', d, ['android-resource-discovery'])
            self.assertTrue((dest/'engines/external_discovery.py').is_file())
            self.assertEqual(M.route(['resource-discovery'], root=dest)['skills'][0]['instruction_source'], 'LOCAL')
            result = subprocess.run([sys.executable, str(dest/'scripts/skill_engine.py'), 'resource-sources'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            sources = json.loads(result.stdout)['sources']
            self.assertEqual(len(sources), 32)
            ids = {source['id'] for source in sources}
            self.assertEqual(len(ids), 32)
            self.assertNotIn('codeberg', ids)
            self.assertTrue({'github','gitlab','gitea','gitee','forgejo'} <= ids)

    def test_route_build_and_all_profiles(self):
        for profile in M.PROFILES:
            for environment in M.ENVIRONMENTS:
                runner = 'Reviewed internal runner' if environment == 'OTHER CI/CLOUD' else None
                result = M.route(['development', 'security'], profile, environment, runner, build=True)
                self.assertEqual(result['profile'], profile)
                self.assertEqual(result['environment'], environment)
                self.assertEqual(result['runner'], runner)
                self.assertEqual([s['domain'] for s in result['skills']], ['development', 'security', 'testing', 'build-release'])

    def test_reject_invalid_route(self):
        for args in (([], 'FAST', 'LOCAL'), (['bad'], 'FAST', 'LOCAL'),
                     (['ui-ux'], 'AUTO', 'LOCAL'), (['ui-ux'], 'FAST', 'AUTO'),
                     (['ui-ux'], 'FAST', 'OTHER CI/CLOUD'), (['ui-ux'], 'FAST', 'LOCAL', 'wrong')):
            with self.subTest(args=args), self.assertRaises(ValueError):
                M.route(*args)

    def test_default_install_all_exactly_one_manifest_per_package(self):
        with tempfile.TemporaryDirectory() as d:
            dests = I.install_many('portable', d)
            self.assertEqual(len(dests), 13)
            for dest in dests:
                self.assertEqual(list(dest.rglob('SKILL.md')), [dest/'SKILL.md'])
                self.assertEqual((dest/'policies/release-contract.md').read_bytes(), (ROOT/'policies/release-contract.md').read_bytes())
                self.assertEqual((dest/'policies/multi-skill-contract.md').read_bytes(), (ROOT/'policies/multi-skill-contract.md').read_bytes())
                self.assertEqual(len(list((dest/'references/specialist-guides').glob('*.md'))), 13)
                M.manifest(dest)
            orchestrator = dests[0]
            result = M.route(['ui-ux'], 'STANDARD', 'LOCAL', root=orchestrator)
            self.assertEqual(result['skills'][0]['instruction_source'], 'SIBLING')

    def test_selective_install_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('codex', d, ['android-branding'])
            self.assertEqual(dest, Path(d)/'.agents/skills/android-branding')
            result = M.route(['architecture', 'branding'], 'STANDARD', 'LOCAL', root=dest)
            self.assertEqual([s['instruction_source'] for s in result['skills']], ['FALLBACK_GUIDE', 'LOCAL'])
            svg = Path(d)/'logo.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><circle cx="24" cy="24" r="16" fill="#123456"/></svg>')
            process = subprocess.run([sys.executable, str(dest/'scripts/quality_engine.py'), 'logo-audit', str(svg), '--profile', 'STANDARD'], capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(json.loads(process.stdout)['status'], 'STATIC_CHECKED')
            self.assertEqual(len(list(dest.parent.iterdir())), 1)

    def test_installed_generator(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('claude-code', d, ['android-development'])
            script = dest/'scripts/create_project.py'
            spec = importlib.util.spec_from_file_location('installed_generator', script)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            project = module.generate(Path(d)/'project', 'Example', 'org.example.modular')
            self.assertTrue((project/'app/src/main/java/org/example/modular/MainActivity.kt').is_file())
            self.assertTrue((project/'.github/workflows/android-release.yml').is_file())

    def test_preflight_collision_does_not_partially_install(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('copilot', d, ['android-ui-ux'])
            before = (dest/'SKILL.md').read_bytes()
            with self.assertRaises(ValueError):
                I.install_many('copilot', d)
            self.assertEqual((dest/'SKILL.md').read_bytes(), before)
            self.assertEqual(list(dest.parent.iterdir()), [dest])

    def test_install_rollback_on_failure(self):
        with tempfile.TemporaryDirectory() as d:
            original = I.shutil.move
            def fail_on_second(source, dest):
                if 'android-architecture' in dest:
                    raise OSError('injected failure')
                return original(source, dest)
            with patch.object(I.shutil, 'move', side_effect=fail_on_second), self.assertRaises(OSError):
                I.install_many('portable', d, ['android-principal-engineer', 'android-architecture'])
            self.assertEqual(list((Path(d)/'skills').iterdir()), [])

    def test_reject_unsafe_target_and_selection(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            (Path(d)/'.agents').symlink_to(other, target_is_directory=True)
            with self.assertRaises(ValueError):
                I.install_many('codex', d)
            self.assertEqual(list(Path(other).iterdir()), [])
            for names in (['../outside'], [], ['android-ui-ux', 'android-ui-ux']):
                with self.assertRaises(ValueError):
                    I.install_many('portable', d, names)

    def test_legacy_mode(self):
        with tempfile.TemporaryDirectory() as d:
            dest, = I.install_many('portable', d, legacy=True)
            self.assertEqual((dest/'SKILL.md').read_bytes(), (ROOT/'SKILL.md').read_bytes())
            self.assertEqual(list(dest.rglob('SKILL.md')), [dest/'SKILL.md'])
            self.assertTrue((dest/'tests/test_skill.py').is_file())
            self.assertFalse((dest/'tests/test_multi_skill.py').exists())
            with tempfile.TemporaryDirectory() as second:
                result = subprocess.run([sys.executable, str(dest/'scripts/installer.py'), 'portable', '--base', second], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(len(list((Path(second)/'skills').iterdir())), 1)


if __name__ == '__main__':
    unittest.main()
