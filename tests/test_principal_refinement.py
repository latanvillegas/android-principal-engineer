import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from engines.logo_review import audit, MAX_BYTES

ROOT = Path(__file__).resolve().parents[1]
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><circle cx="24" cy="24" r="16" fill="#123456"/></svg>'


class PrincipalRefinementTests(unittest.TestCase):
    def check(self, text, profile='STANDARD'):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'logo.svg'
            path.write_text(text, encoding='utf-8')
            return audit(path, profile)

    def test_static_vector_all_profiles(self):
        for profile in ('FAST', 'STANDARD', 'PRODUCTION', 'ENTERPRISE'):
            with self.subTest(profile=profile):
                result = self.check(SVG, profile)
                self.assertEqual(result['status'], 'STATIC_CHECKED')
                self.assertEqual(result['profile'], profile)
                self.assertEqual(result['geometry_elements'], 1)
                self.assertEqual(result['literal_paints'], ['#123456'])
                self.assertEqual(len(result['sha256']), 64)

    def test_missing_viewbox_and_geometry(self):
        self.assertEqual(self.check('<svg xmlns="http://www.w3.org/2000/svg"/>')['status'], 'REVIEW')
        for invalid in ('0 0 0 48', '0 0 inf 48', 'bad'):
            self.assertEqual(self.check(SVG.replace('0 0 48 48', invalid))['status'], 'REVIEW')

    def test_active_and_external_content_requires_review(self):
        for content in ('<script>alert(1)</script>', '<image href="https://example.org/a.png"/>', '<rect style="fill:red"/>', '<use href="#a"/>', '<foreignObject/>', '<path fill="url(#a)"/>', '<g onload="alert(1)"/>'):
            with self.subTest(content=content):
                self.assertEqual(self.check(SVG.replace('</svg>', content+'</svg>'))['status'], 'REVIEW')

    def test_reject_dtd_entities_and_processing_instructions(self):
        for prefix in ('<!DOCTYPE svg [<!ENTITY x "hello">]>', '<!DOCTYPE svg SYSTEM "file:///etc/passwd">', '<?xml-stylesheet href="https://example.org/a.css"?>'):
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                self.check(prefix+SVG)

    def test_invalid_input_and_limits(self):
        for text in ('<svg>', '<svg/>', 'x'*(MAX_BYTES+1), SVG.replace('</svg>', '<g>'*33+'</g>'*33+'</svg>')):
            with self.subTest(length=len(text)), self.assertRaises(ValueError):
                self.check(text)
        with self.assertRaises(ValueError):
            self.check(SVG, 'AUTO')

    def test_cli_and_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'logo.svg'; path.write_text(SVG)
            cmd = [sys.executable, str(ROOT/'scripts/quality_engine.py'), 'logo-audit', str(path)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            result = subprocess.run(cmd+['--profile','FAST'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'STATIC_CHECKED')
            self.assertEqual(path.read_text(), SVG)
            path.write_text(SVG.replace('</svg>', '<script/></svg>'))
            self.assertEqual(subprocess.run(cmd+['--profile','FAST'], capture_output=True).returncode, 1)
            path.write_text('<svg>')
            self.assertEqual(subprocess.run(cmd+['--profile','FAST'], capture_output=True).returncode, 2)

    def test_routing_and_sources(self):
        for name in ('SKILL.md','AGENTS.md','README.md','prompts/task-contract.md','agents/principal-architect.md','agents/ui-ux-engineer.md','agents/autonomous-orchestrator.md'):
            self.assertIn('principal-refinement.md', (ROOT/name).read_text())
        catalog = json.loads((ROOT/'references/skill-catalog.json').read_text())
        for repo in ('pbakaus/impeccable','DietrichGebert/ponytail','kaankiziltug/logo-design-skill','ayghri/i-have-adhd'):
            self.assertIn('https://github.com/'+repo, {x['source'] for x in catalog})
            self.assertIn(repo,(ROOT/'SOURCES.md').read_text())

if __name__ == '__main__':
    unittest.main()
