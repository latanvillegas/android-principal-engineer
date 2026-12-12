import argparse
import copy
import unittest
from engines import creative_palette as cp, color_registry as cr, color_intelligence as ci, brand

def brief():
    roles={'background':[.97,.02,83],'surface':[.93,.03,83],
           'primary':[.58,.16,171],'error':[.48,.16,27],
           'success':[.48,.12,148],'warning':[.58,.12,73],
           'accent':[.74,.32,145]}
    light={k:{'color':v,'reason':'Fixture-specific semantic role'} for k,v in roles.items()}
    dark={k:{'color':[1-v[0],v[1],v[2]],'reason':'Dark fixture role'} for k,v in roles.items()}
    return {'brand':'Field journal','revision':'1','purpose':'Record botanical observations',
            'audience':'Field researchers','direction':'Leaf and mineral tones, restrained surfaces',
            'themes':{'light':light,'dark':dark},'gamuts':['SRGB','DISPLAY_P3','DISPLAY_BT2020','TEST_FUTURE_SPACE']}

class CreativePaletteTests(unittest.TestCase):
    def test_reference_roundtrip(self):
        for color in ('#000000','#FFFFFF','#FF0000','#00FF00','#0000FF','#8248A2','#125648'):
            self.assertEqual(cp.map_color(cp.from_hex(color))['hex'],color)
        red=cp.from_hex('#FF0000')
        self.assertAlmostEqual(red[0],.627955,places=5)
        self.assertAlmostEqual(red[1],.257683,places=5)
        self.assertAlmostEqual(red[2],29.2339,places=3)

    def test_continuous_gamut_and_chroma(self):
        narrow=cp.map_color([.74,.32,145])
        wide=cp.map_color([.74,.32,145],'DISPLAY_P3')
        self.assertTrue(narrow['chroma_reduced'])
        self.assertGreater(wide['mapped_oklch'][1],narrow['mapped_oklch'][1])
        for h in range(0,360,7):
            for space in cp.GAMUTS:
                result=cp.map_color([.61,.8,h],space)
                self.assertTrue(all(0<=v<=1 for v in result['components']))
                self.assertEqual(result['mapped_oklch'][0],.61)
                self.assertEqual(result['mapped_oklch'][2],h)

    def test_explicit_roles_and_open_gamut_policy(self):
        spec=brief()
        reg=cr.load()
        report=cp.generate(spec,reg,37)
        self.assertEqual(report['status'],'CANDIDATE_GENERATED')
        self.assertEqual(report['contrast']['status'],'PASS')
        self.assertEqual(report['gamut_options']['TEST_FUTURE_SPACE']['adapter'],'not_implemented')
        self.assertEqual(report['gamut_options']['TEST_FUTURE_SPACE']['platform_status'],'unknown-space')
        self.assertIn('DISPLAY_P3',report['role_details']['light']['accent']['wide_gamut_candidates'])
        self.assertIn('DISPLAY_BT2020',report['role_details']['light']['accent']['wide_gamut_candidates'])
        self.assertEqual(brand.manifest(report['brand_spec'])['themes'],report['brand_spec']['themes'])
        for api in (25,38,100):
            self.assertFalse(cp.generate(spec,reg,api)['role_details']['light']['accent']['wide_gamut_candidates'])
        other=copy.deepcopy(spec)
        other['themes']['light']['primary']['color']=[.58,.16,291]
        self.assertNotEqual(cp.generate(other,reg,37)['themes']['light']['primary'],report['themes']['light']['primary'])

    def test_preserve_explicit_bad_contrast_and_invalid_input(self):
        spec=brief()
        spec['themes']['light']['primary'].update(color='#8248A2',on='#8248A2')
        result=cp.generate(spec,cr.load())
        self.assertEqual(result['status'],'REVIEW')
        self.assertEqual(result['themes']['light']['primary'],'#8248A2')
        self.assertEqual(result['themes']['light']['on_primary'],'#8248A2')
        for val in ([.4,float('nan'),0],[.4,-1,0],[.4,.2,361],'generic'):
            with self.assertRaises(ValueError):
                cp.map_color(val)
        del spec['themes']['light']['background']
        with self.assertRaises(ValueError):
            cp.generate(spec,cr.load())

    def test_cli_registration(self):
        parser=argparse.ArgumentParser()
        ci.register(parser.add_subparsers(dest='cmd',required=True),['PRODUCTION'])
        args=parser.parse_args(['creative-palette','brief.json','--api','37.2','--profile','PRODUCTION'])
        self.assertEqual(args.cmd,'creative-palette')
        self.assertEqual(args.api,(37,2))
