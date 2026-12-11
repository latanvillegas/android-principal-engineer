import argparse
import unittest
from engines import color_spaces as cs, color_intelligence as ci

class ColorSpaceTests(unittest.TestCase):
    def test_api_registry(self):
        for api,count in ((25,0),(26,16),(33,16),(34,18),(36,19),(37,20)):
            rows=cs.catalog(api)['spaces']; self.assertEqual(len(rows),20)
            self.assertEqual(sum(r['status']=='named-api-available' for r in rows),count)
        self.assertEqual(cs.describe(7)['name'],'DISPLAY_P3'); self.assertEqual(cs.describe(18)['name'],'OK_LAB')
        self.assertEqual(cs.describe(19)['name'],'DISPLAY_BT2020'); self.assertEqual(cs.describe(63)['status'],'unknown-platform-id')
        self.assertEqual(cs.catalog(38)['effective_channel'],'beta')

    def test_transfers(self):
        for transfer in ('srgb','linear','pq','hlg'):
            for x in (0,.001,.01,.083333333,.18,.5,1):
                y=cs.transfer_value(transfer,x)
                self.assertAlmostEqual(cs.transfer_value(transfer,min(1,max(0,y)),True),x,places=6)
        self.assertAlmostEqual(cs.transfer_value('pq',.01),.5080784,places=6)
        self.assertAlmostEqual(cs.transfer_value('hlg',1/12),.5)
        self.assertAlmostEqual(cs.transfer_value('srgb',.18),.4613561,places=6)
        with self.assertRaises(ValueError): cs.transfer_value('pq',float('nan'))

    def test_platform_packed(self):
        self.assertEqual(ci.typed_color('0x3c0038000000ffd3','colorlong',36)['color_space']['status'],'requires-newer-api')
        self.assertEqual(ci.typed_color('0x3c0038000000ffff','colorlong')['color_space']['status'],'unknown-platform-id')

    def test_cli(self):
        parser=argparse.ArgumentParser(); ci.register(parser.add_subparsers(dest='cmd',required=True),['PRODUCTION'])
        out=ci.run(parser.parse_args(['color-spaces','--api','34','--profile','PRODUCTION'])); self.assertEqual(out['api'],34)
        out=ci.run(parser.parse_args(['color-transfer','pq','.01','--profile','PRODUCTION'])); self.assertAlmostEqual(out['output'],.5080784,places=6)

    def test_modern_lexical(self):
        inv=ci.Inventory(); inv.source('Foo.kt',b'val shader = RuntimeShader(code)\nval scheme = dynamicDarkColorScheme(context)\nwindow.setDesiredHdrHeadroom(2f)\nval hdr = ColorSpace.Named.BT2020_PQ')
        self.assertTrue({'shader','hdr-headroom','material-dynamic','hdr','color-space'} <= {r.get('feature') for r in inv.records})

    def test_sdr_conversion(self):
        for space in cs.CONVERTIBLE:
            out=cs.convert_to_srgb(space,[1,1,1]); self.assertTrue(out['in_srgb_gamut'])
            for c in out['srgb']: self.assertAlmostEqual(c,1,places=7)
        red=cs.convert_to_srgb('DISPLAY_P3',[1,0,0]); self.assertFalse(red['in_srgb_gamut']); self.assertNotIn('srgb',red)
        self.assertAlmostEqual(red['linear_srgb_unclipped'][0],1.22494,places=4)
        self.assertAlmostEqual(cs.convert_to_srgb('LINEAR_SRGB',[.18,.18,.18])['srgb'][0],.461356,places=5)
        with self.assertRaises(ValueError): cs.convert_to_srgb('BT2020_PQ',[1,1,1])
