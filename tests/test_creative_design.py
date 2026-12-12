import argparse
import io
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from engines import color_intelligence as ci

ROOT = Path(__file__).resolve().parents[1]


def fixture(path):
    image = Image.new('RGBA', (6, 1))
    image.putdata([(130, 70, 70, 255), (40, 80, 120, 255), (128, 128, 128, 255),
                   (130, 70, 70, 127), (130, 70, 70, 0), (50, 60, 70, 255)])
    out = io.BytesIO()
    image.save(out, format='PNG')
    path.write_bytes(out.getvalue())
    return out.getvalue()


class CreativeDesignTests(unittest.TestCase):
    def test_target_principal_paints_only(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d)/'source.png', Path(d)/'candidate.png'
            raw = fixture(src)
            report = ci.saturate_logo(src, dst, target=1, paints=['#824646', '#285078'])
            self.assertEqual(report['target_saturation'], 1)
            self.assertEqual([x['matched_pixels'] for x in report['selected_opaque_paints']], [1, 1])
            self.assertEqual(src.read_bytes(), raw)
            with Image.open(dst) as image:
                pixels = list(image.get_flattened_data())
            self.assertEqual(pixels[0], (200, 0, 0, 255))
            self.assertEqual(pixels[1], (0, 80, 160, 255))
            self.assertEqual(pixels[2:], [(128,128,128,255),(130,70,70,127),(130,70,70,0),(50,60,70,255)])
            for rgb in pixels[:2]:
                self.assertEqual(ci.color_metrics('#FF'+''.join(f'{v:02X}' for v in rgb[:3]))['hsl_saturation'], 1)
            with self.assertRaises(ValueError):
                ci.saturate_logo(src, dst, target=1, paints=['#824646'])

    def test_invalid_target_does_not_write(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d)/'source.png', Path(d)/'candidate.png'
            fixture(src)
            for kwargs in ({'target':1}, {'target':1,'paints':['#808080']},
                           {'target':1,'paints':['#FFFFFF']}, {'target':1,'paints':['#FF0000']},
                           {'target':1,'paints':['#824646','#824646']},
                           {'target':1.1,'paints':['#824646']}, {'factor':1,'target':1,'paints':['#824646']},
                           {'factor':1,'paints':['#824646']}, {'target':float('nan'),'paints':['#824646']}):
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    ci.saturate_logo(src,dst,**kwargs)
                self.assertFalse(dst.exists())

    def test_cli_target_and_legacy_factor(self):
        parser = argparse.ArgumentParser()
        ci.register(parser.add_subparsers(dest='cmd', required=True), ['PRODUCTION'])
        with tempfile.TemporaryDirectory() as d:
            src = Path(d)/'source.png'
            fixture(src)
            args = ['logo-saturation',str(src),str(Path(d)/'target.png'),'--profile','PRODUCTION']
            result = ci.run(parser.parse_args([*args,'--target-saturation','1','--paint','#824646']))
            self.assertEqual(result['target_saturation'],1)
            args[2] = str(Path(d)/'factor.png')
            self.assertEqual(ci.run(parser.parse_args([*args,'--factor','1.5']))['factor'],1.5)
            with self.assertRaises(SystemExit):
                parser.parse_args([*args,'--factor','1','--target-saturation','1'])

    def test_shared_design_contract(self):
        path = 'references/creative-design-intelligence.md'
        manifest = json.loads((ROOT/'references/multi-skill-manifest.json').read_text())
        self.assertEqual(len(manifest['skills']),13)
        self.assertEqual(sum(len(s['roles']) for s in manifest['skills']),25)
        domains = {'architecture','development','ui-ux','branding','testing',
                   'resource-discovery','cross-platform','product'}
        self.assertEqual({s['domain'] for s in manifest['skills'] if path in s['references']},domains)
        self.assertIn(path,(ROOT/'SKILL.md').read_text())
        for skill in manifest['skills']:
            if skill['domain'] in domains:
                self.assertIn(path,(ROOT/'skills'/skill['name']/'SKILL.md').read_text())
        self.assertTrue((ROOT/path).is_file())

    def test_specialist_ownership_and_generalist_routing(self):
        from scripts import multi_skill
        manifest = multi_skill.manifest(ROOT)
        domains = {s['domain']:s for s in manifest['skills']}
        owner_refs = ('references/creative-design-intelligence.md',
                      'references/perceptual-palettes.md',
                      'references/creative-project-integration.md')
        for owner in ('ui-ux','branding'):
            skill = domains[owner]
            text = (ROOT/'skills'/skill['name']/'SKILL.md').read_text()
            self.assertIn('primary owner',text)
            for ref in owner_refs:
                self.assertIn(ref,skill['references'])
                self.assertIn(ref,text)
        orchestrator = domains['orchestration']
        for ref in (*owner_refs,'references/surface-rendering-intelligence.md'):
            self.assertNotIn(ref,orchestrator['references'])
        for selected,changes,build,expected in (
            (['data-network','development'],True,False,['development','data-network','testing']),
            (['security'],False,False,['security']),
            (['performance'],True,False,['performance','testing']),
            (['build-release'],False,True,['testing','build-release']),
            (['development','branding','ui-ux'],True,False,['branding','ui-ux','development','testing']),
        ):
            with self.subTest(selected=selected):
                route = multi_skill.route(selected,changes=changes,build=build,root=ROOT)
                self.assertEqual(route['status'],'PLAN_ONLY')
                self.assertEqual([s['domain'] for s in route['skills']],expected)
                self.assertEqual(route['build_environment_required'],build)
