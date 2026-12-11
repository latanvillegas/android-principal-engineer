import argparse
import copy
import json
import unittest
from engines import color_registry as cr, color_spaces as cs, color_intelligence as ci
from engines.common import digest


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.raw = cr.REGISTRY_PATH.read_bytes()
        self.data = json.loads(self.raw)
        self.registry = cr.Registry(self.raw)

    def from_data(self, data):
        return cr.Registry(json.dumps(data).encode())

    def test_defaults_and_provenance(self):
        r = self.registry.context()
        self.assertEqual(r['api'], 37)
        self.assertEqual(r['effective_channel'], 'stable')
        self.assertTrue(r['production_candidate'])
        self.assertEqual(r['runtime_availability'], 'not_verified')
        self.assertEqual(r['registry']['sha256'], digest(self.raw))
        self.assertEqual(r['registry']['schema_version'], 2)
        self.assertIsNone(r['api_minor'])
        self.assertEqual(r['api_version'], '37')

    def test_preview_cannot_be_promoted_by_cli(self):
        for channel in (None, 'stable', 'beta'):
            r = self.registry.context(38, channel)
            self.assertEqual(r['effective_channel'], 'beta')
            self.assertFalse(r['production_candidate'])
        self.assertEqual(self.registry.context(37, 'beta')['policy'], 'experimental-testing-only')
        self.assertEqual(self.registry.context(37, 'canary')['policy'], 'research-only')
        self.assertEqual(self.registry.context(38, 'unknown')['policy'], 'conservative-detection-only')

    def test_unregistered_future_api(self):
        for api in (39, 100, 1000000):
            for channel in (None, *cr.CHANNELS):
                r = self.registry.context(api, channel)
                self.assertEqual(r['effective_channel'], 'unknown')
                self.assertFalse(r['production_candidate'])
                rows = cs.catalog(api, channel, registry=self.registry)['spaces']
                self.assertEqual({x['status'] for x in rows}, {'known-baseline-unverified-on-target'})
        self.assertEqual(cs.describe(63, 100)['status'], 'unknown-platform-id')
        for api in (0, -1, True, 38.0, '38'):
            with self.subTest(api=api), self.assertRaises(ValueError):
                self.registry.context(api)

    def test_catalog_preview_and_requirements(self):
        self.assertEqual(cs.describe('SRGB', 25)['status'], 'requires-newer-api')
        self.assertEqual(cs.describe('SRGB', 38)['status'], 'preview-unverified-on-target')
        self.assertEqual(cs.describe('DISPLAY_BT2020', 37, 'canary')['status'], 'preview-unverified-on-target')
        self.assertEqual(cs.describe('DISPLAY_BT2020', 37)['status'], 'named-api-available')

    def test_data_only_future_extension(self):
        # Synthetic metadata exercises extension mechanics, not a real SDK claim.
        data = copy.deepcopy(self.data)
        data['releases'][0]['max_api'] = 38
        data['releases'][1].update(min_api=39, max_api=39, channel='canary')
        data['spaces'].append(dict(id=20, name='TEST_FUTURE_SPACE', min_api=39,
                                   transfer='linear', model='RGB', source='https://example.invalid/fixture'))
        r = self.from_data(data)
        self.assertEqual(r.default_api, 38)
        self.assertEqual(r.context(39)['effective_channel'], 'canary')
        self.assertEqual(cs.describe(20, 39, registry=r)['status'], 'preview-unverified-on-target')
        self.assertEqual(cs.describe(20, 38, registry=r)['status'], 'requires-newer-api')
        self.assertEqual(cs.describe(20, 40, registry=r)['status'], 'known-baseline-unverified-on-target')
        with self.assertRaises(ValueError):
            cs.convert_to_srgb('TEST_FUTURE_SPACE', [1,1,1])

    def test_invalid_registry_rejected(self):
        for mutate in (
            lambda d: d.update(schema_version=3),
            lambda d: d.update(schema_version=1),
            lambda d: d['minor_releases'].append(d['minor_releases'][0]),
            lambda d: d['minor_releases'][0].update(minor=True),
            lambda d: d['minor_releases'][0].update(api=38),
            lambda d: d['capabilities'][-1].update(min_minor=9),
            lambda d: d.update(schema_version=True),
            lambda d: d.update(revision='2026-12-10.1'),
            lambda d: d['releases'][1].update(min_api=37),
            lambda d: d['releases'][1].update(channel='production'),
            lambda d: d['spaces'].append(d['spaces'][0]),
            lambda d: d['spaces'][0].update(id=64),
            lambda d: d['spaces'][1].update(name='SRGB'),
            lambda d: d['spaces'][0].update(min_api=39),
            lambda d: d['spaces'][0].update(source='file:///tmp/x'),
            lambda d: d['capabilities'].append(d['capabilities'][0]),
            lambda d: d['capabilities'][0].update(implementation='execute'),
        ):
            data = copy.deepcopy(self.data)
            mutate(data)
            with self.assertRaises(ValueError):
                self.from_data(data)
        with self.assertRaises(ValueError):
            cr.Registry(b'{"schema_version":1,"schema_version":1}')
        with self.assertRaises(ValueError):
            cr.Registry(b' ' * (256*1024+1))

    def test_capabilities_and_cli_context(self):
        parser = argparse.ArgumentParser()
        ci.register(parser.add_subparsers(dest='cmd', required=True), ['PRODUCTION'])
        def run(*args):
            return ci.run(parser.parse_args([*args, '--profile', 'PRODUCTION']))
        out = run('color-capabilities', '--api', '38', '--channel', 'stable')
        self.assertFalse(out['production_candidate'])
        self.assertEqual(out['platform_context']['effective_channel'], 'beta')
        rows = {x['id']: x for x in out['capabilities']}
        self.assertEqual(rows['material-hct']['implementation'], 'lexical-detection')
        self.assertEqual(rows['gainmap']['platform_status'], 'preview-unverified-on-target')
        self.assertEqual(run('color-value','0xFF12345600000000','--representation','colorlong','--api','39')['color_space']['status'], 'known-baseline-unverified-on-target')
        out = run('color-transfer','pq','.01','--api','39')
        self.assertEqual(out['platform_context']['effective_channel'], 'unknown')
        self.assertAlmostEqual(out['output'], .5080784, places=6)
        self.assertEqual(run('color-convert','DISPLAY_P3','1','0','0','--api','38')['platform_context']['effective_channel'], 'beta')

    def test_minor_release_and_surface_requirements(self):
        def status(api, capability='backdrop-render-effect', channel=None):
            report = self.registry.report(api, channel)
            return next(r['platform_status'] for r in report['capabilities'] if r['id'] == capability)
        for api in (36, (36, 1), (37, 0), (37, 1)):
            self.assertEqual(status(api), 'requires-newer-api')
        self.assertEqual(status(37), 'requires-minor-api-verification')
        self.assertEqual(status((37, 2)), 'named-api-available')
        self.assertEqual(status((37, 2), 'surface-blur-regions'), 'named-api-available')
        self.assertEqual(status((37, 2), channel='beta'), 'preview-unverified-on-target')
        self.assertEqual(status((37, 3)), 'known-baseline-unverified-on-target')
        self.assertEqual(status(38), 'preview-unverified-on-target')
        self.assertEqual(status((38, 1)), 'known-baseline-unverified-on-target')
        self.assertEqual(status(31, 'window-blur'), 'named-api-available')
        self.assertEqual(status(30, 'content-render-effect'), 'requires-newer-api')
        self.assertEqual(cs.describe('SRGB', (37, 2))['status'], 'named-api-available')
        self.assertFalse(self.registry.context((37, 3), 'stable')['production_candidate'])

    def test_minor_cli_and_invalid_versions(self):
        parser = argparse.ArgumentParser()
        ci.register(parser.add_subparsers(dest='cmd', required=True), ['PRODUCTION'])
        result = ci.run(parser.parse_args(['color-capabilities','--api','37.2','--profile','PRODUCTION']))
        self.assertEqual(result['api_minor'], 2)
        self.assertEqual(result['api_version'], '37.2')
        self.assertEqual(result['runtime_availability'], 'not_verified')
        for val in ('37.2.1', '37.', '37.-1', '37.100000', '0.2', 'nan'):
            with self.subTest(val=val), self.assertRaises(ValueError):
                cr.parse_api(val)
        for val in ((37, True), (35, 1), (37,), (37, -1)):
            with self.subTest(val=val), self.assertRaises(ValueError):
                self.registry.context(val)

    def test_schema_one_still_reads_and_future_minor_data(self):
        old = copy.deepcopy(self.data)
        old['schema_version'] = 1
        old.pop('minor_releases')
        old['capabilities'] = [r for r in old['capabilities'] if 'min_minor' not in r]
        self.assertEqual(self.from_data(old).context((37, 2))['effective_channel'], 'unknown')
        future = copy.deepcopy(self.data)
        future['minor_releases'].append(dict(api=37, minor=3, channel='beta', source='https://example.invalid/fixture'))
        registry = self.from_data(future)
        self.assertEqual(registry.context((37, 3), 'stable')['effective_channel'], 'beta')
        self.assertFalse(registry.context((37, 3))['production_candidate'])

    def test_surface_lexical_and_xml_evidence(self):
        inv = ci.Inventory()
        inv.source('Screen.kt', b'node.setBackdropRenderEffect(effect)\nModifier.blur(4.dp)\nview.setBlurRegions(regions)\nwindowManager.isCrossWindowBlurEnabled\nRenderEffect.createBlurEffect(2f, 2f, mode)\nBuild.VERSION.SDK_INT_FULL')
        inv.xml('res/values/styles.xml', b'<resources><style name="Glass"><item name="android:windowBackgroundBlurRadius">20dp</item></style></resources>')
        expected = {'backdrop-render-effect','compose-content-blur','surface-blur-regions','window-blur-runtime','content-render-effect','minor-sdk-check','window-blur'}
        self.assertTrue(expected <= {r.get('feature') for r in inv.records})
        self.assertTrue(all(r['kind'] == 'modern-color-feature-candidate' for r in inv.records))
