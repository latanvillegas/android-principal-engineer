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
        self.assertEqual(r['registry']['schema_version'], 1)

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
            lambda d: d.update(schema_version=2),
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
