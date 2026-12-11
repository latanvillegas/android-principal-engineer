import argparse
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image, ImageCms
from engines import color_intelligence as ci


def png(pixels, size=None, icc=None):
    img=Image.new('RGBA',size or (len(pixels),1))
    img.putdata(pixels)
    out=io.BytesIO()
    img.save(out,format='PNG',**({'icc_profile':icc} if icc else {}))
    return out.getvalue()


class ColorIntelligenceTests(unittest.TestCase):
    def test_formats_and_signed_smali(self):
        for value, expected in {'#abc':'#FFAABBCC','#8abc':'#88AABBCC','#AABBCC':'#FFAABBCC','#80aabbcc':'#80AABBCC'}.items():
            self.assertEqual(ci.normalize(value),expected)
        for value in ('#12345','#1234567','blue','0xff000000'):
            with self.assertRaises(ValueError): ci.normalize(value)
        self.assertEqual(ci.smali_candidate('const/high16','-0x1000000')['candidate_argb'],'#FF000000')
        self.assertEqual(ci.smali_candidate('const','-0x1')['candidate_argb'],'#FFFFFFFF')
        self.assertNotIn('candidate_argb',ci.smali_candidate('const-wide','0x123456789abcdef'))
        self.assertIsNone(ci.smali_candidate('const','0x100000000'))
        self.assertEqual(ci.classify('@android:color/black')['kind'],'system-resource')
        self.assertEqual(ci.classify('?android:attr/textColorPrimary')['kind'],'system-attribute')

    def test_typed_color_long(self):
        self.assertEqual(ci.typed_color('-0x1','argb32')['argb'],'#FFFFFFFF')
        self.assertEqual(ci.typed_color('0x80FF000000000000','colorlong')['argb'],'#80FF0000')
        # FP16 1.0, 0.5, 0.0; alpha 1023, nonzero color-space ID.
        packed=(0x3c00<<48)|(0x3800<<32)|(1023<<6)|7
        result=ci.typed_color(hex(packed),'colorlong')
        self.assertEqual(result['components'],[1,.5,0])
        self.assertEqual(result['alpha'],1)
        self.assertNotIn('argb',result)
        with self.assertRaises(ValueError): ci.typed_color('0x100','colorlong')
        with self.assertRaises(ValueError): ci.typed_color('0x7c00000000000001','colorlong')

    def test_metrics_and_alpha(self):
        result=ci.raster_report(png([(255,0,0,255),(0,0,255,0),(128,128,128,255)]))
        self.assertEqual(result['mean_hsl_saturation'],.5)
        self.assertEqual(result['high_saturation_fraction'],.5)
        self.assertEqual(result['alpha_coverage'],.666667)
        self.assertEqual(len(result['dominant_colors']),2)
        self.assertAlmostEqual(ci.color_metrics('#FF0000')['oklch_chroma'],.257683,places=5)
        self.assertIsNone(ci.raster_report(png([(255,0,0,0)]))['mean_hsl_saturation'])
        self.assertEqual(ci.color_metrics('#888')['hue_degrees'],None)
        with self.assertRaises(ValueError): ci.raster_report(png([(1,2,3,4)]),float('nan'))

    def test_icc(self):
        profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        result=ci.raster_report(png([(255,0,0,128)],icc=profile))
        self.assertEqual(result['color_management'],'icc-converted-to-srgb')
        self.assertEqual(result['icc_sha256'],ci.digest(profile))
        self.assertEqual(result['alpha_coverage'],.501961)
        with self.assertRaises(ValueError): ci.raster_report(png([(255,0,0,255)],icc=b'bad'))

    def test_theme_selector_and_icons(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write(path,data):
                p=root/path; p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(data if isinstance(data,bytes) else data.encode())
            write('res/values/colors.xml','<resources><color name="base">#123</color><color name="alias">@color/base</color><color name="cycle">@color/cycle</color><color name="system">@android:color/black</color><style name="Base"><item name="accent">@color/alias</item></style><style name="Base.Child"><item name="other">?attr/accent</item></style></resources>')
            write('res/values-night/colors.xml','<resources><color name="base">#FED</color></resources>')
            write('res/color/state.xml','<selector xmlns:android="http://schemas.android.com/apk/res/android"><item android:state_pressed="true" android:color="?attr/accent" android:alpha="0.5"/><item android:color="#fff"/></selector>')
            write('res/drawable/vector.xml','<vector xmlns:android="http://schemas.android.com/apk/res/android"><path android:fillColor="@color/state"/></vector>')
            write('AndroidManifest.xml','<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:icon="@mipmap/custom" android:roundIcon="@mipmap/custom"/><activity android:colorMode="wideColorGamut"/></manifest>')
            write('res/mipmap-anydpi-v26/custom.xml','<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><foreground android:drawable="@drawable/mark"/><background android:drawable="@color/base"/><monochrome android:drawable="@drawable/vector"/></adaptive-icon>')
            write('res/drawable/mark.png',png([(100,20,20,255)]))
            write('smali/Foo.smali','const v0, -0x1000000\nconst-wide v1, 0x123456789abcdefL\nconst/4 v2, 0x1')
            write('Foo.kt','val c = Color(0xFF123456)\nval colors = dynamicDarkColorScheme(context)')
            write('res/values/bad.xml','<!DOCTYPE x [<!ENTITY a "x">]><resources/>')
            result=ci.inventory(root,'values-night','Base.Child')
            records=result['records']
            alias=next(r for r in records if r.get('field')=='color/alias')
            self.assertEqual(alias['resolution']['argb'],'#FFFFEEDD')
            self.assertEqual(next(r for r in records if r.get('field')=='color/cycle')['resolution']['status'],'cycle-or-depth-limit')
            self.assertEqual(next(r for r in records if r.get('field')=='color/system')['resolution']['status'],'requires-framework-or-runtime')
            selector=next(r for r in records if r.get('states'))
            self.assertEqual(selector['resolution']['argb'],'#FFFFEEDD')
            self.assertEqual(selector['modifiers'],{'alpha':'0.5'})
            self.assertEqual(next(r for r in records if r.get('value')=='@color/state')['resolution']['status'],'state-dependent')
            self.assertEqual(result['raster_icon_candidates'][0]['selection'],'declared-reference')
            self.assertEqual(result['declared_color_modes'][0]['declared'],'wideColorGamut')
            self.assertTrue(any(r['kind']=='dynamic-color-candidate' for r in records))
            self.assertEqual(len([r for r in records if r['kind']=='untyped-smali-constant']),2)
            self.assertEqual(len(result['skipped']),1)
            json.dumps(result,allow_nan=False)

    def test_duplicate_and_theme_cycle(self):
        inv=ci.Inventory(theme='A')
        inv.xml('res/values/a.xml',b'<resources><color name="a">#111</color><color name="a">#222</color><style name="A" parent="B"/><style name="B" parent="A"/></resources>')
        self.assertEqual(inv.resolve('@color/a')['status'],'ambiguous')
        self.assertEqual(inv.resolve('?attr/foo','A')['status'],'theme-inheritance-cycle')

    def test_svg_css_order_and_no_render(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'logo.svg'
            p.write_text('<svg xmlns="http://www.w3.org/2000/svg"><path fill="#12345680" stroke="#abcd"/></svg>')
            paints=ci.logo(p)['literal_paints']
            self.assertEqual(paints[0]['argb'],'#80123456')
            self.assertEqual(paints[1]['argb'],'#DDAABBCC')
            p.write_text('<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg xmlns="http://www.w3.org/2000/svg">&x;</svg>')
            with self.assertRaises(ValueError): ci.logo(p)

    def test_saturation_preserves_input_alpha_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as d:
            src,dst=Path(d)/'src.png',Path(d)/'out.png'
            data=png([(130,70,70,127),(255,0,0,0)])
            src.write_bytes(data)
            report=ci.saturate_logo(src,dst,1.5)
            self.assertEqual(src.read_bytes(),data)
            self.assertGreater(report['after']['mean_hsl_saturation'],report['before']['mean_hsl_saturation'])
            with Image.open(dst) as img:
                self.assertEqual(list(img.getchannel('A').get_flattened_data()),[127,0])
            with self.assertRaises(ValueError): ci.saturate_logo(src,dst,1.5)
            with self.assertRaises(ValueError): ci.saturate_logo(src,src,1.5)

    def test_apk_inventory_and_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            apk=Path(d)/'test.apk'
            with zipfile.ZipFile(apk,'w') as z:
                z.writestr('AndroidManifest.xml',b'compiled-fixture')
                z.writestr('res/a.png',png([(255,0,0,255)]))
                z.writestr('res/b.png',b'bad raster')
            before=apk.read_bytes()
            result=ci.apk(apk)
            self.assertEqual(result['apk_sha256'],ci.digest(before))
            self.assertEqual(result['raster_candidates'][0]['selection'],'unverified-raster-resource')
            self.assertEqual(len(result['skipped']),1)
            self.assertEqual(result['resource_table'],'not_decoded')
            self.assertEqual(apk.read_bytes(),before)
            with zipfile.ZipFile(apk,'a') as z: z.writestr('../escape.png',b'x')
            with self.assertRaises(ValueError): ci.apk(apk)

    def test_cli_registration(self):
        p=argparse.ArgumentParser()
        ci.register(p.add_subparsers(dest='cmd',required=True),('FAST','PRODUCTION'))
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'icon.png'; src.write_bytes(png([(255,0,0,255)]))
            args=p.parse_args(['logo-color-audit',str(src),'--profile','production'])
            self.assertEqual(ci.run(args)['profile'],'PRODUCTION')
            self.assertEqual(ci.run(args)['high_saturation_fraction'],1)


if __name__=='__main__': unittest.main()
