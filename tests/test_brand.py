import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engines import brand
from engines.safe_xml import parse_xml


class BrandTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads((ROOT/'templates/quality/brand.json').read_text())

    def test_all_profiles_export_and_audit(self):
        for profile in brand.PROFILES:
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as d:
                out = Path(d)/'design'
                result = brand.export(self.spec, out, profile)
                self.assertEqual(result['status'], 'PASS')
                self.assertEqual(result['profile'], profile)
                self.assertEqual(result['review_checklist'], list(brand.PROFILES[profile]))
                tokens = json.loads((out/'brand-tokens.json').read_text())
                self.assertEqual(tokens['themes']['light']['primary'], '#174EA6')
                for xml in (out/'res').rglob('*.xml'):
                    self.assertEqual(parse_xml(xml.read_bytes()).tag, 'resources')
                self.assertIn('Color(0xFF174EA6)', (out/'BrandTokens.kt').read_text())
                self.assertIn('26.sp', (out/'BrandTokens.kt').read_text())
                self.assertIn('Concept only', (out/'preview.html').read_text())
                self.assertEqual(brand.audit(self.spec, tokens, profile)['status'], 'PASS')
                with self.assertRaises(FileExistsError):
                    brand.export(self.spec, out, profile)

    def test_audit_missing_and_mismatched_tokens(self):
        observed = brand.manifest(self.spec)
        observed['themes']['light']['primary'] = '#000000'
        del observed['themes']['dark']['on_primary']
        observed['spacing_dp']['unknown'] = 7
        report = brand.audit(self.spec, observed, 'ENTERPRISE')
        self.assertEqual(report['status'], 'FAIL')
        self.assertEqual({x['field'] for x in report['differences']},
                         {'themes.light.primary', 'themes.dark.on_primary', 'spacing_dp.unknown'})

    def test_contrast_preserves_approved_colors(self):
        self.spec['themes']['light'] = {'primary': '#FFFFFF', 'on_primary': '#FFFFFF'}
        tokens = brand.manifest(self.spec)
        self.assertEqual(tokens['themes']['light']['on_primary'], '#FFFFFF')
        self.assertEqual(brand.contrast_report(tokens)['status'], 'FAIL')
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(brand.export(self.spec, Path(d)/'out', 'FAST')['status'], 'FAIL')

    def test_invalid_inputs_and_safe_html(self):
        for patch in ({'spacing_dp': {'md': -1}}, {'seed': '#FFFF'},
                      {'themes': {'light': {'primary': '<script>'}}}, {'unknown': True}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                brand.manifest(dict(self.spec, **patch))
        with self.assertRaises(ValueError):
            brand.profile_name('AUTO')
        self.spec['brand'] = '<script>alert(1)</script>'
        self.assertNotIn('<script>', brand.preview(brand.manifest(self.spec)))

    def test_cli_requires_profile_and_reports_failure(self):
        cmd = [sys.executable, str(ROOT/'scripts/quality_engine.py')]
        source = ROOT/'templates/quality/brand.json'
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'out'
            args = cmd+['design-system', str(source), str(out)]
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
            self.assertFalse(out.exists())
            self.assertEqual(subprocess.run(args+['--profile','production'], capture_output=True).returncode, 0)
            observed = out/'brand-tokens.json'
            audit = cmd+['brand-audit', str(source), str(observed), '--profile','PRODUCTION']
            self.assertEqual(subprocess.run(audit, capture_output=True).returncode, 0)
            data = json.loads(observed.read_text())
            data['revision'] = 'unapproved'
            observed.write_text(json.dumps(data))
            r = subprocess.run(audit, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertEqual(json.loads(r.stdout)['status'], 'FAIL')

    def test_policy_routing_all_profiles(self):
        guide = (ROOT/'references/brand-ui-design.md').read_text()
        for profile in brand.PROFILES:
            self.assertIn('| '+profile+' |', guide)
        self.assertIn('references/brand-ui-design.md', (ROOT/'SKILL.md').read_text())
        self.assertIn('No required mockup', guide)
        self.assertIn('no MuAPI', guide)
