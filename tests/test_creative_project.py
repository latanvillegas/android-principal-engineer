import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from engines import creative_project as cp
from engines.safe_xml import parse_xml

ROOT=Path(__file__).resolve().parents[1]
GEN=importlib.util.spec_from_file_location('creative_generator',ROOT/'scripts/create_project.py')
G=importlib.util.module_from_spec(GEN)
GEN.loader.exec_module(G)
APP='org.example.fieldjournal'
NS='{http://schemas.android.com/apk/res/android}'


class CreativeProjectTests(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((ROOT/'templates/quality/creative-project.json').read_text())

    def test_real_source_integration_native_and_compose(self):
        for ui in ('native','compose'):
            with self.subTest(ui=ui), tempfile.TemporaryDirectory() as d:
                root=G.generate(Path(d)/'app','Field journal',APP,ui,design_brief=self.spec)
                res=root/'app/src/main/res'
                report=json.loads((root/'design/creative-report.json').read_text())
                for mode,folder in [('light','values'),('dark','values-night')]:
                    tokens={e.get('name'):e.text for e in parse_xml((res/folder/'ape_colors.xml').read_bytes())}
                    self.assertEqual(tokens,{'ape_'+k:v for k,v in report['themes'][mode].items()})
                    self.assertIn('ape_accent',tokens)
                    self.assertIn('@color/ape_primary',(res/folder/'styles.xml').read_text())
                self.assertEqual(report['launcher']['principal_paints'][0]['hsl_saturation'],1)
                self.assertEqual(report['runtime_validation'],'not_run')
                manifest=parse_xml((root/'app/src/main/AndroidManifest.xml').read_bytes())
                self.assertEqual(manifest.find('application').get(NS+'icon'),'@mipmap/ic_launcher')
                self.assertEqual(manifest.find('application').get(NS+'roundIcon'),'@mipmap/ic_launcher')
                self.assertFalse((res/'drawable/ic_launcher.xml').exists())
                self.assertEqual(parse_xml((res/'mipmap-anydpi/ic_launcher.xml').read_bytes()).tag,'vector')
                self.assertIsNone(parse_xml((res/'mipmap-anydpi-v26/ic_launcher.xml').read_bytes()).find('monochrome'))
                self.assertIsNotNone(parse_xml((res/'mipmap-anydpi-v33/ic_launcher.xml').read_bytes()).find('monochrome'))
                activity=(root/'app/src/main/java/org/example/fieldjournal/MainActivity.kt').read_text()
                self.assertIn('R.color.ape_on_primary',activity)
                self.assertIn('R.color.ape_on_background',activity)
                self.assertIn('R.color.ape_surface',activity)
                self.assertIn('Counter.increment(count)',activity)
                self.assertIn('Counter.reset()',activity)
                self.assertIn('560.dp' if ui=='compose' else '(560 * density)',activity)
                for xml in res.rglob('*.xml'):
                    parse_xml(xml.read_bytes())

    def test_navigation_attribute_requires_api_27(self):
        for ui in ('native','compose'):
            with self.subTest(ui=ui), tempfile.TemporaryDirectory() as d:
                root=G.generate(Path(d)/'app','Field journal',APP,ui,design_brief=self.spec)
                res=root/'app/src/main/res'
                report=json.loads((root/'design/creative-report.json').read_text())
                for mode,base in [('light','values'),('dark','values-night')]:
                    def items(folder):
                        style=parse_xml((res/folder/'styles.xml').read_bytes()).find('style')
                        return {e.get('name'):e.text for e in style}
                    legacy=items(base)
                    modern=items(base+'-v27')
                    self.assertFalse((res/(base+'-v26')/'styles.xml').exists())
                    self.assertNotIn('android:windowLightNavigationBar',legacy)
                    self.assertEqual(legacy['android:navigationBarColor'],'#000000')
                    self.assertEqual(modern['android:navigationBarColor'],'@color/ape_background')
                    expected=str(cp.design.luminance(report['themes'][mode]['background'])>.179).lower()
                    self.assertEqual(modern['android:windowLightNavigationBar'],expected)
                    self.assertEqual(set(modern)-set(legacy),{'android:windowLightNavigationBar'})
                self.assertTrue((res/'mipmap-anydpi-v26/ic_launcher.xml').is_file())
                self.assertTrue((res/'mipmap-anydpi-v33/ic_launcher.xml').is_file())

    def test_different_product_creates_different_assets(self):
        with tempfile.TemporaryDirectory() as d:
            first=G.generate(Path(d)/'a','A','org.example.a',design_brief=self.spec)
            other=copy.deepcopy(self.spec)
            other['palette']['purpose']='Measure audio levels'
            other['palette']['themes']['light']['primary']['color']='#6B3DE8'
            other['launcher']['paths'][0]['fill']='#E84C00'
            other['launcher']['principal_paints']=['#E84C00']
            other['launcher']['paths'][0]['commands']=[['M',32,60],['L',52,32],['L',76,60],['L',52,75],['Z']]
            second=G.generate(Path(d)/'b','B','org.example.b',design_brief=other)
            for path in ('app/src/main/res/values/ape_colors.xml','app/src/main/res/drawable/ape_icon_foreground.xml'):
                self.assertNotEqual((first/path).read_bytes(),(second/path).read_bytes())

    def test_invalid_briefs_are_transactional(self):
        for mutate in (
            lambda x:x['layout'].update(max_width_dp=True),
            lambda x:x['launcher']['paths'][0]['commands'].insert(1,['L',0,0]),
            lambda x:x['launcher']['paths'][0]['commands'].insert(1,['A',20,20]),
            lambda x:x['launcher'].update(principal_paints=['#FF00FF']),
            lambda x:x['launcher'].update(principal_paints=[]),
            lambda x:x['palette']['themes']['light']['primary'].update(color='#FFFFFF',on='#FFFFFF'),
        ):
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory() as d:
                spec=copy.deepcopy(self.spec)
                mutate(spec)
                out=Path(d)/'app'
                with self.assertRaises(ValueError):
                    G.generate(out,'App',APP,design_brief=spec)
                self.assertFalse(out.exists())

    def test_legacy_generation_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=G.generate(Path(d)/'app','App',APP)
            self.assertFalse((root/'design').exists())
            self.assertTrue((root/'app/src/main/res/drawable/ic_launcher.xml').exists())

    def test_saturation_exception_and_bounded_geometry(self):
        spec=copy.deepcopy(self.spec)
        spec['launcher']['paths'][0]['fill']='#628B70'
        spec['launcher']['principal_paints']=['#628B70']
        with self.assertRaises(ValueError):
            cp.prepare(spec,36)
        spec['launcher']['saturation_exception']='Preserve a reviewed muted nature identity.'
        report,*_=cp.prepare(spec,36)
        self.assertIsNotNone(report['launcher']['saturation_exception'])
        self.assertLess(report['launcher']['principal_paints'][0]['hsl_saturation'],1)
        for path in ([['M',54,54],['L',54,60],['Z']],
                     [['M',54,54],['L',54,60],['L',55,60]],
                     [['M',54,54],['L',87,87],['L',55,60],['Z']]):
            with self.assertRaises(ValueError):
                cp._path(path)
